"""One trained sentiment predictor for reports, newly collected and typed text."""
from __future__ import annotations

import hashlib
import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.sentiment_schema import LABELS, LABEL_NAMES, compatible_model


def load_shared_runtime_paths(root, *, server=None, database=None):
    """Synchronize model artifacts without requiring a Streamlit session."""
    from src.storage.sentiment_bundle_store import SentimentBundleStore, materialize_bundle
    with SentimentBundleStore(
        server=server, database_name=database, initialize=False, check_database=False
    ) as store:
        bundle = store.active_bundle()
    return materialize_bundle(Path(root), bundle)


def check_bundle(files: dict, manifest: dict) -> None:
    """Prove that a bundle loads and predicts before anyone switches to it."""
    from tempfile import TemporaryDirectory

    from src.storage.sentiment_bundle_store import materialize_bundle, pack_bundle
    payload, complete = pack_bundle(files, {**manifest, "runtime_enabled": True})
    digest = hashlib.sha256(payload).hexdigest()
    with TemporaryDirectory(prefix="sentiment_bundle_check_") as directory:
        paths = materialize_bundle(Path(directory), (digest, digest, payload, complete))
        model, _ = _load_model.__wrapped__(str(paths["model"]), str(paths["metadata"]), str(paths["approval"]), ())
        if not set(model.predict(["sản_phẩm tốt", "hàng bị lỗi"])).issubset(LABELS):
            raise ValueError("Mô hình trả về nhãn không hợp lệ.")


def _truth(values):
    return values.astype("string").fillna("").str.strip().str.casefold().isin({"true", "1", "1.0"})


@lru_cache(maxsize=4)
def _load_model(model_path, metadata_path, approval_path, signatures):
    metadata = json.loads(Path(metadata_path).read_text(encoding="utf-8"))
    approval = json.loads(Path(approval_path).read_text(encoding="utf-8"))
    digest = hashlib.sha256(Path(model_path).read_bytes()).hexdigest()
    if (not compatible_model(metadata) or metadata.get("model_sha256") != digest
            or approval.get("model_sha256") != digest
            or approval.get("runtime_enabled") is not True
            or approval.get("runtime_scope") != "project_dashboard"):
        raise ValueError("Mô hình cảm xúc chưa được chọn hoặc không khớp mã kiểm tra.")
    model = joblib.load(model_path)
    if set(model.classes_) != set(LABELS):
        raise ValueError("Mô hình cảm xúc không khớp bộ ba nhãn.")
    return model, digest


def model_inputs(frame):
    """Use segmented model text; process raw-only text with the training preprocessor."""
    original_index = frame.index
    # Resolve and preprocess by row position. Source indexes may be duplicated
    # after concatenation; label-based assignment must not cross review rows.
    frame = frame.reset_index(drop=True)
    texts = pd.Series("", index=frame.index, dtype="string")
    for column in ("text_model", "comment_text_segmented"):
        if column in frame:
            candidate = frame[column].astype("string").fillna("")
            mask = texts.str.strip().eq("") & candidate.str.strip().ne("")
            texts.loc[mask] = candidate.loc[mask]
    missing = texts.str.strip().eq("")
    if missing.any():
        raw = pd.Series("", index=frame.index, dtype="string")
        for column in ("comment_text_raw", "comment_text", "text", "comment_text_clean"):
            if column in frame:
                candidate = frame[column].astype("string").fillna("")
                raw = raw.where(raw.str.strip().ne(""), candidate)
        from src.preprocessing.pipeline import PreprocessingPipeline
        pipeline = PreprocessingPipeline()
        for text in raw.loc[missing & raw.str.strip().ne("")].unique():
            prepared = pipeline.process_single_text(str(text))
            texts.loc[missing & raw.eq(text)] = prepared.get("comment_text_segmented") or prepared.get("comment_text_clean") or ""
    texts.index = original_index
    return texts


@lru_cache(maxsize=8)
def _predict(model_path, metadata_path, approval_path, signatures, texts):
    model, digest = _load_model(model_path, metadata_path, approval_path, signatures)
    features = model.named_steps["features"].transform(list(texts))
    covered = np.asarray(features.getnnz(axis=1)) > 0
    predictions = np.full(len(texts), "", dtype=object)
    if covered.any():
        predictions[covered] = model.predict(np.asarray(texts, dtype=object)[covered])
    if not set(predictions).issubset({"", *LABELS}):
        raise ValueError("Mô hình trả về nhãn không hợp lệ.")
    return tuple(predictions), digest


def apply_sentiment_model(frame: pd.DataFrame, paths: dict):
    original_index = frame.index
    result = frame.copy(deep=True).reset_index(drop=True)
    result["sentiment_predicted"] = ""
    result["sentiment_source"] = "unavailable"
    result["sentiment_status"] = "not_eligible"
    result["sentiment_model_sha256"] = ""
    if result.empty:
        result["sentiment_display"] = pd.Series(dtype=str)
        result.index = original_index
        return result
    eligible = pd.Series(True, index=result.index)
    for col in ("is_valid_for_text_analysis", "is_valid_for_analysis"):
        if col in result:
            eligible &= _truth(result[col])
            break
    if "is_spam" in result:
        eligible &= ~_truth(result["is_spam"])
    if "platform" in result:
        eligible &= ~result["platform"].astype("string").fillna("").str.strip().str.casefold().str.startswith("mock_")
    # Original text is required even if stale segmented fields are nonempty.
    if any(c in result for c in ("comment_text_raw", "comment_text", "text")):
        raw = pd.Series("", index=result.index, dtype="string")
        for col in ("comment_text_raw", "comment_text", "text"):
            if col in result:
                raw = raw.where(raw.str.strip().ne(""), result[col].astype("string").fillna(""))
        eligible &= raw.str.strip().ne("")
    selected = result.loc[eligible]
    texts = model_inputs(selected)
    texts = texts.loc[texts.str.strip().ne("")]
    if not texts.empty:
        files = [Path(paths[key]) for key in ("model", "metadata", "approval")]
        signatures = tuple((f.stat().st_mtime_ns, f.stat().st_size) for f in files)
        predictions, digest = _predict(*(str(f) for f in files), signatures, tuple(texts))
        result.loc[texts.index, "sentiment_predicted"] = predictions
        result.loc[texts.index, "sentiment_model_sha256"] = digest
        result.loc[texts.index, "sentiment_source"] = "trained_model"
        result.loc[texts.index, "sentiment_status"] = ["predicted" if p else "no_vocabulary" for p in predictions]
    result["sentiment_display"] = result["sentiment_predicted"].map(LABEL_NAMES).fillna("Chưa có dự đoán")
    result.index = original_index
    return result
