"""Eligibility and rating rules shared by Streamlit and offline review reports."""
from __future__ import annotations

import pandas as pd


CONTRADICTION_CODES = frozenset({
    "HIGH_RATING_WITH_NEGATIVE_SIGNAL",
    "LOW_RATING_WITH_POSITIVE_SIGNAL",
})


def valid_review_mask(frame: pd.DataFrame) -> pd.Series:
    """Share the same eligibility rule across filters, attention and reporting."""
    valid = pd.Series(True, index=frame.index)
    if "is_valid_for_analysis" in frame:
        # SQL BIT and CSV boolean columns both occur in this project. In
        # particular, the text "False" must not become truthy via astype(bool).
        valid = (
            frame["is_valid_for_analysis"].astype("string").fillna("")
            .str.strip().str.casefold().isin({"true", "1", "1.0"})
        )
    if "sentiment_status" in frame:
        status = frame["sentiment_status"]
        if "review_restored" in frame and "rating" in frame:
            rating = pd.to_numeric(frame["rating"], errors="coerce")
            restored = frame["review_restored"].astype("string").str.strip().str.lower().isin(("true", "1", "1.0"))
            valid |= restored & rating.isin([1, 2, 3, 4, 5]) & status.eq("predicted").fillna(False)
        valid &= ~status.isin(("needs_review", "excluded"))
        # Metadata-only views have no text to score. Keep their original rating scope.
        if any(key in frame for key in ("comment_text_raw", "comment_text", "text")):
            valid &= ~status.eq("not_eligible").fillna(False)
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
