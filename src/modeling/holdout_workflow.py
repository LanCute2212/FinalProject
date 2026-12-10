"""Human annotation operations for the reserved independent sentiment test."""

from __future__ import annotations

import os
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
from src.sentiment_schema import SENTIMENT_CHOICES, SCHEMA_ID
def accepted_test_label_sources(frame: pd.DataFrame) -> pd.Series:
    """Recognize manual labels and explicitly authorized assistant adjudications.

    The separate source is retained for reports. This permission applies only
    to holdout decisions and does not make these rows manual training labels.
    """
    source = frame.get("sentiment_source", pd.Series("", index=frame.index))
    authorized = frame.get("adjudication_user_authorized", pd.Series(False, index=frame.index))
    authorized = authorized.astype("string").fillna("").str.strip().str.casefold().isin({"true", "1", "yes"})
    schema = frame.get("label_schema", pd.Series("", index=frame.index))
    return source.eq("manual") | (source.eq("assistant_adjudicated") & authorized & schema.eq(SCHEMA_ID))


def annotation_progress(frame: pd.DataFrame) -> dict[str, int]:
    if frame.empty:
        return {"total": 0, "labelled": 0, "excluded": 0, "pending": 0}
    excluded = frame["annotation_status"].eq("excluded")
    labelled = ~excluded & ~frame["annotation_status"].eq("needs_review") & frame["sentiment_manual"].isin(SENTIMENT_CHOICES) & accepted_test_label_sources(frame)
    return {"total": len(frame), "labelled": int(labelled.sum()), "excluded": int(excluded.sum()),
            "pending": int((~excluded & ~labelled).sum())}


def save_holdout_results(report: dict, outcomes: pd.DataFrame, output_dir: str | Path) -> None:
    """Keep machine predictions separate from both human label files."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    name = "test" if report["scored"] else "predictions"
    outcomes.to_csv(output / f"{name}.csv", encoding="utf-8-sig", index=False)
    (output / f"{name}_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8",
    )


def load_reserved_test(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        return pd.DataFrame()
    frame = pd.read_csv(
        path, encoding="utf-8-sig",
        dtype={"platform": "string", "product_id": "string", "review_id": "string"},
        keep_default_na=False,
    )
    required = {"platform", "review_id", "text", "sentiment_manual", "sentiment_source", "annotation_status"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError("Tệp kiểm thử thiếu cột: " + ", ".join(sorted(missing)))
    keys = frame[["platform", "review_id"]].astype(str).apply(lambda col: col.str.strip())
    if keys.eq("").any().any() or keys.duplicated().any():
        raise ValueError("Tệp kiểm thử có mã đánh giá rỗng hoặc trùng lặp.")
    return frame


def update_reserved_test_label(
    path: str | Path, *, platform: str, review_id: str,
    sentiment: str | None, excluded: bool = False,
    labelled_at: str = "",
) -> pd.DataFrame:
    """Update exactly one reserved row; never append an unreserved review."""
    path = Path(path)
    frame = load_reserved_test(path)
    if frame.empty:
        raise ValueError("Tập kiểm thử độc lập chưa có mẫu được giữ riêng.")
    key = frame["platform"].astype(str).str.strip().eq(platform.strip()) & frame["review_id"].astype(str).str.strip().eq(review_id.strip())
    if int(key.sum()) != 1:
        raise ValueError("Không tìm thấy đúng một đánh giá đã giữ riêng trong tập kiểm thử.")
    if not excluded and sentiment not in SENTIMENT_CHOICES:
        raise ValueError("Hãy chọn một trong ba nhãn cảm xúc hợp lệ.")
    frame.loc[key, "sentiment_manual"] = "" if excluded else sentiment
    frame.loc[key, "sentiment_source"] = "" if excluded else "manual"
    frame.loc[key, "annotation_status"] = "excluded" if excluded else "labelled"
    frame.loc[key, "label_schema"] = SCHEMA_ID
    if "labelled_at" not in frame.columns:
        frame["labelled_at"] = ""
    frame.loc[key, "labelled_at"] = labelled_at
    with NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="", suffix=".csv", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        frame.to_csv(stream, index=False)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return frame
