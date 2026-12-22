"""Production adapter for the reviewed BamiBERT P3 checkpoint.

The deployment is deliberately separate from the SQL baseline bundle.  The
manifest is the local approval record.  The website reads answers prepared by
``bamibert_store``; scripts that set BAMIBERT_ENABLED=1 run the model directly.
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


def compute_texts(texts: list[str]) -> dict[str, tuple[str, dict[str, str], bool]]:
    """Answers for the preparing process, which runs before anyone may use the model."""
    with _LOCK:
        return _predict_missing(list(dict.fromkeys(texts)), _validated_manifest())


def text_key(text: str) -> str:
    return hashlib.sha256(str(text).encode("utf-8", "surrogatepass")).hexdigest()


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


def eligible_texts(frame: pd.DataFrame) -> list[str]:
    """The distinct original texts this model may answer in a classified frame."""
    eligible, raw = _predicted_positions(frame)
    return list(dict.fromkeys(raw[eligible.to_numpy()].tolist()))


def _answers(frame: pd.DataFrame, max_rows: int | None, prepared: dict | None):
    """Positions with an answer, and those answers. ``prepared`` never runs the model."""
    eligible, raw = _predicted_positions(frame)
    positions = _positions(eligible, max_rows=max_rows)
    texts = raw.iloc[positions].tolist()
    if prepared is None:
        return positions, predict_texts(texts) if positions else []
    found = [(position, prepared[key]) for position, key in zip(positions, map(text_key, texts), strict=True)
             if key in prepared]
    return [position for position, _ in found], [answer for _, answer in found]


def _put(frame: pd.DataFrame, positions: list[int], name: str, values) -> None:
    if not isinstance(values, list):
        values = [values] * len(positions)
    frame.iloc[positions, frame.columns.get_loc(name)] = values


def apply_overall(frame: pd.DataFrame, *, max_rows: int | None = None, prepared: dict | None = None) -> pd.DataFrame:
    result = frame.copy(deep=True)
    for name, default in (
        ("bamibert_model_run_id", ""),
        ("bamibert_truncated", False),
        ("bamibert_changed_from_baseline", False),
    ):
        if name not in result:
            result[name] = default
    positions, answers = _answers(result, max_rows, prepared)
    if not positions:
        return result
    labels = [overall for overall, _, _ in answers]
    previous = result["sentiment_predicted"].iloc[positions].tolist()
    _put(result, positions, "sentiment_predicted", labels)
    _put(result, positions, "sentiment_source", MODEL_SOURCE)
    _put(result, positions, "sentiment_model_sha256", load_manifest()["checkpoint_sha256"])
    _put(result, positions, "bamibert_model_run_id", RUN_ID)
    _put(result, positions, "bamibert_truncated", [truncated for _, _, truncated in answers])
    _put(result, positions, "bamibert_changed_from_baseline",
         [before != after for before, after in zip(previous, labels, strict=True)])
    result["sentiment_display"] = result["sentiment_predicted"].map({
        "negative": "Tiêu cực", "mixed": "Hỗn hợp", "positive": "Tích cực",
    }).fillna(result.get("sentiment_display", "Chưa có dự đoán"))
    return result


def apply_aspects(frame: pd.DataFrame, *, max_rows: int | None = None, prepared: dict | None = None) -> pd.DataFrame:
    result = frame.copy(deep=True)
    for name, default in (
        ("bamibert_model_run_id", ""),
        ("bamibert_truncated", False),
        ("bamibert_aspects_changed_from_baseline", False),
    ):
        if name not in result:
            result[name] = default
    positions, answers = _answers(result, max_rows, prepared)
    if not positions:
        return result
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
    changed = [False] * len(positions)
    for aspect in ASPECTS:
        name = f"pred_{aspect}_sentiment"
        signs = [found.get(aspect, "") for _, found, _ in answers]
        previous = result[name].iloc[positions].tolist()
        changed = [flag or before != after for flag, before, after in zip(changed, previous, signs, strict=True)]
        _put(result, positions, name, signs)
    _put(result, positions, "aspect_sentiment_predicted",
         ["; ".join(f"{aspect}={found[aspect]}" for aspect in ASPECTS if aspect in found) for _, found, _ in answers])
    _put(result, positions, "absa_prediction_status", "predicted")
    _put(result, positions, "absa_prediction_source", MODEL_SOURCE)
    _put(result, positions, "absa_model_sha256", load_manifest()["checkpoint_sha256"])
    _put(result, positions, "absa_model_run_id", RUN_ID)
    _put(result, positions, "bamibert_truncated", [truncated for _, _, truncated in answers])
    _put(result, positions, "bamibert_aspects_changed_from_baseline", changed)
    return result


def clear_cache() -> None:
    global _MODEL, _VALIDATED_SIGNATURE, _VALIDATED_MANIFEST
    with _LOCK:
        _MODEL = None
        _TEXT_CACHE.clear()
        _VALIDATED_SIGNATURE = None
        _VALIDATED_MANIFEST = None

