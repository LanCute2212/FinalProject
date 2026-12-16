"""Match review evidence to the exact population used by a dashboard insight."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import json
from typing import Any

import pandas as pd

from scripts.run_eda import build_report, find_matches, report_text
from ui.analysis_cache import cached_report
from ui.filters import local_timestamps, valid_review_mask
from ui.presentation import status_label_vn
from ui.reporting import (
    CONTRADICTION_CODES, overall_labels, public_review_rows, reporting_status,
    review_attention_rows, unfavorable_mask, unique_review_rows,
)


RATING_GROUPS = {"low": "1–2 sao", "neutral": "3 sao", "high": "4–5 sao"}


def evidence_rows(
    frame: pd.DataFrame,
    criterion: Mapping[str, Any] | None,
    aspects: Mapping[str, list[str]],
    *,
    aspect_matcher: Callable | None = None,
) -> pd.DataFrame:
    """Apply an insight inside the already applied product/platform/date scope.

    Live keyword charts all use the same whole-term matcher. Explicit old
    report/local criteria can still be replayed from saved navigation state.
    """
    view = public_review_rows(frame)
    if not criterion:
        return view
    kind = criterion.get("kind", "all")
    value = criterion.get("value", "")
    if kind == "all":
        return view
    if kind == "status":
        statuses = reporting_status(view)
        return view.loc[statuses.map(status_label_vn).eq(value)].copy()

    valid = unique_review_rows(view.loc[valid_review_mask(view)].copy())
    if valid.empty:
        return valid
    ratings = pd.to_numeric(valid.get("rating", pd.Series(index=valid.index, dtype=float)), errors="coerce")
    if kind == "sentiment":
        mask = unfavorable_mask(valid) if value == "unfavorable" else overall_labels(valid).eq(value)
        return valid.loc[mask].copy()
    if kind == "rating":
        masks = {
            "low": ratings.between(1, 2),
            "neutral": ratings.eq(3),
            "high": ratings.between(4, 5),
        }
        return valid.loc[masks.get(value, pd.Series(False, index=valid.index))].copy()
    if kind in {"attention", "mismatch"}:
        details, _ = cached_report(valid, {}, build_report)
        attention = review_attention_rows(details)
        if kind == "mismatch":
            return attention.loc[attention["rating_text_contradiction"].isin(CONTRADICTION_CODES)].copy()
        return attention
    if kind == "aspect":
        if value not in aspects:
            return valid.iloc[:0].copy()
        if not any(c in valid for c in ("comment_text_clean", "comment_text_raw", "comment_text", "text")):
            return valid.iloc[:0].copy()
        texts = report_text(valid)
        if criterion.get("aspect_method") == "local":
            if aspect_matcher is None:
                raise ValueError("Cần dùng cùng phương pháp nhận diện với biểu đồ sản phẩm.")
            mask = texts.map(lambda text: bool(aspect_matcher(text, {value: aspects[value]})))
        else:
            aspect = None if criterion.get("aspect_method") == "report" else value
            mask = texts.map(lambda text: bool(find_matches(text, aspects[value], aspect=aspect)))
        return valid.loc[mask].copy()
    if kind in {"category", "category_group", "category_low", "category_unfavorable", "platform"}:
        column = "platform" if kind == "platform" else "category"
        if column not in valid:
            return valid.iloc[:0].copy()
        categories = valid[column].astype("string")
        if kind == "category_group":
            categories = categories.str.split(">").str[0].str.strip()
        mask = categories.eq(str(value)).fillna(False)
        if kind == "category_low":
            mask &= ratings.between(1, 2)
        if kind == "category_unfavorable":
            mask &= unfavorable_mask(valid)
        return valid.loc[mask].copy()
    if kind == "liked_low":
        likes = pd.to_numeric(valid.get("like_count", pd.Series(0, index=valid.index)), errors="coerce")
        return valid.loc[ratings.between(1, 2) & likes.ge(5)].copy()
    if kind == "liked_unfavorable":
        likes = pd.to_numeric(valid.get("like_count", pd.Series(0, index=valid.index)), errors="coerce")
        unfavorable = unfavorable_mask(valid)
        return valid.loc[unfavorable & likes.ge(5)].copy()
    if kind == "month":
        if "created_at" not in valid:
            return valid.iloc[:0].copy()
        dates = local_timestamps(valid["created_at"])
        mask = dates.notna() & dates.dt.to_period("M").astype(str).eq(value)
        if "sentiment_predicted" in valid:
            mask &= overall_labels(valid).isin(("negative", "mixed", "positive"))
        return valid.loc[mask].copy()
    # Unknown/stale criteria must never broaden a supposedly specific sample.
    return valid.iloc[:0].copy()


def criterion_label(kind: str, value: str, aspects: Mapping[str, Any] | None = None) -> str:
    from ui.reporting import aspect_label_vn

    if kind == "rating":
        return f"Đánh giá {RATING_GROUPS.get(value, value)}"
    if kind == "sentiment":
        from src.sentiment_schema import LABEL_NAMES
        return "Có ý tiêu cực · Cảm xúc chung hoặc khía cạnh" if value == "unfavorable" else "Cảm xúc chung · " + LABEL_NAMES.get(value, value)
    if kind == "aspect":
        return f"Nội dung: {aspect_label_vn(value)}"
    if kind == "platform":
        return f"Sàn: {str(value).capitalize()}"
    if kind in {"category", "category_group", "category_low", "category_unfavorable"}:
        if kind == "category_unfavorable":
            return "Có ý tiêu cực · " + str(value)
        prefix = "Đánh giá 1–2 sao · " if kind == "category_low" else "Ngành hàng: "
        return prefix + str(value)
    if kind == "month":
        date = pd.to_datetime(value, errors="coerce")
        return f"Tháng {date.strftime('%m/%Y')}" if pd.notna(date) else "Tháng chưa xác định"
    return {
        "all": "Toàn bộ đánh giá đang lọc", "attention": "Đánh giá nên xem trước",
        "mismatch": "Số sao có dấu hiệu khác nội dung", "liked_low": "Đánh giá 1–2 sao có từ 5 lượt thích",
        "status": str(value), "liked_unfavorable": "Có ý tiêu cực và từ 5 lượt thích",
    }.get(kind, "Nhóm đánh giá chưa xác định")


def aspect_evidence_reviews(rows: pd.DataFrame) -> pd.DataFrame:
    """Group matching aspect rows without losing the separate opinion labels."""
    if rows.empty:
        return rows.copy()
    identities = []
    for position, (_, row) in enumerate(rows.iterrows()):
        parts = []
        for column in ("platform", "product_id", "review_id"):
            value = row.get(column, "")
            parts.append("" if pd.isna(value) else str(value).strip())
        parts[0] = parts[0].casefold()
        identities.append(json.dumps(parts, ensure_ascii=False) if all(parts) else f"missing:{position}")
    grouped = rows.copy()
    grouped["_evidence_identity"] = identities
    records = []
    for _, group in grouped.groupby("_evidence_identity", sort=False):
        record = group.iloc[0].drop(labels="_evidence_identity").to_dict()
        if "Khía cạnh" in group:
            labels = list(dict.fromkeys(group["Khía cạnh"].astype(str)))
            record["Khía cạnh"] = "; ".join(labels)
            if len(labels) > 1 and "sentiment" in group:
                record["sentiment"] = "; ".join(dict.fromkeys(
                    f"{row['Khía cạnh']}: {row['sentiment']}" for _, row in group.iterrows()
                ))
        if "matched_keywords" in group:
            record["matched_keywords"] = "; ".join(dict.fromkeys(group["matched_keywords"].fillna("").astype(str)))
        records.append(record)
    return pd.DataFrame(records, columns=rows.columns)
