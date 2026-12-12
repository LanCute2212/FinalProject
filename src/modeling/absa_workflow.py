"""Train reproducible ABSA snapshots from SQL without editing or activating labels."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

import joblib
import numpy as np
import pandas as pd
import sklearn
from threadpoolctl import threadpool_limits

from src.modeling.absa_baseline import evaluate_baseline, train_select_baseline
from src.modeling.absa_data import (
    ASPECTS, GUIDELINE_VERSION, apply_review_mask, dataset_from_frame,
    sha256_file, validate_disjoint,
)


REVIEW_MASK = {"1104186": ("quality", "packaging"), "10542150": ("quality",),
               "11226505": ("design",), "8312285": ("delivery",)}


def _frame_hash(frame: pd.DataFrame) -> str:
    return hashlib.sha256(frame.to_csv(index=False).encode("utf-8-sig")).hexdigest()


def _json_default(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, (datetime, Path)):
        return value.isoformat() if isinstance(value, datetime) else str(value)
    # In particular, model bytes must never be converted to a huge string.
    raise TypeError(f"Unsupported JSON value: {type(value).__name__}")


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False,
                               default=_json_default) + "\n", encoding="utf-8")


def _verify_snapshots(bundle, frames, hashes, run):
    for name, frame in frames.items():
        pd.testing.assert_frame_equal(bundle[name], frame)
        if (_frame_hash(frame) != hashes[name]
                or sha256_file(run / f"{name}_sql_snapshot.csv") != hashes[name]):
            raise RuntimeError(f"Bản chụp SQL {name} thay đổi trong lượt huấn luyện.")


def train_shared_absa(store, *, output_root: str | Path, progress=None,
                      expected_counts: dict[str, int] | None = None) -> dict:
    """Select only on train, score a frozen test and archive without activation.

    A run records the exact SQL snapshot, versions, pre-fit review mask and all
    artifact hashes. Counts may be pinned explicitly by an importer; the admin
    workflow otherwise supports later valid dataset revisions without editing
    this function. Empty/invalid/overlapping splits always fail before fitting.
    """
    notify = progress or (lambda message: None)
    run, phase, archive_saved = None, "read_sql", False
    try:
        bundle = store.load_absa_bundle()
        if not all(name in bundle and isinstance(bundle[name], pd.DataFrame)
                   and not bundle[name].empty for name in ("train", "test")):
            raise ValueError("Cần cả hai tập ABSA train/test không rỗng trên SQL.")
        frames = {name: bundle[name].copy(deep=True) for name in ("train", "test")}
        if expected_counts is not None:
            for name, expected in expected_counts.items():
                if name not in frames or len(frames[name]) != expected:
                    raise ValueError(f"Số hàng ABSA {name} không khớp bản đã xác nhận: {expected}.")
        now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
        run = (Path(output_root) / "data/processed/evaluation/absa"
               / (now.strftime("dashboard_%Y%m%d_%H%M%S_") + uuid4().hex[:8]))
        run.mkdir(parents=True, exist_ok=False)
        phase = "snapshot_and_validation"
        hashes, datasets = {}, {}
        for name, frame in frames.items():
            path = run / f"{name}_sql_snapshot.csv"
            frame.to_csv(path, index=False, encoding="utf-8-sig")
            hashes[name] = sha256_file(path)
            datasets[name] = dataset_from_frame(frame, source_path=f"sql:dbo.absa_{name}_data",
                                                 source_sha256=hashes[name])
        train, test = datasets["train"], datasets["test"]
        split = validate_disjoint(train, test)
        test_scoring, mask = apply_review_mask(test, REVIEW_MASK)
        mask.update({"source": "Frozen label audit review_test_20261211; locked before fit",
                     "review_aspects": REVIEW_MASK, "test_model_errors_used": False})
        mask_path = run / "test_review_mask.json"
        _write_json(mask_path, mask)
        mask_hash = sha256_file(mask_path)
        _write_json(run / "input_validation.json", {
            "train": train.summary, "test_submitted": test.summary,
            "test_scoring": test_scoring.summary, "split": split, "source_hashes": hashes,
        })
        notify("Đã kiểm tra nhãn SQL và lưu mask kiểm thử trước khi fit.")
        phase = "train_only_selection"
        with threadpool_limits(limits=1):
            model, cv = train_select_baseline(train, random_state=42, n_splits=3)
        _write_json(run / "cv_report.json", cv)
        notify("Đã chọn mô hình bằng CV trên train; đang chấm test độc lập.")
        phase = "score_frozen_test"
        with threadpool_limits(limits=1):
            test_report, predictions = evaluate_baseline(model, test_scoring)
        predictions = predictions.copy(deep=True)
        predictions["submitted_aspect_sentiment"] = test.frame["aspect_sentiment"].to_numpy()
        predictions["submitted_absa_complete"] = test.frame["absa_complete"].to_numpy()
        predictions["eligible_for_exact_match"] = test_scoring.complete
        for j, aspect in enumerate(ASPECTS):
            predictions[f"score_{aspect}_known"] = test_scoring.presence_mask[:, j]
        predictions.to_csv(run / "test_predictions.csv", index=False, encoding="utf-8-sig")
        _write_json(run / "test_report.json", test_report)
        phase = "serialize_and_verify"
        model_path = run / "absa_baseline.joblib"
        joblib.dump(model, model_path, compress=3)
        payload, digest = model_path.read_bytes(), sha256_file(model_path)
        restored = joblib.load(model_path)
        pd.testing.assert_frame_equal(model.predict_texts(test.texts[:3]),
                                      restored.predict_texts(test.texts[:3]))
        metadata = {
            "task": "aspect_opinion_pair_and_polarity", "guideline_version": GUIDELINE_VERSION,
            "created_at": now.isoformat(),
            "dataset_fingerprint": hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest(),
            "source": "shared_sql_absa_annotations", "source_hashes": hashes,
            "train_summary": train.summary, "test_submitted_summary": test.summary,
            "test_scoring_summary": test_scoring.summary, "selected_class_weight": model.class_weight,
            "test_review_mask_sha256": mask_hash, "model_sha256": digest,
            "features": cv.get("feature_spec", {}), "sklearn_version": sklearn.__version__,
            "model_reload_verified": True, "input": "original review text only",
            "model_selection": "three-fold product GroupKFold using train only; C=1, threshold=0.5 fixed",
            "test_used_to_fit_or_select_model": False,
            "source_provenance": "ABSA provenance retained; unspecified annotator/source fields remain unspecified",
            "runtime_enabled": False, "deployment_ready": False,
        }
        _write_json(run / "model_metadata.json", metadata)
        _verify_snapshots(bundle, frames, hashes, run)
        if sha256_file(mask_path) != mask_hash:
            raise RuntimeError("Mask kiểm thử thay đổi sau khi fit; chưa lưu model vào SQL.")
        notify("Đã kiểm chứng artifact và nguồn không đổi; đang lưu model trên SQL.")
        phase = "archive_sql_model"
        existing = store.get_model_run(digest)
        if existing is None:
            saved = store.archive_model_run(digest, payload, metadata, test_report)
            archive = {k: v for k, v in saved.items() if k != "model_bytes"}
        else:
            if (existing.get("model_bytes") != payload or existing.get("model_sha256") != digest
                    or existing.get("report") != test_report):
                raise ValueError("Artifact cùng SHA trên SQL có báo cáo khác; không ghi đè lịch sử.")
            archive = {
                "run_id": digest, "model_sha256": digest, "reused_existing": True,
                "original_metadata_preserved": True,
                "original_created_at": existing.get("metadata", {}).get("created_at"),
                "original_dataset_fingerprint": existing.get("metadata", {}).get("dataset_fingerprint"),
                "runtime_enabled": bool(existing.get("runtime_enabled")),
            }
        archive_saved = True
        _write_json(run / "sql_model_archive.json", archive)
        phase = "write_manifest"
        _write_json(run / "run_manifest.json", {
            "status": "completed", "created_at": now.isoformat(), "run_id": digest,
            "dataset_fingerprint": metadata["dataset_fingerprint"], "source_hashes": hashes,
            "source_labels_changed": False, "activation_requested": False,
            "archive": archive,
            "files": {p.name: sha256_file(p) for p in run.iterdir() if p.is_file()},
        })
        return {"run_id": digest, "model_sha256": digest, "run_directory": str(run),
                "metadata": metadata, "cv": cv, "test_report": test_report,
                "mask": mask, "split": split, "archive": archive,
                "runtime_enabled": bool(archive.get("runtime_enabled")),
                "train_rows": len(frames["train"]), "test_rows": len(frames["test"])}
    except Exception as exc:
        if run is not None:
            _write_json(run / "FAILED.json", {
                "status": "failed", "phase": phase, "error": str(exc),
                "sql_model_archive_saved": archive_saved,
                "source_labels_changed": False, "activation_requested": False,
            })
        raise
