"""Use only the explicitly selected SQL ABSA model, on original review text.

Predictions are kept apart from gold annotations and from overall sentiment.
The classifier emits opinion pairs; it does not extract evidence spans.
"""
from __future__ import annotations

from collections import OrderedDict
import hashlib
import io
from threading import RLock

import joblib
import numpy as np
import pandas as pd

from src.modeling.absa_baseline import ASPECTS, POLARITIES, SCHEMA_ID, AbsaBaselineModel
from src.storage.absa_store import AbsaAnnotationStore


TASK = "aspect_opinion_pair_and_polarity"
LABEL_NAMES = {"positive": "Tích cực", "negative": "Tiêu cực", "mixed": "Hỗn hợp"}
_MODEL_CACHE: OrderedDict[str, AbsaBaselineModel] = OrderedDict()
_CACHE_LOCK = RLock()
_CACHE_LIMIT = 4


def clear_absa_runtime_cache():
    """Explicit cache reset for app reloads/tests; never changes SQL selection."""
    with _CACHE_LOCK:
        _MODEL_CACHE.clear()


def _check_metadata(bundle):
    if not isinstance(bundle, dict) or bundle.get("runtime_enabled") is not True:
        raise ValueError("Mô hình ABSA chưa được chọn để dùng trên dashboard.")
    digest, run_id = bundle.get("model_sha256"), bundle.get("run_id")
    if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
        raise ValueError("Mã kiểm tra mô hình ABSA không hợp lệ.")
    if run_id != digest:
        raise ValueError("Mã lần chạy ABSA không khớp mô hình.")
    metadata = bundle.get("metadata")
    if (not isinstance(metadata, dict) or metadata.get("task") != TASK
            or metadata.get("guideline_version") != SCHEMA_ID
            or metadata.get("model_sha256") != digest):
        raise ValueError("Metadata mô hình ABSA không khớp nhiệm vụ, quy tắc hoặc mã kiểm tra.")
    # Archive metadata describes the original experimental run, which was
    # inactive. Its runtime_enabled=false is not rewritten on selection; the
    # authoritative approval is the separately selected SQL row above.
    return digest


def _check_model(model):
    if (not isinstance(model, AbsaBaselineModel)
            or model.guideline_version != SCHEMA_ID
            or len(model.presence_heads) != len(ASPECTS)
            or len(model.sentiment_heads) != len(ASPECTS)
            or not 0 <= model.presence_threshold <= 1):
        raise ValueError("Artifact không phải mô hình baseline ABSA tương thích.")
    return model


def load_active_absa(*, server=None, database=None):
    """Load the active SQL run, checking approval on every call before caching.

    Only small metadata/report fields are read on a warm cache. A model blob is
    fetched/deserialized once per SHA-256. There is no local/latest fallback.
    Absent active selection returns None; connection/corruption errors raise.
    """
    with AbsaAnnotationStore(
        server=server, database_name=database, initialize=False, check_database=False
    ) as store:
        selected = store.active_model_run(include_model=False)
        if selected is None:
            return None
        digest = _check_metadata(selected)
        with _CACHE_LOCK:
            model = _MODEL_CACHE.get(digest)
            if model is None:
                artifact = store.get_model_run(selected["run_id"])
                if artifact is None:
                    raise ValueError("Không tìm thấy artifact của mô hình ABSA đã chọn.")
                if _check_metadata(artifact) != digest or artifact["metadata"] != selected["metadata"]:
                    raise ValueError("Lựa chọn mô hình ABSA thay đổi trong khi tải; hãy tải lại.")
                payload = artifact.get("model_bytes")
                if not isinstance(payload, bytes) or hashlib.sha256(payload).hexdigest() != digest:
                    raise ValueError("Bytes mô hình ABSA không khớp mã kiểm tra.")
                model = _check_model(joblib.load(io.BytesIO(payload)))
                _MODEL_CACHE[digest] = model
                while len(_MODEL_CACHE) > _CACHE_LIMIT:
                    _MODEL_CACHE.popitem(last=False)
            else:
                _check_model(model)
                _MODEL_CACHE.move_to_end(digest)
        return {
            "model": model, "model_sha256": digest, "run_id": selected["run_id"],
            "metadata": selected["metadata"], "report": selected.get("report", {}),
            "runtime_enabled": True,
        }


def _raw_inputs(frame):
    """Resolve original-text fallbacks positionally, including duplicate indexes."""
    text = np.full(len(frame), "", dtype=object)
    for name in ("comment_text_raw", "comment_text", "text"):
        if name not in frame:
            continue
        values = frame[name].astype("string").fillna("").to_numpy(dtype=str)
        empty = np.asarray([not value.strip() for value in text], dtype=bool)
        text[empty] = values[empty]
    return text


def _truth(series):
    return series.astype("string").fillna("").str.strip().str.casefold().isin({"true", "1", "1.0"}).to_numpy(dtype=bool)


def _eligible_rows(frame, raw):
    eligible = np.asarray([bool(value.strip()) for value in raw], dtype=bool)
    for name in ("is_valid_for_text_analysis", "is_valid_for_analysis"):
        if name in frame:
            eligible &= _truth(frame[name])
            break
    if "is_spam" in frame:
        eligible &= ~_truth(frame["is_spam"])
    if "platform" in frame:
        mock = frame["platform"].astype("string").fillna("").str.casefold().str.startswith("mock_").to_numpy(dtype=bool)
        eligible &= ~mock
    return eligible


def apply_absa_model(frame: pd.DataFrame, bundle):
    """Return predictions aligned to input positions without changing any gold.

    A predicted row with no emitted pair is a model decision; unavailable,
    ineligible and no-vocabulary rows are distinct and must not count as a
    confident no-opinion prediction. Raw text is the sole model input.
    """
    result = frame.copy(deep=True)
    n = len(result)
    raw = _raw_inputs(result)
    eligible = _eligible_rows(result, raw)
    statuses = np.full(n, "not_eligible", dtype=object)
    statuses[eligible] = "unavailable"
    predictions = np.full(n, "", dtype=object)
    digests = np.full(n, "", dtype=object)
    run_ids = np.full(n, "", dtype=object)
    sources = np.full(n, "unavailable", dtype=object)
    sentiments = {a: np.full(n, "", dtype=object) for a in ASPECTS}
    probabilities = {
        name: np.full(n, np.nan, dtype=float)
        for a in ASPECTS
        for name in [f"pred_{a}_presence_probability", *[f"pred_{a}_{s}_conditional_probability" for s in POLARITIES]]
    }
    if bundle is not None:
        digest = _check_metadata(bundle)
        model = _check_model(bundle.get("model"))
        positions = np.flatnonzero(eligible)
        if len(positions):
            # No frame metadata, cleaned text or source annotation is passed.
            inferred = model.predict_texts(raw[positions])
            if len(inferred) != len(positions):
                raise ValueError("Số hàng dự đoán ABSA không khớp đầu vào.")
            inferred_status = inferred["prediction_status"].to_numpy(dtype=str)
            if not set(inferred_status) <= {"predicted", "no_vocabulary"}:
                raise ValueError("Trạng thái dự đoán ABSA không hợp lệ.")
            predictions[positions] = inferred["aspect_sentiment_predicted"].to_numpy(dtype=str)
            statuses[positions] = inferred_status
            digests[positions], run_ids[positions] = digest, bundle["run_id"]
            sources[positions] = "trained_absa_baseline"
            for a in ASPECTS:
                values = inferred[f"pred_{a}_sentiment"].to_numpy(dtype=str)
                if not set(values) <= {"", *POLARITIES}:
                    raise ValueError("Mô hình ABSA trả cảm xúc không hợp lệ.")
                sentiments[a][positions] = values
            for name, values in probabilities.items():
                if name in inferred:
                    values[positions] = pd.to_numeric(inferred[name], errors="raise").to_numpy(dtype=float)
    result["aspect_sentiment_predicted"] = predictions
    result["absa_prediction_status"] = statuses
    result["absa_model_sha256"] = digests
    result["absa_model_run_id"] = run_ids
    result["absa_prediction_source"] = sources
    for a, values in sentiments.items():
        result[f"pred_{a}_sentiment"] = values
    for name, values in probabilities.items():
        result[name] = values
    return result


LONG_COLUMNS = (
    "source_position", "source_index", "platform", "product_id", "review_id",
    "product_name", "text", "aspect", "sentiment", "sentiment_label",
    "sentiment_label_VN", "absa_model_sha256", "absa_model_run_id",
    "prediction_source", "presence_probability", "sentiment_probability",
)


def absa_prediction_rows(frame: pd.DataFrame):
    """Expand successful inferred pairs, preserving source position/identity.

    No evidence field is synthesized. The source text is shown as context;
    optional classifier scores are uncalibrated, not extracted justification.
    """
    if frame.empty or "absa_prediction_status" not in frame:
        return pd.DataFrame(columns=LONG_COLUMNS)
    # Read whole columns: building one Series per review took most of the time
    # needed to draw the overview.
    def column(name, default):
        return frame[name].tolist() if name in frame else [default] * len(frame)

    predicted = [position for position, state in enumerate(column("absa_prediction_status", ""))
                 if isinstance(state, str) and state == "predicted"]
    sentiments = {aspect: column(f"pred_{aspect}_sentiment", "") for aspect in ASPECTS}
    pairs = [
        (position, aspect, sentiments[aspect][position])
        for position in predicted for aspect in ASPECTS
        if isinstance(sentiments[aspect][position], str) and sentiments[aspect][position] in POLARITIES
    ]
    if not pairs:
        return pd.DataFrame(columns=LONG_COLUMNS)
    positions = [position for position, _, _ in pairs]
    labels = [LABEL_NAMES[sentiment] for _, _, sentiment in pairs]
    presence = {a: column(f"pred_{a}_presence_probability", np.nan) for a in ASPECTS}
    conditional = {(a, s): column(f"pred_{a}_{s}_conditional_probability", np.nan)
                   for a in ASPECTS for s in POLARITIES}

    def take(name, default=""):
        values = column(name, default)
        return [values[position] for position in positions]

    text, index = _raw_inputs(frame), frame.index
    return pd.DataFrame({
        "source_position": positions, "source_index": [index[position] for position in positions],
        **{name: take(name) for name in ("platform", "product_id", "review_id", "product_name")},
        "text": [text[position] for position in positions],
        "aspect": [aspect for _, aspect, _ in pairs], "sentiment": [sentiment for _, _, sentiment in pairs],
        "sentiment_label": labels, "sentiment_label_VN": labels,
        "absa_model_sha256": take("absa_model_sha256"), "absa_model_run_id": take("absa_model_run_id"),
        "prediction_source": take("absa_prediction_source", "trained_absa_baseline"),
        "presence_probability": [presence[a][position] for position, a, _ in pairs],
        "sentiment_probability": [conditional[a, s][position] for position, a, s in pairs],
    }, columns=LONG_COLUMNS)
