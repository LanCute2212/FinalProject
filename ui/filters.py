"""Shared review scope for all seller pages; filtering never changes stored data."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

import pandas as pd

from ui.reporting import public_review_rows


ALL = ""


def default_filters() -> dict[str, Any]:
    return {
        "product": ALL,
        "platform": ALL,
        "category": ALL,
        "dates": (),
        "ratings": (1, 5),
        "valid_only": True,
    }


def _text(value: Any) -> str:
    return "" if pd.isna(value) else str(value).strip()


def product_keys(frame: pd.DataFrame) -> pd.Series:
    """Names are a fallback only; product IDs are scoped to their platform."""
    platform = frame.get("platform", pd.Series("", index=frame.index))
    ids = frame.get("product_id", pd.Series("", index=frame.index))
    names = frame.get("product_name", pd.Series("", index=frame.index))
    return pd.Series(
        [json.dumps([_text(p).casefold(), "id" if _text(i) else "name", _text(i) or _text(n)], ensure_ascii=False)
         for p, i, n in zip(platform, ids, names)],
        index=frame.index,
        dtype="string",
    )


def product_catalog(frame: pd.DataFrame) -> dict[str, str]:
    if frame.empty:
        return {}
    rows = frame.copy()
    rows["_product_key"] = product_keys(rows)
    rows = rows.drop_duplicates("_product_key")
    catalog = {}
    for _, row in rows.iterrows():
        name = _text(row.get("product_name", "")) or "Sản phẩm chưa có tên"
        platform = _text(row.get("platform", ""))
        label = f"{name} · {platform.capitalize()}" if platform else name
        catalog[row["_product_key"]] = label
    duplicates = pd.Series(list(catalog.values())).duplicated(keep=False).tolist()
    for (key, label), duplicate in zip(list(catalog.items()), duplicates):
        if duplicate:
            catalog[key] = f"{label} · mã {json.loads(key)[2]}"
    return dict(sorted(catalog.items(), key=lambda item: item[1].casefold()))


def valid_review_mask(frame: pd.DataFrame) -> pd.Series:
    if "is_valid_for_analysis" not in frame:
        return pd.Series(True, index=frame.index)
    return (
        frame["is_valid_for_analysis"].astype("string").fillna("")
        .str.strip().str.casefold().isin({"true", "1", "1.0"})
    )


def review_dates(frame: pd.DataFrame) -> pd.Series:
    def local_date(value):
        timestamp = pd.to_datetime(value, errors="coerce")
        if pd.isna(timestamp):
            return None
        if timestamp.tzinfo is not None:
            timestamp = timestamp.tz_convert("Asia/Ho_Chi_Minh")
        return timestamp.date()

    if "created_at" not in frame:
        return pd.Series(None, index=frame.index, dtype="object")
    return frame["created_at"].map(local_date)


def validate_dates(dates: tuple[date, ...]) -> str | None:
    if len(dates) == 1:
        return "Hãy chọn đủ ngày bắt đầu và ngày kết thúc rồi nhấn Áp dụng."
    if len(dates) not in (0, 2):
        return "Khoảng ngày chưa hợp lệ. Hãy chọn lại hai ngày."
    if dates and dates[0] > dates[1]:
        return "Ngày bắt đầu phải trước hoặc trùng ngày kết thúc."
    return None


def filter_reviews(frame: pd.DataFrame, selection: dict[str, Any]) -> pd.DataFrame:
    """Empty options mean all; an explicit date range excludes undated reviews."""
    view = public_review_rows(frame)
    if selection.get("platform"):
        view = view[view["platform"].astype(str).eq(selection["platform"])]
    if selection.get("category") and "category" in view:
        view = view[view["category"].astype(str).eq(selection["category"])]
    if selection.get("product"):
        view = view[product_keys(view).eq(selection["product"])]
    dates = tuple(selection.get("dates", ()))
    error = validate_dates(dates)
    if error:
        raise ValueError(error)
    if dates:
        local_dates = review_dates(view)
        in_range = local_dates.map(lambda value: pd.notna(value) and dates[0] <= value <= dates[1])
        view = view[in_range.astype(bool)]
    rating = pd.to_numeric(view["rating"], errors="coerce")
    view = view[rating.between(*selection.get("ratings", (1, 5)))]
    if selection.get("valid_only", True):
        view = view[valid_review_mask(view)]
    return view.copy()
