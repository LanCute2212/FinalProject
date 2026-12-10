"""Import the authorized ABSA exports, train on train only, score frozen test."""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback
from uuid import uuid4
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from src.modeling.absa_data import (
    ABSA_COLUMNS, ASPECTS, GUIDELINE_VERSION, apply_review_mask, load_absa_csv,
    sha256_file, validate_disjoint,
)
from src.modeling.absa_baseline import evaluate_baseline, train_select_baseline
from src.storage.absa_store import AbsaAnnotationStore


def write_json(path, value):
    Path(path).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def import_and_verify(train, test, args):
    reason = (
        "User authorized importing both annotated ABSA v3 files for training; "
        f"train_sha256={train.source_sha256}; test_sha256={test.source_sha256}. "
        "Only ABSA fields merged. Overall labels and fixed test membership retained."
    )
    with AbsaAnnotationStore(server=args.server, database_name=args.database, initialize=False) as store:
        report = store.import_absa(train.frame, test.frame, reason=reason, expected_counts={"train": 4237, "test": 300})
        current = store.load_absa_bundle()
        for name, incoming in (("train", train), ("test", test)):
            columns = ["platform", "product_id", "review_id", *ABSA_COLUMNS]
            expected = incoming.frame[columns].set_index(["platform", "product_id", "review_id"]).sort_index()
            actual = current[name][columns].set_index(["platform", "product_id", "review_id"]).sort_index()
            pd.testing.assert_frame_equal(expected, actual, check_dtype=False)
        counts = store.connection.cursor().execute(
            "SELECT dataset_name, COUNT(*) FROM dbo.absa_aspect_labels GROUP BY dataset_name"
        ).fetchall()
        store.connection.commit()
        report["verified_after_commit"] = True
        report["sql_aspect_view_rows"] = {name: int(count) for name, count in counts}
    return report


def training_notes(run, metadata, cv, test_report):
    lines = [
        "# Huấn luyện baseline ABSA v3", "",
        f"Lần chạy: `{run.name}`. Nguồn ABSA giữ nguyên theo hai tệp người dùng gửi.", "",
        "Đã dùng 4.237 train để học/chọn trọng số; 300 test chỉ dùng chấm sau khi chọn xong. Không đổi overall hoặc triển khai vào dashboard.", "",
        f"- Quy trình: {cv['fold_count']} fold theo sản phẩm trên train; word/character TF-IDF và Logistic Regression.",
        f"- Trọng số được chọn từ CV train: `{cv['selected_candidate']}`.",
        "- Tham số cố định: C=1; ngưỡng phát hiện cặp=0,5; xác suất chưa hiệu chỉnh.",
        "- Pending bị mask ở đúng khía cạnh; các cặp confirmed khác trong hàng vẫn dùng được.",
        "- Test giữ nguyên phân bố; không dùng test để cân bằng trọng số hoặc chọn tham số.",
        "", "## Kiểm định trên train", "",
        "| Cách học | Macro F1 cặp theo khía cạnh (trung bình fold) | Micro F1 (trung bình fold) |",
        "| --- | ---: | ---: |",
    ]
    for name, result in cv["candidate_results"].items():
        lines.append(f"| {name} | {result['mean_joint_pair_macro_aspect_f1']:.4f} | {result['mean_joint_pair_micro_f1']:.4f} |")
    lines += [
        "", "Các điểm trên là điểm phát triển/chọn mô hình trong train, không phải ước lượng kiểm thử độc lập.",
        "", "## Test độc lập, chỉ những đích đã đủ cơ sở", "",
        f"- Nguồn có 407 cặp/272 hàng completed. Sau mask bổ sung 5 ô thuộc 4 ca biên đã rà từ trước, còn {metadata['test_scoring_summary']['confirmed_pairs']} cặp và {test_report['complete_rows_for_exact_match']} review đủ điều kiện exact-match.",
        f"- Pair precision: {test_report['joint_pair_micro']['precision']:.4f}; recall: {test_report['joint_pair_micro']['recall']:.4f}; micro-F1: {test_report['joint_pair_micro']['f1']:.4f}.",
        f"- Macro-F1 cặp trung bình bảy khía cạnh: {test_report['joint_pair_macro_aspect_f1']:.4f}.",
        f"- Exact-match toàn bình luận: {test_report['exact_match_accuracy_complete_rows']:.4f} ({test_report['exact_match_correct_rows']}/{test_report['complete_rows_for_exact_match']}).",
        "", "| Khía cạnh | Support cặp | Pair F1 | Sentiment macro-F1 trên khía cạnh gold (chỉ lớp có hỗ trợ) |",
        "| --- | ---: | ---: | ---: |",
    ]
    for a, metrics in test_report["per_aspect"].items():
        f1 = metrics["joint_pair"]["f1"]
        conditional = metrics["sentiment_given_gold_aspect"]["macro_f1_supported_classes"]
        fmt = lambda x: "không xác định" if x is None else f"{x:.4f}"
        lines.append(f"| {a} | {metrics['joint_pair']['support']} | {fmt(f1)} | {fmt(conditional)} |")
    lines += [
        "", "Sentiment khi biết sẵn khía cạnh là chỉ số có điều kiện; chỉ số phản ánh toàn luồng phát hiện và cảm xúc là pair-F1.",
        "Test không có mixed ở durability/packaging/delivery/service và không có durability-positive; báo support đầy đủ trong test_report.json. Train không có durability-mixed nên mô hình không học/không phát lớp này; price-mixed chỉ một mẫu, service-mixed ba mẫu. Không suy năng lực trên lớp chưa được quan sát.",
        "", "## Tệp kết quả", "",
        "- `absa_baseline.joblib`: model có thể nạp để dự đoán văn bản mới.",
        "- `model_metadata.json`: nguồn, phiên bản, hash, mask và hỗ trợ lớp; runtime_enabled=false.",
        "- `cv_report.json`: đủ từng fold, sản phẩm và cả hai lựa chọn trọng số.",
        "- `test_report.json`, `test_predictions.csv`: phép chấm và dự đoán riêng, không ghi vào nhãn gold.",
        "- `import_report.json`: số hàng nhập và kiểm chứng đọc lại SQL (nếu không dùng --csv-only).",
        "- `test_review_mask.json`: các mask từ rà nhãn, được lưu trước khi chạy mô hình; không phải từ xem lỗi dự đoán.",
        "", "Các cột nguồn/người gán ABSA trống được giữ đúng thực tế, không tự chuyển thành gán thủ công độc lập. Không tính đồng thuận người gán từ lượt rà AI.",
    ]
    (run / "TRAINING_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", type=Path, default=ROOT / "data/exports/absa_manual_v2/train_data_result.csv")
    parser.add_argument("--test", type=Path, default=ROOT / "data/exports/absa_manual_v2/test_data_result.csv")
    parser.add_argument("--server", default=None)
    parser.add_argument("--database", default=None)
    parser.add_argument("--csv-only", action="store_true", help="Explicit local experiment; no SQL import or run archive.")
    args = parser.parse_args()
    run = None
    try:
        print("Validating original train/test source cells, evidence, masks and split...", flush=True)
        train = load_absa_csv(args.train, original_path=args.train.with_name("train_data.csv"), expected_rows=4237)
        test = load_absa_csv(args.test, original_path=args.test.with_name("test_data.csv"), expected_rows=300)
        split_report = validate_disjoint(train, test)
        source_hashes = {str(args.train.resolve()): train.source_sha256, str(args.test.resolve()): test.source_sha256}
        fingerprint = hashlib.sha256(json.dumps(source_hashes, sort_keys=True).encode()).hexdigest()
        snapshot = ROOT / "data/processed/absa" / fingerprint
        snapshot.mkdir(parents=True, exist_ok=True)
        for source, name in ((args.train, "train_data.csv"), (args.test, "test_data.csv")):
            dest = snapshot / name
            if dest.exists() and sha256_file(dest) != sha256_file(source):
                raise ValueError("Existing snapshot differs; refusing overwrite.")
            if not dest.exists():
                shutil.copyfile(source, dest)
        now = datetime.now(ZoneInfo("Asia/Saigon"))
        run = ROOT / "data/processed/evaluation/absa" / (now.strftime("baseline_%Y%m%d_%H%M%S_") + uuid4().hex[:8])
        run.mkdir(parents=True, exist_ok=False)
        # Frozen label-audit exclusions, specified before any fit/prediction.
        review_candidates = {"1104186": ("quality", "packaging"), "10542150": ("quality",), "11226505": ("design",), "8312285": ("delivery",)}
        test_scoring, mask_report = apply_review_mask(test, review_candidates)
        mask_report.update({"source": "Label audit review_test_20261211; locked before model training", "review_aspects": review_candidates, "test_model_errors_used": False})
        write_json(run / "test_review_mask.json", mask_report)
        write_json(run / "input_validation.json", {"train": train.summary, "test_submitted": test.summary, "test_scoring": test_scoring.summary, "split": split_report, "source_hashes": source_hashes})
        write_json(snapshot / "manifest.json", {"dataset_fingerprint": fingerprint, "guideline_version": GUIDELINE_VERSION, "source_hashes": source_hashes, "train_rows": 4237, "test_rows": 300, "labels_modified": False})
        if not args.csv_only:
            print("Importing both ABSA datasets atomically into shared SQL; retaining history...", flush=True)
            imported = import_and_verify(train, test, args)
            write_json(run / "import_report.json", imported)
            print(json.dumps(imported, ensure_ascii=False), flush=True)
        else:
            write_json(run / "import_report.json", {"sql_import": False, "explicit_csv_only": True})
        print("Training baseline: 3 product-grouped folds on train only, class_weight None vs balanced...", flush=True)
        with threadpool_limits(limits=1):
            model, cv = train_select_baseline(train, random_state=42, n_splits=3)
        write_json(run / "cv_report.json", cv)
        print("Train-only selection complete: " + cv["selected_candidate"] + "; scoring frozen test...", flush=True)
        with threadpool_limits(limits=1):
            report, predictions = evaluate_baseline(model, test_scoring)
        predictions["submitted_aspect_sentiment"] = test.frame["aspect_sentiment"].to_numpy()
        predictions["submitted_absa_complete"] = test.frame["absa_complete"].to_numpy()
        predictions["eligible_for_exact_match"] = test_scoring.complete
        for j, a in enumerate(ASPECTS):
            predictions[f"score_{a}_known"] = test_scoring.presence_mask[:, j]
        predictions.to_csv(run / "test_predictions.csv", index=False, encoding="utf-8-sig")
        write_json(run / "test_report.json", report)
        model_path = run / "absa_baseline.joblib"
        joblib.dump(model, model_path, compress=3)
        restored = joblib.load(model_path)
        pd.testing.assert_frame_equal(model.predict_texts(test.texts[:3]), restored.predict_texts(test.texts[:3]))
        metadata = {
            "task": "aspect_opinion_pair_and_polarity", "guideline_version": GUIDELINE_VERSION,
            "created_at": now.isoformat(), "dataset_fingerprint": fingerprint,
            "source_hashes": source_hashes, "snapshot_directory": str(snapshot),
            "train_summary": train.summary, "test_submitted_summary": test.summary, "test_scoring_summary": test_scoring.summary,
            "test_review_mask_sha256": sha256_file(run / "test_review_mask.json"),
            "model_sha256": sha256_file(model_path), "selected_class_weight": model.class_weight,
            "sklearn_version": sklearn.__version__, "input": "original review text only",
            "features": cv["feature_spec"], "source_provenance": "user_submitted_labels; ABSA annotator/source fields unspecified in CSV",
            "model_selection": "three-fold product GroupKFold using train only; C=1 and presence threshold=0.5 fixed",
            "test_used_to_fit_or_select_model": False,
            "runtime_enabled": False, "deployment_ready": False, "model_reload_verified": True,
        }
        write_json(run / "model_metadata.json", metadata)
        training_notes(run, metadata, cv, report)
        if not args.csv_only:
            print("Archiving ABSA model and evaluation on SQL, runtime disabled...", flush=True)
            with AbsaAnnotationStore(server=args.server, database_name=args.database, initialize=False) as store:
                archived = store.archive_model_run(metadata["model_sha256"], model_path.read_bytes(), metadata, report)
            write_json(run / "sql_model_archive.json", archived)
        for path, digest in source_hashes.items():
            if sha256_file(path) != digest:
                raise RuntimeError("Source CSV changed during training.")
        files = {p.name: sha256_file(p) for p in run.iterdir() if p.is_file()}
        write_json(run / "run_manifest.json", {"status": "completed", "run_directory": str(run), "dataset_fingerprint": fingerprint, "files": files, "sources_unchanged": True})
        print(json.dumps({"status": "completed", "run_directory": str(run), "selected_candidate": cv["selected_candidate"], "test_joint_pair_micro_f1": report["joint_pair_micro"]["f1"], "test_macro_aspect_pair_f1": report["joint_pair_macro_aspect_f1"], "test_exact_match": report["exact_match_accuracy_complete_rows"], "runtime_enabled": False}, ensure_ascii=False), flush=True)
    except Exception as exc:
        if run is not None:
            write_json(run / "FAILED.json", {"error": str(exc), "traceback": traceback.format_exc(), "note": "An earlier successful SQL dataset import is retained; inspect import_report.json before resuming."})
        raise


if __name__ == "__main__":
    main()
