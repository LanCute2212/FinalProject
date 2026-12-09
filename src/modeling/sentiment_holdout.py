"""Evaluate a saved sentiment model on human-labelled, unseen products.

The holdout is never fitted, used for tuning, or written back to model metadata.
Rows may be reserved before annotation; every reserved row must be labelled
or explicitly excluded before an evaluation can produce metrics.
"""

from __future__ import annotations

import hashlib
import json
import re
from io import BytesIO
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, confusion_matrix, precision_recall_fscore_support

from src.data_quality import dataset_fingerprint, normalize_text
from src.modeling.sentiment_evaluation import LABELS, LABEL_MAP, load_audited_training_data
from src.sentiment_schema import SCHEMA_ID, compatible_model


_TEXT_COLUMNS = (
    "text", "comment_text_raw", "comment_text", "text_model",
    "comment_text_clean", "comment_text_segmented", "canonical_text",
)


def _identifier(value: Any) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def _texts(row) -> set[str]:
    # Underscores represent token boundaries in the Vietnamese preprocessor.
    # Compare both representations without changing what the model receives.
    texts = {
        re.sub(r"\s+", " ", text.replace("_", " ")).strip()
        for column in _TEXT_COLUMNS
        if (text := normalize_text(row.get(column)))
    }
    return texts - {""}


def blocked_holdout_rows(
    frame: pd.DataFrame, opposite: pd.DataFrame, *, match_products: bool = True,
) -> pd.Series:
    """Mask rows exposed to the opposite split by product, review or text.

    Product identity is platform + product_id. For older labels missing that
    ID, platform + normalized product_name is a conservative fallback. Equal
    names do not join two known, different product IDs. Missing-platform legacy
    review IDs conservatively block the same review ID on any platform.
    """
    if frame.empty or opposite.empty:
        return pd.Series(False, index=frame.index, dtype=bool)

    def text_values(source):
        values = set()
        for column in _TEXT_COLUMNS:
            if column not in source:
                continue
            normalized = (
                source[column].astype("string").fillna("")
                .str.replace("_", " ", regex=False)
                .str.normalize("NFC").str.casefold()
                .str.replace(r"\s+", " ", regex=True).str.strip()
            )
            values.update(normalized[normalized.ne("")].tolist())
        return values

    def normalized_series(source, column):
        if column not in source:
            return pd.Series("", index=source.index, dtype="string")
        return (
            source[column].astype("string").fillna("")
            .str.normalize("NFC").str.casefold().str.replace("_", " ", regex=False)
            .str.replace(r"\s+", " ", regex=True).str.strip()
        )

    def ids(source, column):
        if column not in source:
            return pd.Series("", index=source.index, dtype="string")
        return source[column].astype("string").fillna("").str.strip()

    platform_other = normalized_series(opposite, "platform")
    product_other = ids(opposite, "product_id")
    name_other = normalized_series(opposite, "product_name")
    review_other = ids(opposite, "review_id")
    product_ids = set(zip(platform_other[platform_other.ne("") & product_other.ne("")],
                          product_other[platform_other.ne("") & product_other.ne("")]))
    product_names = set(zip(platform_other[platform_other.ne("") & name_other.ne("")],
                            name_other[platform_other.ne("") & name_other.ne("")]))
    legacy = platform_other.ne("") & product_other.eq("") & name_other.ne("")
    legacy_names = set(zip(platform_other[legacy], name_other[legacy]))
    scoped = platform_other.ne("") & review_other.ne("")
    scoped_ids = set(zip(platform_other[scoped], review_other[scoped]))
    unscoped_ids = set(review_other[review_other.ne("") & platform_other.eq("")])
    all_ids = set(review_other[review_other.ne("")])
    known_texts = text_values(opposite)

    platform = normalized_series(frame, "platform")
    product = ids(frame, "product_id")
    name = normalized_series(frame, "product_name")
    review = ids(frame, "review_id")
    blocked = pd.Series(False, index=frame.index, dtype=bool)
    scoped_candidates = platform.ne("")
    if match_products:
        product_key = pd.Series(list(zip(platform, product)), index=frame.index)
        same_known_product = product.ne("") & product_key.isin(product_ids)
        name_key = pd.Series(list(zip(platform, name)), index=frame.index)
        same_legacy_product = name.ne("") & name_key.isin(legacy_names)
        same_legacy_candidate = product.eq("") & name.ne("") & name_key.isin(product_names)
        blocked |= scoped_candidates & (same_known_product | same_legacy_product | same_legacy_candidate)
    review_key = pd.Series(list(zip(platform, review)), index=frame.index)
    blocked |= review.ne("") & (review_key.isin(scoped_ids) | review.isin(unscoped_ids))
    blocked |= platform.eq("") & review.ne("") & review.isin(all_ids)
    if known_texts:
        for column in _TEXT_COLUMNS:
            if column in frame:
                value = normalized_series(frame, column)
                blocked |= value.ne("") & value.isin(known_texts)
    return blocked


def training_exposure(
    original: pd.DataFrame, audited: pd.DataFrame, processed: pd.DataFrame | None,
) -> pd.DataFrame:
    """Resolve product identities of older labels before checking separation."""
    exposed = pd.concat([original, audited], ignore_index=True)
    if "canonical_platform" in exposed:
        platform = exposed.get("platform", pd.Series("", index=exposed.index)).fillna("")
        exposed["platform"] = platform.where(platform.astype(str).str.strip().ne(""), exposed["canonical_platform"])
    if processed is not None and {"platform", "review_id"}.issubset(processed):
        keys = ["platform", "review_id"]
        linked = blocked_holdout_rows(
            processed[keys], exposed.reindex(columns=keys), match_products=False,
        )
        exposed = pd.concat([exposed, processed.loc[linked]], ignore_index=True)
    return exposed


def _read_labels(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(
        path, encoding="utf-8-sig",
        dtype={"platform": "string", "product_id": "string", "review_id": "string"},
    )


def _first_text(row, columns: tuple[str, ...]) -> str:
    return next((str(row[column]) for column in columns if _identifier(row.get(column))), "")


def _holdout_texts(frame: pd.DataFrame) -> pd.Series:
    if frame.empty:
        raise ValueError("Tập kiểm thử độc lập chưa có đánh giá. Hãy chọn mẫu và gán nhãn trước.")
    required = {"platform", "review_id"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError("Tệp kiểm thử thiếu cột: " + ", ".join(sorted(missing)))
    excluded = frame.get("annotation_status", pd.Series("", index=frame.index)).map(normalize_text).eq("excluded")
    scored = frame.loc[~excluded]
    if scored.empty:
        raise ValueError("Tập kiểm thử chưa có đánh giá để chấm sau khi bỏ qua các mẫu đã loại.")
    review_keys: set[tuple[str, str]] = set()
    seen_texts: set[str] = set()
    model_texts = {}
    for index, row in frame.iterrows():
        platform = normalize_text(row.get("platform"))
        review_id = _identifier(row.get("review_id"))
        if not platform or not review_id:
            raise ValueError("Mỗi đánh giá kiểm thử phải có mã sàn và mã đánh giá.")
        if platform.startswith("mock_"):
            raise ValueError("Không dùng đánh giá mô phỏng trong tập kiểm thử độc lập.")
        if not (_identifier(row.get("product_id")) or normalize_text(row.get("product_name"))):
            raise ValueError("Đánh giá kiểm thử thiếu mã hoặc tên sản phẩm; chưa xác minh được độc lập theo sản phẩm.")
        raw = _first_text(row, ("text", "comment_text_raw", "comment_text"))
        if not raw:
            raise ValueError("Tập kiểm thử có nhận xét rỗng; không thể đánh giá cảm xúc.")
        model_text = _first_text(row, ("text_model",)) if "text_model" in frame else raw
        if not model_text and not excluded.loc[index]:
            raise ValueError("Tập kiểm thử còn nội dung chưa chuẩn bị (text_model rỗng).")
        key = (platform, review_id)
        texts = _texts(row)
        if key in review_keys or seen_texts.intersection(texts):
            raise ValueError("Tập kiểm thử có đánh giá hoặc nội dung trùng lặp; hãy xử lý trước khi chấm điểm.")
        review_keys.add(key)
        seen_texts.update(texts)
        if not excluded.loc[index]:
            model_texts[index] = model_text
    return pd.Series(model_texts, dtype="string")


def _holdout_targets(frame: pd.DataFrame, index: pd.Index) -> pd.Series:
    if not {"sentiment_manual", "sentiment_source"}.issubset(frame):
        raise ValueError("Chưa có nhãn chuẩn để chấm điểm; máy vẫn có thể dự đoán trước.")
    scored = frame.loc[index]
    if "annotation_status" in scored and scored["annotation_status"].eq("needs_review").any():
        raise ValueError("Còn nhãn cũ cần xem lại theo bộ Tích cực, Tiêu cực, Hỗn hợp.")
    pending = scored["sentiment_manual"].map(normalize_text).eq("")
    if pending.any():
        raise ValueError(f"Còn {int(pending.sum())} đánh giá kiểm thử chưa gán nhãn. Chưa thể chấm điểm.")
    if not scored["sentiment_source"].map(normalize_text).eq("manual").all():
        raise ValueError("Nhãn chuẩn kiểm thử phải do người gán (sentiment_source = manual).")
    labels = scored["sentiment_manual"].map(normalize_text).map(
        {normalize_text(key): value for key, value in LABEL_MAP.items()}
    )
    if labels.isna().any():
        raise ValueError("Tập kiểm thử có nhãn không hợp lệ; chỉ dùng Tiêu cực, Hỗn hợp hoặc Tích cực.")
    if set(labels) != set(LABELS):
        raise ValueError("Tập kiểm thử phải có đủ cả ba lớp: Tiêu cực, Hỗn hợp và Tích cực.")
    return labels


def _run_holdout(
    training_path: str | Path,
    test_path: str | Path,
    model_path: str | Path,
    metadata_path: str | Path,
    *,
    processed_path: str | Path | None = None,
    reference_path: str | Path | None = None,
    score: bool = False,
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Validate an independent test, call only ``predict``, and return results.

    Metrics are descriptive; passing them never marks a model deployable. The
    caller chooses when to freeze/evaluate the holdout and where to save its
    report. All source files and the model remain unchanged.
    """
    if Path(training_path).resolve() == Path(test_path).resolve():
        raise ValueError("Tệp huấn luyện và kiểm thử phải là hai tệp riêng.")
    if reference_path is not None and Path(reference_path).resolve() == Path(test_path).resolve():
        raise ValueError("Tệp tham chiếu cũ không phải tập kiểm thử độc lập mới.")
    metadata_bytes = Path(metadata_path).read_bytes()
    metadata = json.loads(metadata_bytes.decode("utf-8-sig"))
    if not compatible_model(metadata):
        raise ValueError("Mô hình cũ không khớp bộ nhãn Tích cực, Tiêu cực, Hỗn hợp. Hãy bổ sung nhãn Hỗn hợp và huấn luyện lại.")
    test = _read_labels(test_path)
    model_texts = _holdout_texts(test)
    targets = _holdout_targets(test, model_texts.index) if score else None
    original_training = _read_labels(training_path)
    training, _, audit = load_audited_training_data(
        training_path, processed_path=processed_path, reference_path=reference_path,
        holdout_path=test_path,
    )
    # Include rejected training rows too: they may have been seen or labelled
    # in previous experiments even when the latest audit quarantines them.
    processed = _read_labels(processed_path) if processed_path is not None and Path(processed_path).exists() else None
    exposed = training_exposure(original_training, training, processed)
    overlaps = blocked_holdout_rows(test, exposed)
    if overlaps.any():
        raise ValueError(f"Có {int(overlaps.sum())} đánh giá kiểm thử trùng sản phẩm, mã hoặc nội dung với dữ liệu huấn luyện.")
    if reference_path is not None and Path(reference_path).exists():
        reference = _read_labels(reference_path)
        if blocked_holdout_rows(test, reference, match_products=False).any():
            raise ValueError("Tập kiểm thử có mã hoặc nội dung đã xuất hiện trong tệp tham chiếu cũ; cần chọn mẫu mới.")
    training_fingerprint = audit["training_dataset_fingerprint"]
    if metadata.get("training_dataset_fingerprint") != training_fingerprint:
        raise ValueError("Mô hình không khớp bộ nhãn huấn luyện hiện tại. Hãy huấn luyện lại rồi mới kiểm thử.")
    model_bytes = Path(model_path).read_bytes()
    model_hash = hashlib.sha256(model_bytes).hexdigest()
    if metadata.get("model_sha256") and metadata["model_sha256"] != model_hash:
        raise ValueError("Tệp mô hình không khớp mã kiểm tra trong thông tin mô hình.")
    model = joblib.load(BytesIO(model_bytes))
    predicted = np.asarray(model.predict(model_texts.copy()), dtype=object)
    if predicted.ndim != 1 or len(predicted) != len(model_texts) or not set(predicted).issubset(LABELS):
        raise ValueError("Mô hình trả về nhãn cảm xúc không hợp lệ.")
    binding = {
        "training_dataset_fingerprint": training_fingerprint,
        "test_dataset_fingerprint": dataset_fingerprint(test),
        "model_sha256": model_hash,
        "metadata_sha256": hashlib.sha256(metadata_bytes).hexdigest(),
        "artifact_binding_verified": bool(metadata.get("model_sha256")),
        "deployment_ready": False,
        "label_schema": SCHEMA_ID,
    }
    outcomes = test.loc[model_texts.index].copy(deep=True)
    outcomes["sentiment_predicted"] = predicted
    if not score:
        return {
            "protocol": "independent_product_prediction",
            "predicted_samples": int(len(outcomes)),
            "scored": False,
            **binding,
        }, outcomes
    precision, recall, f1, support = precision_recall_fscore_support(
        targets.to_numpy(), predicted, labels=list(LABELS), zero_division=0,
    )
    metrics = {
        "protocol": "independent_product_holdout",
        "test_samples": int(len(targets)),
        "reserved_samples": int(len(test)),
        "excluded_samples": int(len(test) - len(targets)),
        "class_distribution": {label: int((targets == label).sum()) for label in LABELS},
        "labels": list(LABELS),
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
        **binding,
        "independent_test_available": True,
        "scored": True,
        "sample_size_note": "Cỡ mẫu thực tế được báo theo lớp; điểm số không tự xác nhận đủ mẫu hoặc đạt tiêu chí triển khai.",
    }
    outcomes["sentiment_actual"] = targets.to_numpy()
    outcomes["correct"] = outcomes["sentiment_actual"].eq(outcomes["sentiment_predicted"])
    return metrics, outcomes


def predict_holdout(training_path, test_path, model_path, metadata_path, *, processed_path=None, reference_path=None):
    """Predict reserved texts without requiring gold labels or fitting the model."""
    return _run_holdout(
        training_path, test_path, model_path, metadata_path,
        processed_path=processed_path, reference_path=reference_path,
    )


def evaluate_holdout(training_path, test_path, model_path, metadata_path, *, processed_path=None, reference_path=None):
    """Score the frozen candidate against human labels without fitting it."""
    return _run_holdout(
        training_path, test_path, model_path, metadata_path,
        processed_path=processed_path, reference_path=reference_path, score=True,
    )
