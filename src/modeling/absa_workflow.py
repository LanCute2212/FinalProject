"""Shared SQL workflow for training and publishing the ABSA baseline."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import joblib
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from src.modeling.absa_baseline import evaluate_baseline, train_select_baseline
from src.modeling.absa_data import (
    ASPECTS, GUIDELINE_VERSION, apply_review_mask, dataset_from_frame,
    validate_disjoint,
)


REVIEW_MASK = {"1104186": ("quality", "packaging"), "10542150": ("quality",),
               "11226505": ("design",), "8312285": ("delivery",)}


def _frame_hash(frame: pd.DataFrame) -> str:
    payload = frame.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    return hashlib.sha256(payload).hexdigest()


def _safe_json(value):
    return json.loads(json.dumps(value, ensure_ascii=False, default=str))


def train_shared_absa(store, *, output_root: str | Path, progress=None) -> dict:
    """Train from authoritative SQL labels; never writes labels or auto-enables runtime."""
    def report(message):
        if progress:
            progress(message)
    bundle = store.load_absa_bundle()
    train_frame, test_frame = bundle.get("train", pd.DataFrame()), bundle.get("test", pd.DataFrame())
    if len(train_frame) != 4237 or len(test_frame) != 300:
        raise ValueError(f"ABSA SQL cần 4.237 train/300 test; hiện có {len(train_frame)}/{len(test_frame)}.")
    train_frame, test_frame = train_frame.copy(deep=True), test_frame.copy(deep=True)
    run_root = Path(output_root) / "data" / "processed" / "evaluation" / "absa"
    run = run_root / ("dashboard_" + datetime.now().strftime("%Y%m%d_%H%M%S_") + uuid4().hex[:8])
    run.mkdir(parents=True, exist_ok=False)
    snapshots = {}
    for name, frame in (("train", train_frame), ("test", test_frame)):
        path = run / f"{name}_sql_snapshot.csv"
        frame.to_csv(path, index=False, encoding="utf-8-sig")
        snapshots[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    train = dataset_from_frame(train_frame, source_path="sql:dbo.absa_training_data", source_sha256=snapshots["train"])
    test = dataset_from_frame(test_frame, source_path="sql:dbo.absa_test_data", source_sha256=snapshots["test"])
    split = validate_disjoint(train, test)
    test_scoring, mask_report = apply_review_mask(test, REVIEW_MASK)
    mask_report.update({"source": "Frozen label audit review_test_20261211; locked before fit", "review_aspects": REVIEW_MASK, "test_model_errors_used": False})
    (run / "test_review_mask.json").write_text(json.dumps(_safe_json(mask_report), ensure_ascii=False, indent=2), encoding="utf-8")
    (run / "input_validation.json").write_text(json.dumps(_safe_json({"train": train.summary, "test_submitted": test.summary, "test_scoring": test_scoring.summary, "split": split, "source_hashes": snapshots}), ensure_ascii=False, indent=2), encoding="utf-8")
    report("Đã đọc và kiểm tra nhãn ABSA trên SQL; cố định mask kiểm thử trước khi fit.")
    with threadpool_limits(limits=1):
        model, cv = train_select_baseline(train, random_state=42, n_splits=3)
        test_report, predictions = evaluate_baseline(model, test_scoring)
    model_path = run / "absa_baseline.joblib"
    joblib.dump(model, model_path, compress=3)
    model_bytes = model_path.read_bytes()
    model_sha = hashlib.sha256(model_bytes).hexdigest()
    restored = joblib.load(model_path)
    pd.testing.assert_frame_equal(model.predict_texts(test.texts[:3]), restored.predict_texts(test.texts[:3]))
    metadata = {
        "task": "aspect_opinion_pair_and_polarity", "guideline_version": GUIDELINE_VERSION,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "dataset_fingerprint": hashlib.sha256((train.source_sha256 + test.source_sha256).encode()).hexdigest(),
        "source_hashes": {"sql_train_snapshot": train.source_sha256, "sql_test_snapshot": test.source_sha256},
        "train_summary": train.summary, "test_submitted_summary": test.summary,
        "test_scoring_summary": test_scoring.summary, "selected_class_weight": model.class_weight,
        "model_sha256": model_sha, "features": cv.get("feature_spec", {}),
        "sklearn_version": sklearn.__version__, "model_reload_verified": True,
        "input": "original review text only", "model_selection": "three-fold product GroupKFold using train only",
        "test_used_to_fit_or_select_model": False, "runtime_enabled": False, "deployment_ready": False,
    }
    predictions["submitted_aspect_sentiment"] = test_frame["aspect_sentiment"].to_numpy()
    predictions.to_csv(run / "test_predictions.csv", index=False, encoding="utf-8-sig")
    (run / "cv_report.json").write_text(json.dumps(_safe_json(cv), ensure_ascii=False, indent=2), encoding="utf-8")
    (run / "test_report.json").write_text(json.dumps(_safe_json(test_report), ensure_ascii=False, indent=2), encoding="utf-8")
    (run / "model_metadata.json").write_text(json.dumps(_safe_json(metadata), ensure_ascii=False, indent=2), encoding="utf-8")
    (run / "test_review_mask.json").write_text(json.dumps({"review_aspects": REVIEW_MASK, **mask_report}, ensure_ascii=False, indent=2), encoding="utf-8")
    report("Đã fit train-only và chấm test đóng băng; đang lưu artifact bất biến.")
    archived = store.get_model_run(model_sha)
    if archived is None:
        archived = store.archive_model_run(model_sha, model_bytes, metadata, test_report)
    elif archived.get("model_bytes") != model_bytes or _safe_json(archived.get("report")) != _safe_json(test_report):
        raise ValueError("Artifact cùng SHA trên SQL có báo cáo khác; không ghi đè lịch sử.")
    else:
        archived = {**archived, "reused_existing": True, "original_metadata_preserved": True}
    result = {"run_id": model_sha, "model_sha256": model_sha, "run_directory": str(run),
              "cv": cv, "test_report": test_report, "mask": mask_report, "split": split,
              "archive": archived, "runtime_enabled": bool(archived.get("runtime_enabled")),
              "train_rows": len(train_frame), "test_rows": len(test_frame)}
    (run / "run_manifest.json").write_text(json.dumps(_safe_json({"status": "completed", **result}), ensure_ascii=False, indent=2), encoding="utf-8")
    for name, frame in (("train", train_frame), ("test", test_frame)):
        if _frame_hash(frame) != snapshots[name]:
            raise RuntimeError(f"Bản chụp SQL {name} thay đổi trong lượt huấn luyện.")
    return result
