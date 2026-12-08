"""Shared manual annotations and conservative CSV exchange between workstations.

SQL Server is authoritative. CSV imports only insert missing identities; conflicting
annotations are reported for a human to resolve, never chosen by file order or
timestamp. No function silently falls back to a stale local file on a SQL error.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

import pandas as pd

from src.storage.sql_server_store import (
    MANUAL_LABEL_COLUMNS,
    ManualLabelConflictError,
    SQLServerStore,
)


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_LABELS_PATH = ROOT / "data" / "processed" / "manual_labels.csv"
DEFAULT_PROCESSED_PATH = ROOT / "data" / "processed" / "reviews_processed.csv"
StoreFactory = Callable[[], Any]
SENTIMENT_ALIASES = {
    "negative": "Tiêu cực", "tiêu cực": "Tiêu cực",
    "neutral": "Trung tính", "trung tính": "Trung tính",
    "positive": "Tích cực", "tích cực": "Tích cực",
}


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(item).strip() for item in value if str(item).strip())
    try:
        if bool(pd.isna(value)):
            return ""
    except (ValueError, TypeError):
        pass
    return str(value)


def _key(record: Mapping[str, Any]) -> tuple[str, str]:
    return (_text(record.get("platform")).strip().lower(), _text(record.get("review_id")).strip())


def _normalize_one(
    record: Mapping[str, Any],
    platform_lookup: Mapping[str, set[str]] | None = None,
) -> dict[str, Any]:
    row = dict(record)
    platform, review_id = _key(row)
    if not platform and review_id and platform_lookup is not None:
        candidates = platform_lookup.get(review_id, set())
        if len(candidates) == 1:
            platform = next(iter(candidates))
        elif len(candidates) > 1:
            raise ValueError(
                f"Review {review_id} tồn tại trên nhiều nền tảng; cần bổ sung platform trong CSV."
            )
    row["platform"], row["review_id"] = platform, review_id
    sentiment = _text(row.get("sentiment_manual")).strip()
    row["sentiment_manual"] = SENTIMENT_ALIASES.get(sentiment.casefold(), sentiment)
    source = _text(row.get("sentiment_source")).strip().lower()
    if source != "manual":
        raise ValueError("CSV phải ghi rõ sentiment_source=manual; không suy ra nhãn do người gán từ số sao hoặc từ cột bị thiếu.")
    row["sentiment_source"] = source
    row["aspects_manual"] = _text(row.get("aspects_manual"))
    # Reuse the SQL adapter's validation without opening a database connection.
    normalized = SQLServerStore._manual_label_values(row)
    result = {column: normalized.get(column) for column in MANUAL_LABEL_COLUMNS}
    for column in ("revision", "updated_at", "annotator"):
        if column in record:
            result[column] = record[column]
    if "revision" in result:
        revision = pd.to_numeric(result["revision"], errors="coerce")
        if pd.isna(revision) or float(revision) < 1 or not float(revision).is_integer():
            raise ValueError("Phiên bản nhãn trong cơ sở dữ liệu không hợp lệ.")
        result["revision"] = int(revision)
    return result


def normalize_labels(
    labels: pd.DataFrame | list[dict[str, Any]],
    *,
    platform_lookup: Mapping[str, set[str]] | None = None,
) -> pd.DataFrame:
    """Normalize and validate a snapshot while preserving revision tokens.

    Imported files should use ``sync_labels_from_frame`` instead: that function
    collects row-level validation errors rather than failing an entire import.
    """
    records = labels.to_dict(orient="records") if isinstance(labels, pd.DataFrame) else labels
    rows = [_normalize_one(record, platform_lookup) for record in records]
    extras = [column for column in ("revision", "updated_at", "annotator")
              if any(column in row for row in rows) or (isinstance(labels, pd.DataFrame) and column in labels.columns)]
    frame = pd.DataFrame(rows, columns=MANUAL_LABEL_COLUMNS + extras)
    for column in ("review_id", "platform", "product_name", "category", "text", "text_model",
                   "sentiment_manual", "aspects_manual", "sentiment_source"):
        frame[column] = frame[column].fillna("").astype(str)
    return frame


def _platform_lookup(store: Any, processed_path: str | Path | None) -> dict[str, set[str]]:
    lookup: dict[str, set[str]] = {}
    sources = [store.load_reviews_dataframe()]
    if processed_path is not None and Path(processed_path).exists():
        sources.append(pd.read_csv(processed_path, encoding="utf-8-sig", dtype={"review_id": str, "platform": str}))
    for frame in sources:
        if not {"platform", "review_id"}.issubset(frame.columns):
            continue
        for platform, review_id in zip(frame["platform"], frame["review_id"]):
            platform, review_id = _text(platform).strip().lower(), _text(review_id).strip()
            if platform and review_id:
                lookup.setdefault(review_id, set()).add(platform)
    return lookup


def _annotation_signature(record: Mapping[str, Any]) -> tuple[Any, ...]:
    """Dates, revision and product metadata do not decide annotation conflicts."""
    aspects = frozenset(
        aspect.strip().casefold()
        for aspect in _text(record.get("aspects_manual")).split(",")
        if aspect.strip()
    )
    return (
        _text(record.get("sentiment_manual")),
        aspects,
        _text(record.get("text")),
        _text(record.get("text_model")),
        _text(record.get("sentiment_source")),
    )


def _conflict(incoming: Mapping[str, Any], existing: Mapping[str, Any] | None,
              reason: str, rows: list[int]) -> dict[str, Any]:
    platform, review_id = _key(incoming)
    return {
        "platform": platform, "review_id": review_id, "rows": rows,
        "reason": reason,
        "incoming_sentiment": _text(incoming.get("sentiment_manual")),
        "shared_sentiment": _text((existing or {}).get("sentiment_manual")),
    }


def sync_labels_from_frame(
    frame: pd.DataFrame,
    *,
    store_factory: StoreFactory | None = None,
    processed_path: str | Path | None = DEFAULT_PROCESSED_PATH,
    dry_run: bool = False,
    source: str = "uploaded CSV",
) -> dict[str, Any]:
    """Merge only new manual labels; never overwrite existing or conflicting keys.

    SQL commits each inserted row. Retrying an interrupted import is safe. A
    concurrent insert is reread and classified as unchanged or conflicting.
    ``dry_run`` reads and validates but does not save annotations.
    """
    report: dict[str, Any] = {
        "source": str(source), "total": len(frame), "inserted": 0, "unchanged": 0,
        "duplicates": 0, "would_insert": 0, "conflicts": [], "invalid": [],
        "dry_run": bool(dry_run),
    }
    if frame.empty:
        return report
    missing = {"review_id", "text", "sentiment_manual"}.difference(frame.columns)
    if missing:
        raise ValueError("CSV thiếu cột bắt buộc: " + ", ".join(sorted(missing)))
    with (store_factory or SQLServerStore)() as store:
        shared = normalize_labels(store.load_manual_labels_dataframe())
        existing = {_key(row): row for row in shared.to_dict(orient="records")}
        needs_platform = "platform" not in frame or frame["platform"].map(lambda item: not _text(item).strip()).any()
        lookup = _platform_lookup(store, processed_path) if needs_platform else None
        grouped: dict[tuple[str, str], list[tuple[int, dict[str, Any]]]] = {}
        invalid_keys: set[tuple[str, str]] = set()
        for position, record in enumerate(frame.to_dict(orient="records"), start=2):
            try:
                # CSV revisions describe another snapshot and must never grant
                # permission to update a shared row during a bulk import.
                record = {key: value for key, value in record.items()
                          if key not in {"revision", "updated_at", "annotator"}}
                normalized = _normalize_one(record, lookup)
                grouped.setdefault(_key(normalized), []).append((position, normalized))
            except (ValueError, TypeError) as exc:
                platform, review_id = _key(record)
                if not platform and lookup and len(lookup.get(review_id, set())) == 1:
                    platform = next(iter(lookup[review_id]))
                if platform and review_id:
                    invalid_keys.add((platform, review_id))
                report["invalid"].append({"row": position, "platform": platform,
                                           "review_id": review_id, "reason": str(exc)})

        for key, entries in grouped.items():
            positions = [position for position, _ in entries]
            incoming = entries[0][1]
            signatures = {_annotation_signature(row) for _, row in entries}
            if key in invalid_keys or len(signatures) != 1:
                report["conflicts"].append(_conflict(
                    incoming, None,
                    "Các dòng cùng review trong CSV không thống nhất; chưa nhập nhãn nào cho review này.",
                    positions,
                ))
                continue
            report["duplicates"] += len(entries) - 1
            current = existing.get(key)
            if current is not None:
                if _annotation_signature(current) == _annotation_signature(incoming):
                    report["unchanged"] += 1
                else:
                    report["conflicts"].append(_conflict(
                        incoming, current,
                        "Nhãn hoặc nội dung trong SQL khác CSV; giữ nguyên nhãn SQL để đối chiếu.",
                        positions,
                    ))
                continue
            if dry_run:
                report["would_insert"] += 1
                continue
            try:
                revision = store.save_manual_label(incoming, expected_revision=None)
            except ManualLabelConflictError:
                fresh = normalize_labels(store.load_manual_labels_dataframe())
                current = next((row for row in fresh.to_dict(orient="records") if _key(row) == key), None)
                if current is not None and _annotation_signature(current) == _annotation_signature(incoming):
                    report["unchanged"] += 1
                else:
                    report["conflicts"].append(_conflict(
                        incoming, current,
                        "Một người khác vừa lưu review này; tải nhãn SQL mới nhất để đối chiếu.",
                        positions,
                    ))
            else:
                report["inserted"] += 1
                existing[key] = {**incoming, "revision": revision}
    return report


def sync_labels_from_csv(
    path: str | Path,
    *,
    store_factory: StoreFactory | None = None,
    processed_path: str | Path | None = DEFAULT_PROCESSED_PATH,
    dry_run: bool = False,
) -> dict[str, Any]:
    path = Path(path)
    frame = pd.read_csv(path, encoding="utf-8-sig", dtype={"review_id": str, "platform": str})
    return sync_labels_from_frame(frame, store_factory=store_factory,
                                  processed_path=processed_path, dry_run=dry_run, source=str(path))


def load_shared_labels(
    *,
    csv_path: str | Path | None = None,
    migrate_csv: bool = False,
    store_factory: StoreFactory | None = None,
) -> pd.DataFrame:
    """Read SQL on every call; explicit migration is never a fallback to CSV."""
    if migrate_csv:
        report = sync_labels_from_csv(csv_path or DEFAULT_LABELS_PATH, store_factory=store_factory)
        if report["invalid"] or report["conflicts"]:
            raise ValueError(
                f"Đã nhập {report['inserted']} nhãn mới, còn {len(report['conflicts'])} "
                f"review xung đột và {len(report['invalid'])} dòng lỗi. "
                "Dùng công cụ nhập CSV để xem chi tiết; nhãn SQL chưa bị ghi đè."
            )
    with (store_factory or SQLServerStore)() as store:
        return normalize_labels(store.load_manual_labels_dataframe())


def _write_csv_atomic(frame: pd.DataFrame, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8-sig", newline="") as handle:
            frame[MANUAL_LABEL_COLUMNS].to_csv(handle, index=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def export_shared_labels(path: str | Path, *, store_factory: StoreFactory | None = None) -> pd.DataFrame:
    """Explicitly export the shared snapshot in the existing 12-column CSV format."""
    frame = load_shared_labels(store_factory=store_factory)
    _write_csv_atomic(frame, path)
    return frame


def save_shared_label(
    record: Mapping[str, Any],
    *,
    expected_revision: int | None = None,
    store_factory: StoreFactory | None = None,
    mirror_path: str | Path | None = None,
) -> dict[str, Any]:
    """Save just one review; stale revisions cannot erase somebody else's work.

    A requested mirror failure is returned as a warning after the SQL commit.
    The caller must not retry a successfully committed edit as a new annotation.
    """
    normalized = _normalize_one(record)
    with (store_factory or SQLServerStore)() as store:
        revision = store.save_manual_label(normalized, expected_revision=expected_revision)
        warning = None
        if mirror_path is not None:
            try:
                latest = normalize_labels(store.load_manual_labels_dataframe())
                _write_csv_atomic(latest, mirror_path)
            except Exception as exc:
                warning = f"Nhãn đã lưu vào SQL nhưng chưa xuất được bản CSV: {exc}"
    return {"revision": revision, "mirror_warning": warning}
