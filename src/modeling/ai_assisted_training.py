"""Explicit experimental training from AI-assisted labels.

This loader is separate from the manual-label/SQL workflow. It preserves the
reported annotation provenance and never promotes an AI label to a gold label.
The reserved test contributes identities and text only to separation checks.
"""

from __future__ import annotations

import hashlib
from io import BytesIO
from pathlib import Path

import pandas as pd

from src.data_quality import dataset_fingerprint, normalize_text
from src.modeling.sentiment_holdout import blocked_holdout_rows
from src.sentiment_schema import LABELS, SCHEMA_ID


AI_ASSISTED_SOURCES = frozenset({"ai", "ai_assisted", "manual_spot_checked"})
ACCEPTED_CANDIDATE_STATUSES = frozenset({"ai_provisional", "approved_gold_candidate"})
ACCEPTED_ANNOTATION_STATUSES = frozenset({"draft_labeled", "labelled"})
REQUIRED_TRAIN_COLUMNS = frozenset({
    "platform", "product_id", "review_id", "comment_text_raw", "text_model",
    "sentiment", "sentiment_source", "label_schema", "annotation_status",
    "candidate_status",
})
# Intentionally omit all targets, draft labels, evidence and reviewer decisions.
HOLDOUT_IDENTITY_COLUMNS = (
    "platform", "product_id", "product_name", "review_id", "text",
    "comment_text_raw", "comment_text", "text_model", "comment_text_clean",
    "comment_text_segmented", "canonical_text",
)


def _read_csv(path: Path, *, identity_only: bool = False) -> tuple[pd.DataFrame, str]:
    payload = path.read_bytes()
    frame = pd.read_csv(
        BytesIO(payload), encoding="utf-8-sig", dtype=str, keep_default_na=False,
        **({"usecols": lambda name: name in HOLDOUT_IDENTITY_COLUMNS} if identity_only else {}),
    )
    return frame, hashlib.sha256(payload).hexdigest()


def _require_columns(frame: pd.DataFrame, columns: set | frozenset, name: str) -> None:
    missing = columns.difference(frame.columns)
    if missing:
        raise ValueError(f"{name} missing required columns: {', '.join(sorted(missing))}")
    if frame.empty:
        raise ValueError(f"{name} is empty.")


def _require_rows(valid: pd.Series, frame: pd.DataFrame, message: str) -> None:
    invalid = ~valid
    if invalid.any():
        ids = ", ".join(frame.loc[invalid, "review_id"].astype(str).head(5))
        raise ValueError(f"{message} ({int(invalid.sum())} rows; review_id: {ids}).")


def _identity_text(value: str) -> str:
    # Match the existing holdout guard's treatment of token boundaries.
    return normalize_text(value.replace("_", " "))


def _require_distinct_rows(frame: pd.DataFrame, name: str) -> None:
    keys = pd.DataFrame({
        "platform": frame["platform"].map(_identity_text),
        "review_id": frame["review_id"].str.strip(),
    })
    if keys.duplicated(keep=False).any():
        raise ValueError(f"{name} contains duplicate/conflicting platform + review_id identities.")
    seen: dict[str, int] = {}
    text_columns = [column for column in HOLDOUT_IDENTITY_COLUMNS[4:] if column in frame]
    for position, (_, row) in enumerate(frame.iterrows()):
        values = {_identity_text(row[column]) for column in text_columns} - {""}
        for value in values:
            if value in seen:
                raise ValueError(f"{name} contains duplicate/conflicting normalized review text.")
            seen[value] = position


def _distribution(frame: pd.DataFrame, column: str) -> dict[str, int]:
    if column not in frame:
        return {}
    return {str(key): int(count) for key, count in frame[column].value_counts().items()}


def load_ai_assisted_training_data(
    labels_path: str | Path, *, holdout_path: str | Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Load an explicitly selected AI-assisted experiment without changing files.

    Every supplied row must be a usable, unambiguous candidate. Invalid inputs
    fail rather than silently becoming manual labels or entering another split.
    Original split values remain provenance: all supplied rows are training data
    for this experiment, including any former ``validation_pool`` rows.
    """
    labels_path = Path(labels_path)
    holdout_path = Path(holdout_path)
    source, source_sha256 = _read_csv(labels_path)
    _require_columns(source, REQUIRED_TRAIN_COLUMNS, "AI-assisted training CSV")

    for column in ("platform", "product_id", "review_id", "comment_text_raw", "text_model"):
        _require_rows(source[column].str.strip().ne(""), source, f"Training {column} must not be empty")
    _require_rows(
        ~source["platform"].map(normalize_text).str.startswith("mock_"),
        source, "Synthetic reviews are not accepted in this experiment",
    )
    _require_rows(source["label_schema"].eq(SCHEMA_ID), source, "Training label_schema is incompatible")
    labels = source["sentiment"].map(normalize_text)
    _require_rows(labels.isin(LABELS), source, "Training sentiment must be positive, negative or mixed")
    _require_rows(
        source["sentiment_source"].map(normalize_text).isin(AI_ASSISTED_SOURCES),
        source, "Training source is outside the explicit AI-assisted workflow",
    )
    _require_rows(
        source["annotation_status"].isin(ACCEPTED_ANNOTATION_STATUSES),
        source, "Training contains pending, excluded or unresolved annotations",
    )
    _require_rows(
        source["candidate_status"].isin(ACCEPTED_CANDIDATE_STATUSES),
        source, "Training contains blocked or unrecognized candidates",
    )
    # Even an accidentally changed candidate_status must not admit a quarantine.
    if "split" in source:
        _require_rows(
            source["split"].isin({"train_pool", "validation_pool", "train"}),
            source, "Only train/validation pools may be used for AI-assisted training",
        )
    _require_distinct_rows(source, "AI-assisted training CSV")

    reserved, reserved_file_sha256 = _read_csv(holdout_path, identity_only=True)
    _require_columns(reserved, {"platform", "product_id", "review_id"}, "Reserved test CSV")
    for column in ("platform", "product_id", "review_id"):
        _require_rows(reserved[column].str.strip().ne(""), reserved, f"Reserved test {column} must not be empty")
    raw_columns = [column for column in ("text", "comment_text_raw", "comment_text") if column in reserved]
    if not raw_columns:
        raise ValueError("Reserved test CSV needs original review text for separation checks.")
    has_raw = reserved[raw_columns].apply(lambda column: column.str.strip().ne("")).any(axis=1)
    _require_rows(has_raw, reserved, "Reserved test original review text must not be empty")
    _require_rows(
        ~reserved["platform"].map(normalize_text).str.startswith("mock_"),
        reserved, "Reserved test contains synthetic reviews",
    )
    _require_distinct_rows(reserved, "Reserved test CSV")
    overlap = blocked_holdout_rows(source, reserved)
    _require_rows(~overlap, source, "Training overlaps reserved test products, review IDs or text")

    # Add model inputs without modifying sentiment_source, sentiment_manual,
    # human_review_status or any of the supplied provenance/status columns.
    data = source.copy()
    data["text"] = source["text_model"]
    data["label"] = labels
    issues = pd.DataFrame(columns=["review_id", "issue_code", "details"])
    summary = {
        "source_labels": str(labels_path.resolve()),
        "source_labels_sha256": source_sha256,
        "training_samples": int(len(data)),
        "class_distribution": {label: int(data["label"].eq(label).sum()) for label in LABELS},
        "label_schema": SCHEMA_ID,
        "label_source": "ai_assisted",
        "manual_review_scope": "not_independently_verified",
        "original_source_distribution": _distribution(source, "sentiment_source"),
        "original_split_distribution": _distribution(source, "split"),
        "original_human_review_status_distribution": _distribution(source, "human_review_status"),
        "platform_distribution": _distribution(source, "platform"),
        "validation_pool_used_for_training": int(source.get("split", pd.Series(dtype=str)).eq("validation_pool").sum()),
        "training_dataset_fingerprint": dataset_fingerprint(data[["review_id", "text", "label"]]),
        "audit_issue_rows": 0,
        "reserved_test_path": str(holdout_path.resolve()),
        "reserved_test_samples": int(len(reserved)),
        "reserved_test_file_sha256": reserved_file_sha256,
        "reserved_test_identity_fingerprint": dataset_fingerprint(reserved),
        "train_test_separation_checked": True,
        "reserved_test_labels_used": False,
        "independent_test_available": False,
        "deployment_ready": False,
    }
    return data, issues, summary
