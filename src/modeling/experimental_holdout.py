"""Predict or score a frozen AI-assisted experiment on a manual holdout.

The saved training snapshot identifies the model's training examples; it is not
reinterpreted as manually annotated training data. This module never fits a
model, selects parameters, or changes the source labels or model artifacts.
"""

from __future__ import annotations

import hashlib
import json
from io import BytesIO
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from src.data_quality import dataset_fingerprint
from src.modeling.holdout_workflow import accepted_test_label_sources, annotation_progress
from src.modeling.sentiment_holdout import _holdout_targets, _holdout_texts, blocked_holdout_rows
from src.sentiment_schema import LABELS, SCHEMA_ID, compatible_model


def _read_snapshot(path):
    payload = Path(path).read_bytes()
    frame = pd.read_csv(BytesIO(payload), encoding="utf-8-sig", dtype=str, keep_default_na=False)
    return frame, hashlib.sha256(payload).hexdigest()


def _experimental_targets(test, index):
    """Reuse the strict target validator without changing source provenance."""
    scored = test.loc[index]
    if scored["annotation_status"].eq("needs_review").any():
        raise ValueError("Còn nhãn kiểm thử cần xem lại trước khi chấm điểm.")
    if scored["sentiment_manual"].str.strip().eq("").any():
        raise ValueError("Còn mẫu kiểm thử chưa gán nhãn. Chưa thể chấm điểm.")
    if not accepted_test_label_sources(scored).all():
        raise ValueError("Nhãn kiểm thử phải do người gán hoặc được trợ lý phân xử theo ủy quyền rõ ràng và đúng bộ nhãn.")
    canonical = test.copy(deep=True)
    assistant = canonical["sentiment_source"].eq("assistant_adjudicated") & accepted_test_label_sources(canonical)
    canonical.loc[assistant, "sentiment_source"] = "manual"
    return _holdout_targets(canonical, index)


def _run_experimental_holdout(training_path, test_path, model_path, metadata_path, *, score=False):
    if Path(training_path).resolve() == Path(test_path).resolve():
        raise ValueError("Tệp huấn luyện và kiểm thử phải là hai tệp riêng.")
    metadata_bytes = Path(metadata_path).read_bytes()
    metadata = json.loads(metadata_bytes.decode("utf-8-sig"))
    if not compatible_model(metadata) or metadata.get("label_source") != "ai_assisted":
        raise ValueError("Chỉ dùng mô hình thử nghiệm AI-assisted theo đúng bộ ba nhãn hiện tại.")
    training, training_sha256 = _read_snapshot(training_path)
    required = {"platform", "product_id", "review_id", "text", "label"}
    if required.difference(training.columns) or training.empty:
        raise ValueError("Ảnh chụp dữ liệu huấn luyện không đầy đủ.")
    if (training[["platform", "product_id", "review_id", "text"]].apply(
            lambda column: column.str.strip().eq("")).any().any()
            or not training["label"].isin(LABELS).all()):
        raise ValueError("Ảnh chụp huấn luyện có nội dung, định danh hoặc nhãn không hợp lệ.")
    training_fingerprint = dataset_fingerprint(training[["review_id", "text", "label"]])
    if (metadata.get("training_dataset_fingerprint") != training_fingerprint
            or metadata.get("training_samples") != len(training)):
        raise ValueError("Mô hình không khớp ảnh chụp bộ huấn luyện đã lưu.")
    test, test_sha256 = _read_snapshot(test_path)
    model_texts = _holdout_texts(test)
    overlaps = blocked_holdout_rows(test, training)
    if overlaps.any():
        raise ValueError(f"Có {int(overlaps.sum())} mẫu kiểm thử trùng sản phẩm, mã hoặc nội dung với train.")
    # No target filtering based on model predictions: scoring requires all of
    # the non-excluded reserved samples to have a complete authorized decision.
    targets = _experimental_targets(test, model_texts.index) if score else None
    progress = annotation_progress(test)
    model_bytes = Path(model_path).read_bytes()
    model_sha256 = hashlib.sha256(model_bytes).hexdigest()
    if metadata.get("model_sha256") != model_sha256:
        raise ValueError("Tệp mô hình không khớp mã kiểm tra trong thông tin mô hình.")
    model = joblib.load(BytesIO(model_bytes))
    predicted = np.asarray(model.predict(model_texts.copy()), dtype=object)
    if predicted.ndim != 1 or len(predicted) != len(model_texts) or not set(predicted).issubset(LABELS):
        raise ValueError("Mô hình trả về nhãn cảm xúc không hợp lệ.")
    outcomes = test.loc[model_texts.index].copy(deep=True)
    outcomes["sentiment_predicted"] = predicted
    source_distribution = {str(source): int(count) for source, count in outcomes["sentiment_source"].value_counts().items()}
    assistant_count = source_distribution.get("assistant_adjudicated", 0)
    report = {
        "protocol": "ai_assisted_independent_product_holdout" if score else "ai_assisted_independent_product_prediction",
        "label_source": "ai_assisted",
        "test_label_source": "human_with_assistant_adjudication" if assistant_count else "human",
        "test_label_source_distribution": source_distribution,
        "test_decision_source_distribution": {str(source): int(count) for source, count in test["sentiment_source"].value_counts().items()},
        "assistant_adjudicated_samples": assistant_count,
        "test_label_provenance_note": (
            "Human labels include explicitly user-authorized assistant adjudication; not a fully independent human gold standard."
            if assistant_count else "Human labels as supplied; individual annotation decisions were not independently verified."
        ),
        "label_schema": SCHEMA_ID,
        "training_samples": len(training),
        "training_dataset_fingerprint": training_fingerprint,
        "training_snapshot_sha256": training_sha256,
        "test_snapshot_sha256": test_sha256,
        "test_dataset_fingerprint": dataset_fingerprint(test),
        "model_sha256": model_sha256,
        "metadata_sha256": hashlib.sha256(metadata_bytes).hexdigest(),
        "artifact_binding_verified": True,
        "train_test_separation_checked": True,
        "reserved_samples": len(test),
        "predicted_samples": len(outcomes),
        "excluded_samples": progress["excluded"],
        "labelled_samples": progress["labelled"],
        "pending_samples": progress["pending"],
        "scored": score,
        "independent_test_available": score,
        "deployment_ready": False,
        "model_fitted_on_test": False,
        "test_used_for_tuning": False,
    }
    if not score:
        return report, outcomes
    precision, recall, f1, support = precision_recall_fscore_support(
        targets.to_numpy(), predicted, labels=list(LABELS), zero_division=0,
    )
    report.update({
        "test_samples": len(targets),
        "labels": list(LABELS),
        "class_distribution": {label: int(targets.eq(label).sum()) for label in LABELS},
        "accuracy": float(accuracy_score(targets, predicted)),
        "macro_precision": float(np.mean(precision)),
        "macro_recall": float(np.mean(recall)),
        "macro_f1": float(np.mean(f1)),
        "per_class": {
            label: {"precision": float(precision[i]), "recall": float(recall[i]),
                    "f1": float(f1[i]), "support": int(support[i])}
            for i, label in enumerate(LABELS)
        },
        "confusion_matrix": confusion_matrix(targets, predicted, labels=list(LABELS)).tolist(),
    })
    outcomes["sentiment_actual"] = targets.to_numpy()
    outcomes["correct"] = outcomes["sentiment_actual"].eq(outcomes["sentiment_predicted"])
    return report, outcomes


def predict_experimental_holdout(training_path, test_path, model_path, metadata_path, *, processed_path=None, reference_path=None):
    """Predict all non-excluded texts; pending manual labels do not block it."""
    return _run_experimental_holdout(training_path, test_path, model_path, metadata_path)


def evaluate_experimental_holdout(training_path, test_path, model_path, metadata_path, *, processed_path=None, reference_path=None):
    """Score complete manual/user-authorized adjudicated labels, keeping provenance."""
    return _run_experimental_holdout(training_path, test_path, model_path, metadata_path, score=True)
