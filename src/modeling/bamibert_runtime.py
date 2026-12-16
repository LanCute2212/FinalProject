"""Production adapter for the reviewed BamiBERT P3 checkpoint.

The deployment is deliberately separate from the SQL baseline bundle.  The
manifest is the local approval record, while the environment variable gives
operators an immediate rollback switch without changing data or labels.
"""
from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from threading import RLock

import pandas as pd

from src.modeling.absa_data import ASPECTS
from src.sentiment_schema import LABELS


ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = ROOT / "models" / "bamibert"
RUN_DIR = ROOT / "checkpoints" / "priority3" / "bami_v1"
MANIFEST = MODEL_DIR / "deployment_manifest.json"
ENVIRONMENT_FLAG = "BAMIBERT_ENABLED"
MODEL_SOURCE = "trained_bamibert"
RUN_ID = "bami_v1"
_CACHE_LIMIT = 2048
_LOCK = RLock()
_MODEL = None
_TEXT_CACHE: OrderedDict[str, tuple[str, dict[str, str], bool]] = OrderedDict()
_VALIDATED_SIGNATURE = None
_VALIDATED_MANIFEST = None


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_manifest() -> dict | None:
    if not MANIFEST.is_file():
        return None
    try:
        value = json.loads(MANIFEST.read_text(encoding="utf8"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"Không đọc được manifest BamiBERT: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("Manifest BamiBERT phải là object JSON.")
    return value


def _validate_manifest(value: dict) -> dict:
    if value.get("schema_version") != 1 or value.get("model_type") != "bamibert_review_network":
        raise ValueError("Manifest BamiBERT không đúng schema.")
    if value.get("run") != RUN_ID or value.get("runtime_scope") != "project_dashboard":
        raise ValueError("Manifest BamiBERT không đúng run hoặc phạm vi runtime.")
    if value.get("deployment_ready") is not True:
        raise ValueError("BamiBERT chưa được phê duyệt triển khai.")
    if value.get("labels") != list(LABELS) or value.get("aspects") != list(ASPECTS):
        raise ValueError("Manifest BamiBERT không khớp schema nhãn hiện tại.")
    files = value.get("base_files")
    if not isinstance(files, dict):
        raise ValueError("Manifest BamiBERT thiếu hash encoder nền.")
    for name, digest in files.items():
        path = MODEL_DIR / name
        if not path.is_file() or _sha256(path) != digest:
            raise ValueError(f"Tệp encoder BamiBERT không khớp: {name}")
    checkpoint = RUN_DIR / "best.pt"
    if not checkpoint.is_file() or _sha256(checkpoint) != value.get("checkpoint_sha256"):
        raise ValueError("Checkpoint BamiBERT không khớp manifest.")
    return value


def _manifest_signature(value: dict) -> tuple:
    names = tuple(sorted(value.get("base_files", {})))
    paths = [MANIFEST, *(MODEL_DIR / name for name in names), RUN_DIR / "best.pt"]
    return tuple((str(path), path.stat().st_mtime_ns, path.stat().st_size) for path in paths if path.exists())


def _validated_manifest() -> dict:
    """Validate large model hashes once per unchanged artifact set."""
    global _VALIDATED_SIGNATURE, _VALIDATED_MANIFEST
    value = load_manifest()
    if value is None:
        raise ValueError("Chưa có manifest BamiBERT.")
    signature = _manifest_signature(value)
    with _LOCK:
        if _VALIDATED_SIGNATURE != signature or _VALIDATED_MANIFEST is None:
            _VALIDATED_MANIFEST = _validate_manifest(value)
            _VALIDATED_SIGNATURE = signature
        return _VALIDATED_MANIFEST


def enabled() -> bool:
    """Return the approved runtime state, with an explicit environment rollback."""
    value = load_manifest()
    if value is None or value.get("runtime_enabled") is not True:
        return False
    flag = os.getenv(ENVIRONMENT_FLAG, "").strip().casefold()
    if flag not in {"1", "true", "on", "yes"}:
        return False
    _validated_manifest()
    return True


def status() -> dict[str, object]:
    """Return a safe status object for the dashboard's model indicator."""
    value = load_manifest()
    if value is None:
        return {"available": False, "enabled": False, "run": "", "reason": "Thiếu manifest BamiBERT."}
    flag = os.getenv(ENVIRONMENT_FLAG, "").strip().casefold()
    if flag not in {"1", "true", "on", "yes"}:
        return {
            "available": bool(value.get("deployment_ready") is True),
            "enabled": False,
            "run": value.get("run", RUN_ID),
            "reason": "Chưa bật trong tiến trình hiện tại",
        }
    try:
        _validated_manifest()
    except (OSError, ValueError) as exc:
        return {"available": False, "enabled": False, "run": value.get("run", ""), "reason": str(exc)}
    active = flag in {"1", "true", "on", "yes"} and value.get("runtime_enabled") is True
    return {
        "available": True,
        "enabled": active,
        "run": value.get("run", RUN_ID),
        "reason": "Đang sử dụng" if active else "Chưa bật trong tiến trình hiện tại",
    }


def _raw_texts(frame: pd.DataFrame) -> pd.Series:
    raw = pd.Series("", index=frame.index, dtype="string")
    for name in ("comment_text_raw", "comment_text", "text"):
        if name in frame:
            candidate = frame[name].astype("string").fillna("")
            raw = raw.where(raw.str.strip().ne(""), candidate)
    return raw


def _load_model():
    global _MODEL
    with _LOCK:
        manifest = _validated_manifest()
        if _MODEL is not None:
            return _MODEL, manifest
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TOKENIZERS_PARALLELISM"] = "false"
        import torch
        import transformers

        from src.modeling.bamibert_experiment import ReviewNetwork, split_encoder

        settings = manifest["settings"]
        torch.set_num_threads(int(settings["threads"]))
        transformers.logging.set_verbosity_error()
        tokenizer, prefix, blocks = split_encoder(MODEL_DIR, int(settings["layers"]))
        network = ReviewNetwork(blocks)
        network.load_state_dict(torch.load(RUN_DIR / "best.pt", map_location="cpu", weights_only=True))
        network.eval()
        _MODEL = (tokenizer, prefix, network)
        return _MODEL, manifest


def _predict_missing(texts: list[str], manifest: dict) -> dict[str, tuple[str, dict[str, str], bool]]:
    if not texts:
        return {}
    import torch
    from src.modeling.bamibert_experiment import encode, predict_logits, decode

    tokenizer, prefix, network = _load_model()[0]
    settings, best = manifest["settings"], manifest["best"]
    produced = {}
    with torch.inference_mode():
        for start in range(0, len(texts), 96):
            chunk = texts[start:start + 96]
            cache = encode(tokenizer, prefix, chunk, int(settings["tokens"]), int(settings["batch"]))
            overall, aspects = decode(predict_logits(network, cache), best["threshold"], best["bias"])
            for text, label, signs, item in zip(chunk, overall, aspects, cache, strict=True):
                value = (
                    LABELS[int(label)],
                    {a: LABELS[int(sign) - 1] for a, sign in zip(ASPECTS, signs, strict=True) if sign},
                    bool(item.truncated),
                )
                produced[text] = value
                _TEXT_CACHE[text] = value
                _TEXT_CACHE.move_to_end(text)
            del cache
            while len(_TEXT_CACHE) > _CACHE_LIMIT:
                _TEXT_CACHE.popitem(last=False)
    return produced


def predict_texts(texts: list[str] | tuple[str, ...]) -> list[tuple[str, dict[str, str], bool]]:
    if not enabled():
        raise RuntimeError("BamiBERT chưa được bật trong runtime.")
    values = [str(text) for text in texts]
    with _LOCK:
        manifest = _validated_manifest()
        missing = list(dict.fromkeys(text for text in values if text not in _TEXT_CACHE))
        existing = {text: _TEXT_CACHE[text] for text in values if text in _TEXT_CACHE}
        produced = _predict_missing(missing, manifest)
        result = []
        for text in values:
            value = existing.get(text, produced.get(text))
            if value is None:
                raise RuntimeError("BamiBERT không giữ được kết quả trong batch hiện tại.")
            if text in _TEXT_CACHE:
                _TEXT_CACHE.move_to_end(text)
            result.append(value)
        return result


def _predicted_positions(frame: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    eligible = pd.Series(True, index=frame.index)
    if "sentiment_status" in frame:
        eligible &= frame["sentiment_status"].astype("string").eq("predicted")
    raw = _raw_texts(frame)
    eligible &= raw.str.strip().ne("")
    return eligible, raw


def _positions(eligible: pd.Series, *, max_rows: int | None = None) -> list[int]:
    """Use positional offsets so duplicate source indexes stay aligned."""
    positions = [position for position, flag in enumerate(eligible.tolist()) if flag]
    if max_rows is None:
        return positions
    if isinstance(max_rows, bool) or not isinstance(max_rows, int) or max_rows < 0:
        raise ValueError("max_rows phải là số nguyên không âm hoặc None.")
    # A broad dashboard scope must stay responsive. Product scopes below the
    # configured threshold are still processed in full. The caller can retry
    # with a narrower scope instead of receiving a partial model view.
    return positions if len(positions) <= max_rows else []


def apply_overall(frame: pd.DataFrame, *, max_rows: int | None = None) -> pd.DataFrame:
    result = frame.copy(deep=True)
    for name, default in (
        ("bamibert_model_run_id", ""),
        ("bamibert_truncated", False),
        ("bamibert_changed_from_baseline", False),
    ):
        if name not in result:
            result[name] = default
    eligible, raw = _predicted_positions(result)
    positions = _positions(eligible, max_rows=max_rows)
    if not positions:
        return result
    manifest = _validated_manifest()
    predictions = predict_texts(raw.iloc[positions].tolist())
    digest = manifest["checkpoint_sha256"]
    for position, (overall, _, truncated) in zip(positions, predictions, strict=True):
        previous = result.iloc[position]["sentiment_predicted"]
        result.iloc[position, result.columns.get_loc("sentiment_predicted")] = overall
        result.iloc[position, result.columns.get_loc("sentiment_source")] = MODEL_SOURCE
        result.iloc[position, result.columns.get_loc("sentiment_model_sha256")] = digest
        result.iloc[position, result.columns.get_loc("bamibert_model_run_id")] = RUN_ID
        result.iloc[position, result.columns.get_loc("bamibert_truncated")] = truncated
        result.iloc[position, result.columns.get_loc("bamibert_changed_from_baseline")] = previous != overall
    result["sentiment_display"] = result["sentiment_predicted"].map({
        "negative": "Tiêu cực", "mixed": "Hỗn hợp", "positive": "Tích cực",
    }).fillna(result.get("sentiment_display", "Chưa có dự đoán"))
    return result


def apply_aspects(frame: pd.DataFrame, *, max_rows: int | None = None) -> pd.DataFrame:
    result = frame.copy(deep=True)
    for name, default in (
        ("bamibert_model_run_id", ""),
        ("bamibert_truncated", False),
        ("bamibert_aspects_changed_from_baseline", False),
    ):
        if name not in result:
            result[name] = default
    eligible, raw = _predicted_positions(result)
    positions = _positions(eligible, max_rows=max_rows)
    if not positions:
        return result
    manifest = _validated_manifest()
    predictions = predict_texts(raw.iloc[positions].tolist())
    digest = manifest["checkpoint_sha256"]
    # Historical CSVs may materialize empty aspect columns as float64 because
    # they contain only blanks. Cast writable prediction fields before adding
    # string labels so old data remains supported.
    writable = [
        "aspect_sentiment_predicted", "absa_prediction_status", "absa_prediction_source",
        "absa_model_sha256", "absa_model_run_id",
        *(f"pred_{aspect}_sentiment" for aspect in ASPECTS),
    ]
    for name in writable:
        if name in result:
            result[name] = result[name].astype(object)
    for position, (_, signs, truncated) in zip(positions, predictions, strict=True):
        previous = tuple(result.iloc[position].get(f"pred_{aspect}_sentiment", "") for aspect in ASPECTS)
        for aspect in ASPECTS:
            result.iloc[position, result.columns.get_loc(f"pred_{aspect}_sentiment")] = signs.get(aspect, "")
        result.iloc[position, result.columns.get_loc("aspect_sentiment_predicted")] = "; ".join(
            f"{aspect}={signs[aspect]}" for aspect in ASPECTS if aspect in signs
        )
        result.iloc[position, result.columns.get_loc("absa_prediction_status")] = "predicted"
        result.iloc[position, result.columns.get_loc("absa_prediction_source")] = MODEL_SOURCE
        result.iloc[position, result.columns.get_loc("absa_model_sha256")] = digest
        result.iloc[position, result.columns.get_loc("absa_model_run_id")] = RUN_ID
        result.iloc[position, result.columns.get_loc("bamibert_truncated")] = truncated
        current = tuple(signs.get(aspect, "") for aspect in ASPECTS)
        result.iloc[position, result.columns.get_loc("bamibert_aspects_changed_from_baseline")] = previous != current
    return result


def clear_cache() -> None:
    global _MODEL, _VALIDATED_SIGNATURE, _VALIDATED_MANIFEST
    with _LOCK:
        _MODEL = None
        _TEXT_CACHE.clear()
        _VALIDATED_SIGNATURE = None
        _VALIDATED_MANIFEST = None

