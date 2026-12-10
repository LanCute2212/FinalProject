"""Match review evidence to the exact population used by a dashboard insight."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import json
from typing import Any

import pandas as pd

from scripts.run_eda import build_report, find_matches
from ui.filters import valid_review_mask
from ui.presentation import status_label_vn
from ui.reporting import CONTRADICTION_CODES, public_review_rows, review_attention_rows


RATING_GROUPS = {"low": "1–2 sao", "neutral": "3 sao", "high": "4–5 sao"}


def evidence_rows(
    frame: pd.DataFrame,
    criterion: Mapping[str, Any] | None,
    aspects: Mapping[str, list[str]],
    *,
    aspect_matcher: Callable | None = None,
) -> pd.DataFrame:
    """Apply an insight inside the already applied product/platform/date scope.

    Overview keyword counts use the report's substring matcher. The product
    aspect baseline uses its clause/word-boundary matcher instead. Keeping that
    distinction prevents a number on a chart from opening a different sample.
    """
    view = public_review_rows(frame)
    if not criterion:
        return view
    kind = criterion.get("kind", "all")
    value = criterion.get("value", "")
    if kind == "all":
        return view
    if kind == "status":
        statuses = view.get("filter_status", pd.Series("VALID", index=view.index))
        return view.loc[statuses.map(status_label_vn).eq(value)].copy()

    valid = view.loc[valid_review_mask(view)].copy()
    if valid.empty:
        return valid
    ratings = pd.to_numeric(valid.get("rating", pd.Series(index=valid.index, dtype=float)), errors="coerce")
    if kind == "sentiment":
        predictions = valid.get("sentiment_predicted", pd.Series("", index=valid.index))
        mask = predictions.isin(("negative", "mixed")) if value == "unfavorable" else predictions.eq(value)
        return valid.loc[mask].copy()
    if kind == "rating":
        masks = {
            "low": ratings.between(1, 2),
            "neutral": ratings.eq(3),
            "high": ratings.between(4, 5),
        }
        return valid.loc[masks.get(value, pd.Series(False, index=valid.index))].copy()
    if kind in {"attention", "mismatch"}:
        details, _ = build_report(valid, dict(aspects))
        attention = review_attention_rows(details)
        if kind == "mismatch":
            return attention.loc[attention["rating_text_contradiction"].isin(CONTRADICTION_CODES)].copy()
        return attention
    if kind == "aspect":
        if value not in aspects:
            return valid.iloc[:0].copy()
        text_column = "comment_text_clean" if "comment_text_clean" in valid else "comment_text_raw"
        if text_column not in valid:
            return valid.iloc[:0].copy()
        texts = valid[text_column].fillna("").astype(str)
        if criterion.get("aspect_method") == "local":
            if aspect_matcher is None:
                raise ValueError("Cần dùng cùng phương pháp nhận diện với biểu đồ sản phẩm.")
            mask = texts.map(lambda text: bool(aspect_matcher(text, {value: aspects[value]})))
        else:
            mask = texts.map(lambda text: bool(find_matches(text, aspects[value])))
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
            mask &= valid.get("sentiment_predicted", pd.Series("", index=valid.index)).isin(("negative", "mixed"))
        return valid.loc[mask].copy()
    if kind == "liked_low":
        likes = pd.to_numeric(valid.get("like_count", pd.Series(0, index=valid.index)), errors="coerce")
        return valid.loc[ratings.between(1, 2) & likes.ge(5)].copy()
    if kind == "liked_unfavorable":
        likes = pd.to_numeric(valid.get("like_count", pd.Series(0, index=valid.index)), errors="coerce")
        unfavorable = valid.get("sentiment_predicted", pd.Series("", index=valid.index)).isin(("negative", "mixed"))
        return valid.loc[unfavorable & likes.ge(5)].copy()
    if kind == "month":
        if "created_at" not in valid:
            return valid.iloc[:0].copy()
        # The trend chart uses the same stored month, including undated exclusion.
        dates = pd.to_datetime(valid["created_at"], errors="coerce")
        mask = dates.dt.to_period("M").astype(str).eq(value)
        if "sentiment_predicted" in valid:
            mask &= valid["sentiment_predicted"].isin(("negative", "mixed", "positive"))
        return valid.loc[mask].copy()
    # Unknown/stale criteria must never broaden a supposedly specific sample.
    return valid.iloc[:0].copy()


def criterion_label(kind: str, value: str, aspects: Mapping[str, Any] | None = None) -> str:
    from ui.reporting import aspect_label_vn

    if kind == "rating":
        return f"Đánh giá {RATING_GROUPS.get(value, value)}"
    if kind == "sentiment":
        from src.sentiment_schema import LABEL_NAMES
        return "Cảm xúc: " + ("Tiêu cực hoặc Hỗn hợp" if value == "unfavorable" else LABEL_NAMES.get(value, value))
    if kind == "aspect":
        return f"Nội dung: {aspect_label_vn(value)}"
    if kind == "platform":
        return f"Sàn: {str(value).capitalize()}"
    if kind in {"category", "category_group", "category_low", "category_unfavorable"}:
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
