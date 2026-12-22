"""Eligibility and rating rules shared by Streamlit and offline review reports."""
from __future__ import annotations

import numpy as np
import pandas as pd


CONTRADICTION_CODES = frozenset({
    "HIGH_RATING_WITH_NEGATIVE_SIGNAL",
    "LOW_RATING_WITH_POSITIVE_SIGNAL",
})


def matches(series: pd.Series, values: frozenset) -> pd.Series:
    """``series.isin(values)`` for short text codes, without a slow Arrow round trip."""
    return pd.Series(
        np.fromiter((value in values for value in series.to_numpy(dtype=object)), dtype=bool, count=len(series)),
        index=series.index,
    )


def _truth(series: pd.Series) -> pd.Series:
    # SQL BIT and CSV boolean columns both occur in this project. In
    # particular, the text "False" must not become truthy via astype(bool).
    if series.dtype == bool:
        return series.copy()
    return series.astype("string").fillna("").str.strip().str.casefold().isin({"true", "1", "1.0"})


def valid_review_mask(frame: pd.DataFrame) -> pd.Series:
    """Share the same eligibility rule across filters, attention and reporting."""
    valid = pd.Series(True, index=frame.index)
    if "is_valid_for_analysis" in frame:
        valid = _truth(frame["is_valid_for_analysis"])
    if "sentiment_status" in frame:
        status = frame["sentiment_status"]
        if "review_restored" in frame and "rating" in frame:
            rating = pd.to_numeric(frame["rating"], errors="coerce")
            restored = _truth(frame["review_restored"])
            valid |= restored & rating.isin([1, 2, 3, 4, 5]) & matches(status, frozenset({"predicted"}))
        valid &= ~matches(status, frozenset({"needs_review", "excluded"}))
        # Metadata-only views have no text to score. Keep their original rating scope.
        if any(key in frame for key in ("comment_text_raw", "comment_text", "text")):
            valid &= ~matches(status, frozenset({"not_eligible"}))
    return valid


def overall_labels(frame: pd.DataFrame) -> pd.Series:
    labels = frame.get("sentiment_predicted", pd.Series("", index=frame.index))
    if "sentiment_status" in frame:
        labels = labels.where(frame["sentiment_status"].eq("predicted"), "")
    return labels


def rating_disagreement(rating: pd.Series, overall: pd.Series) -> pd.Series:
    """Compare stars with the whole review only. Aspect signals are separate."""
    codes = pd.Series("NONE", index=rating.index, dtype=object)
    codes.loc[rating.isin([4, 5]) & overall.isin(("negative", "mixed"))] = "HIGH_RATING_WITH_NEGATIVE_SIGNAL"
    codes.loc[rating.isin([1, 2]) & overall.isin(("positive", "mixed"))] = "LOW_RATING_WITH_POSITIVE_SIGNAL"
    return codes
