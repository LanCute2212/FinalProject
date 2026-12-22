"""Shared scopes and counts for public-facing review reports.

These helpers keep the cards and their review lists on the same population.
They do not change stored reviews, labels or the sentiment algorithms.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from src.review_scope import CONTRADICTION_CODES, matches, overall_labels, valid_review_mask
from src.sentiment_schema import LABELS


ASPECT_LABELS_VN = {
    "quality": "Chất lượng",
    "price": "Giá cả",
    "design": "Thiết kế",
    "durability": "Độ bền",
    "packaging": "Đóng gói",
    "delivery": "Giao hàng",
    "service": "Chăm sóc khách hàng",
}
REVIEW_IDENTITY_COLUMNS = ("platform", "product_id", "review_id")
NEGATIVE_LABELS = ("negative", "mixed")
SIGNAL_HELP = ("Một đánh giá được tính là có ý tiêu cực khi mô hình đoán khách chê, hoặc vừa khen vừa chê, "
               "ở nội dung chung hay ở ít nhất một khía cạnh. Tỷ lệ chỉ tính trên các đánh giá mô hình đọc được ý kiến. "
               "Đây là dự đoán, hãy đọc nguyên văn để xác nhận.")


def aspect_label_vn(value: Any) -> str:
    """Translate built-in keys while preserving readable custom topic names."""
    if value is None or pd.isna(value):
        return "Chưa phân loại"
    label = str(value).strip()
    return ASPECT_LABELS_VN.get(
        label.casefold(), label.replace("_", " ").capitalize() or "Chưa phân loại"
    )


def model_provenance(frame: pd.DataFrame) -> dict[str, int | str]:
    """Summarize which runtime produced the visible Overall and ABSA rows."""
    overall_source = frame.get("sentiment_source", pd.Series("", index=frame.index)).astype("string").fillna("")
    overall_predicted = frame.get("sentiment_predicted", pd.Series("", index=frame.index)).astype("string").fillna("")
    absa_source = frame.get("absa_prediction_source", pd.Series("", index=frame.index)).astype("string").fillna("")
    return {
        "overall_bamibert": int(overall_source.eq("trained_bamibert").sum()),
        "overall_baseline": int(overall_source.eq("trained_model").sum()),
        "overall_changed": int(frame.get("bamibert_changed_from_baseline", pd.Series(False, index=frame.index)).astype(bool).sum()),
        "overall_predicted": int(overall_predicted.isin(LABELS).sum()),
        "absa_bamibert": int(absa_source.eq("trained_bamibert").sum()),
        "absa_baseline": int(absa_source.eq("trained_absa_baseline").sum()),
        "absa_changed": int(frame.get("bamibert_aspects_changed_from_baseline", pd.Series(False, index=frame.index)).astype(bool).sum()),
    }


def public_review_rows(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy excluding simulated platforms, including legacy variants."""
    if "platform" not in frame:
        return frame.copy()
    platform = frame["platform"].astype("string").fillna("").str.strip().str.casefold()
    return frame.loc[~platform.str.startswith("mock_")].copy()


def unique_review_rows(frame: pd.DataFrame) -> pd.DataFrame:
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
    frame = frame.loc[valid_review_mask(frame)].copy()
    if "rating" not in frame:
        return frame.iloc[0:0].copy()
    rating = pd.to_numeric(frame["rating"], errors="coerce")
    valid_rating = rating.between(1, 5) & rating.mod(1).eq(0)
    return unique_review_rows(frame.loc[valid_rating].copy())


def reporting_status(frame: pd.DataFrame) -> pd.Series:
    """Preserve the preparation codes on disk but show the current routing decision."""
    status = frame.get("filter_status", pd.Series("VALID", index=frame.index)).astype("string")
    if "sentiment_status" not in frame:
        return status.fillna("")
    state = frame["sentiment_status"]
    if "review_restored" in frame:
        restored = frame["review_restored"].astype("string").str.strip().str.casefold().isin(("true", "1", "1.0"))
        status = status.mask(restored & state.eq("predicted").fillna(False), "VALID")
    return status.where(~state.isin(("needs_review", "excluded")), state.str.upper()).fillna("")


def _opinion_columns(frame: pd.DataFrame):
    yield "Cảm xúc chung", overall_labels(frame)
    if "absa_prediction_status" in frame:
        ready = matches(frame["absa_prediction_status"], frozenset({"predicted"})).to_numpy()
        for aspect, label in ASPECT_LABELS_VN.items():
            key = f"pred_{aspect}_sentiment"
            if key in frame:
                yield label, pd.Series(np.where(ready, frame[key].to_numpy(dtype=object), ""),
                                       index=frame.index, dtype=object)


def review_signals(frame: pd.DataFrame) -> pd.DataFrame:
    """One row per review. Never turn an ABSA signal into an Overall label."""
    valid = valid_review_mask(frame)
    if "rating" in frame:
        valid &= pd.to_numeric(frame["rating"], errors="coerce").isin([1, 2, 3, 4, 5])
    scored = pd.Series(False, index=frame.index)
    sources = pd.Series("", index=frame.index, dtype=object)
    for label, values in _opinion_columns(frame):
        scored |= matches(values, frozenset(LABELS))
        hit = valid & matches(values, frozenset(NEGATIVE_LABELS))
        sources.loc[hit] = sources.loc[hit] + label + " · "
    return pd.DataFrame({"scored": valid & scored, "unfavorable": sources.ne(""),
                         "unfavorable_source": sources.str.rstrip(" ·")}, index=frame.index)


def unfavorable_mask(frame: pd.DataFrame) -> pd.Series:
    return review_signals(frame)["unfavorable"]


@dataclass(frozen=True)
class ScopeMetrics:
    total: int
    valid: int
    mean_rating: float | None
    low_stars: int
    overall: int
    absa: int
    with_opinions: int
    pairs: int
    scored: int
    unfavorable: int
    aspect_only: int

    @property
    def unfavorable_rate(self) -> float | None:
        return 100 * self.unfavorable / self.scored if self.scored else None


def scope_metrics(view: pd.DataFrame) -> ScopeMetrics:
    """Read the applied, deduplicated filter result, before list-only filters."""
    ratings = pd.to_numeric(view["rating"], errors="coerce")
    valid = view.loc[valid_review_mask(view)]
    signals = review_signals(valid)
    labels = overall_labels(valid)
    aspect_counts = pd.Series(0, index=valid.index, dtype=int)
    for _, values in list(_opinion_columns(valid))[1:]:
        aspect_counts += matches(values, frozenset(LABELS)).astype(int)
    absa_status = valid.get("absa_prediction_status", pd.Series("", index=valid.index))
    return ScopeMetrics(
        total=len(view), valid=len(valid), mean_rating=float(ratings.mean()) if len(view) else None,
        low_stars=int(ratings.isin([1, 2]).sum()), overall=int(labels.isin(LABELS).sum()),
        absa=int(absa_status.eq("predicted").sum()), with_opinions=int(aspect_counts.gt(0).sum()),
        pairs=int(aspect_counts.sum()), scored=int(signals["scored"].sum()),
        unfavorable=int(signals["unfavorable"].sum()),
        aspect_only=int((signals["unfavorable"] & ~labels.isin(NEGATIVE_LABELS)).sum()),
    )


def signal_summary(frame: pd.DataFrame, group: str) -> pd.DataFrame:
    """Compute rates before rounding. A group without scores has no rate."""
    signals = review_signals(frame)
    grouped = signals.groupby(frame[group], dropna=False)[["scored", "unfavorable"]].sum()
    grouped["unfavorable_rate"] = grouped["unfavorable"] * 100 / grouped["scored"].replace(0, float("nan"))
    return grouped


def product_reading_rates(frame: pd.DataFrame, group: str) -> pd.DataFrame:
    """Per product: criticism, only-praise and star mismatch, over the same scored reviews."""
    signals = review_signals(frame)
    scored = signals["scored"]
    flags = pd.DataFrame({
        "scored": scored,
        "unfavorable": signals["unfavorable"],
        "praised": scored & overall_labels(frame).eq("positive") & ~signals["unfavorable"],
        "mismatch": scored & _attention_flags(frame)[1],
    }, index=frame.index)
    grouped = flags.groupby(frame[group], dropna=False).sum()
    for name in ("unfavorable", "praised", "mismatch"):
        grouped[f"{name}_rate"] = grouped[name] * 100 / grouped["scored"].replace(0, float("nan"))
    return grouped


def category_summary(valid: pd.DataFrame) -> pd.DataFrame:
    """Use the exact same category for the scatter, table, export and links."""
    counts = valid.groupby("category", dropna=False).agg(
        total_reviews=("rating", "size"), avg_rating=("rating", "mean"),
        low_rating=("rating", lambda values: int(values.between(1, 2).sum())),
        **({"total_likes": ("like_count", "sum")} if "like_count" in valid else {}),
    )
    counts["low_rating_pct"] = counts["low_rating"] * 100 / counts["total_reviews"]
    return (counts.join(signal_summary(valid, "category")).reset_index()
            .sort_values(["total_reviews", "category"], ascending=[False, True]).reset_index(drop=True))


def _attention_flags(frame: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    # Legacy offline rating reports have neither model. Keep the historical
    # low_rating_count key for their callers and use text signals on the website.
    low_rating = (unfavorable_mask(frame) if "sentiment_predicted" in frame or "absa_prediction_status" in frame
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
    """Return the union of unfavorable reviews and star/Overall mismatches."""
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
    frame = _eligible_review_rows(details)
    if frame.empty:
        return {
            "count": 0,
            "low_rating_count": 0,
            "mismatch_count": 0,
            "overlap_count": 0,
        }
    low_rating, mismatch = _attention_flags(frame)
    return {
        "count": int((low_rating | mismatch).sum()),
        "low_rating_count": int(low_rating.sum()),
        "mismatch_count": int(mismatch.sum()),
        "overlap_count": int((low_rating & mismatch).sum()),
    }
