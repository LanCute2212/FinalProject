"""Shared scopes and counts for public-facing review reports.

These helpers keep the cards and their review lists on the same population.
They do not change stored reviews, labels or the sentiment algorithms.
"""

from __future__ import annotations

from typing import Any

import pandas as pd


ASPECT_LABELS_VN = {
    "quality": "Chất lượng",
    "price": "Giá cả",
    "design": "Thiết kế",
    "durability": "Độ bền",
    "packaging": "Đóng gói",
    "delivery": "Giao hàng",
    "service": "Chăm sóc khách hàng",
}
CONTRADICTION_CODES = frozenset({
    "HIGH_RATING_WITH_NEGATIVE_SIGNAL",
    "LOW_RATING_WITH_POSITIVE_SIGNAL",
})
REVIEW_IDENTITY_COLUMNS = ("platform", "product_id", "review_id")


def aspect_label_vn(value: Any) -> str:
    """Translate built-in keys while preserving readable custom topic names."""
    if value is None or pd.isna(value):
        return "Chưa phân loại"
    label = str(value).strip()
    return ASPECT_LABELS_VN.get(
        label.casefold(), label.replace("_", " ").capitalize() or "Chưa phân loại"
    )


def public_review_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy excluding simulated platforms, including legacy variants."""
    if "platform" not in frame:
        return frame.copy()
    platform = frame["platform"].astype("string").fillna("").str.strip().str.casefold()
    return frame.loc[~platform.str.startswith("mock_")].copy()


def _unique_review_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """Keep the first eligible row for each full review identity.

    An ID can recur on another product or platform. Rows without a full key
    remain separate because there is no reliable basis for merging them.
    Normalization is for identity comparisons only; display values stay intact.
    """
    if not all(column in frame for column in REVIEW_IDENTITY_COLUMNS):
        return frame
    keys = frame.loc[:, list(REVIEW_IDENTITY_COLUMNS)].astype("string").fillna("")
    for column in keys:
        keys[column] = keys[column].str.strip()
    keys["platform"] = keys["platform"].str.casefold()
    complete = keys.ne("").all(axis=1)
    duplicate = complete & keys.duplicated(keep="first")
    return frame.loc[~duplicate].copy()


def _eligible_review_rows(details: pd.DataFrame) -> pd.DataFrame:
    frame = public_review_rows(details)
    if "is_valid_for_analysis" in frame:
        # SQL BIT and CSV boolean columns both occur in this project. In
        # particular, the text "False" must not become truthy via astype(bool).
        valid = (
            frame["is_valid_for_analysis"].astype("string").fillna("")
            .str.strip().str.casefold().isin({"true", "1", "1.0"})
        )
        frame = frame.loc[valid].copy()
    if "rating" not in frame:
        return frame.iloc[0:0].copy()
    rating = pd.to_numeric(frame["rating"], errors="coerce")
    valid_rating = rating.between(1, 5) & rating.mod(1).eq(0)
    return _unique_review_rows(frame.loc[valid_rating].copy())


def _attention_flags(frame: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    low_rating = (frame["sentiment_predicted"].isin(("negative", "mixed")) if "sentiment_predicted" in frame
                  else pd.to_numeric(frame["rating"], errors="coerce").between(1, 2))
    if "rating_text_contradiction" in frame:
        mismatch = (
            frame["rating_text_contradiction"].astype("string").fillna("")
            .str.strip().str.upper().isin(CONTRADICTION_CODES)
        )
    else:
        mismatch = pd.Series(False, index=frame.index, dtype=bool)
    return low_rating, mismatch


def review_attention_rows(details: pd.DataFrame) -> pd.DataFrame:
    """Return each eligible review with low stars or a text/star signal once."""
    frame = _eligible_review_rows(details)
    if frame.empty:
        return frame
    low_rating, mismatch = _attention_flags(frame)
    return frame.loc[low_rating | mismatch].copy()


def attention_summary(details: pd.DataFrame) -> dict[str, int]:
    """Count the exact rows used by ``review_attention_rows`` and their reasons.

    A review with both reasons contributes one to ``count`` and one to each
    reason. ``overlap_count`` makes that relationship explicit to the reader.
    """
    frame = review_attention_rows(details)
    if frame.empty:
        return {
            "count": 0,
            "low_rating_count": 0,
            "mismatch_count": 0,
            "overlap_count": 0,
        }
    low_rating, mismatch = _attention_flags(frame)
    return {
        "count": int(len(frame)),
        "low_rating_count": int(low_rating.sum()),
        "mismatch_count": int(mismatch.sum()),
        "overlap_count": int((low_rating & mismatch).sum()),
    }
