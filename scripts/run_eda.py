import argparse
import json
import os
import re
import sys
from pathlib import Path
import unicodedata
from functools import lru_cache
from typing import Dict, Iterable, List

import pandas as pd

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.review_scope import CONTRADICTION_CODES, overall_labels, rating_disagreement, valid_review_mask


DEFAULT_ASPECTS = "data/dictionaries/aspect_keywords.json"

POSITIVE_TERMS = ("tốt", "hài lòng", "ưng ý", "tuyệt vời", "đáng tiền", "mượt", "nhanh", "đẹp", "ổn")
NEGATIVE_TERMS = ("lỗi", "hỏng", "chậm", "tệ", "thất vọng", "trầy", "móp", "không tốt", "không ổn", "không bao giờ", "chập chờn")


def load_aspects(path: str) -> Dict[str, List[str]]:
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def report_text(frame: pd.DataFrame) -> pd.Series:
    """Use the same text for coverage, the report cache and the linked list."""
    columns = [c for c in ("comment_text_clean", "comment_text_raw", "comment_text", "text") if c in frame]
    if not columns:
        raise ValueError("File đầu vào cần có cột comment_text_clean hoặc comment_text_raw.")
    text = frame[columns[0]].fillna("").astype(str)
    for column in columns[1:]:
        text = text.where(text.str.strip().ne(""), frame[column].fillna("").astype(str))
    return text


def _normalized(text: str) -> str:
    return re.sub(r"[\s_]+", " ", unicodedata.normalize("NFC", text).casefold()).strip()


@lru_cache(maxsize=512)
def _keyword_pattern(keyword: str, aspect: str):
    term = _normalized(keyword)
    prefix = r"(?<!\w)" + (r"(?<!đánh )" if aspect == "price" and term.startswith("giá") else "")
    return re.compile(prefix + re.escape(term) + r"(?!\w)") if term else None


def find_matches(text: str, keywords: Iterable[str], *, aspect: str | None = None) -> List[str]:
    """New reports use whole terms. Unscoped calls retain the legacy substring API."""
    normalized = _normalized("" if pd.isna(text) else str(text))
    if aspect is None:
        return [keyword for keyword in keywords if keyword.strip() and _normalized(keyword) in normalized]
    return [word for word in keywords if (pattern := _keyword_pattern(word, aspect)) and pattern.search(normalized)]


def classify_contradiction(rating: int, text: str) -> str:
    normalized = str(text or "").lower()
    has_positive = any(term in normalized for term in POSITIVE_TERMS)
    has_negative = any(term in normalized for term in NEGATIVE_TERMS)
    if rating >= 4 and has_negative:
        return "HIGH_RATING_WITH_NEGATIVE_SIGNAL"
    if rating <= 2 and has_positive:
        return "LOW_RATING_WITH_POSITIVE_SIGNAL"
    return "NONE"


def build_report(df: pd.DataFrame, aspects: Dict[str, List[str]]) -> tuple[pd.DataFrame, Dict]:
    texts = report_text(df)
    if "rating" not in df:
        raise ValueError("File đầu vào cần có cột rating.")

    result = df.copy()
    result["rating"] = pd.to_numeric(result["rating"], errors="coerce")
    result["text_length_words"] = texts.str.split().str.len()
    if "sentiment_predicted" in result:
        result["rating_text_contradiction"] = rating_disagreement(result["rating"], overall_labels(result))
    else:
        # Offline legacy baseline only. The dashboard always supplies predictions.
        result["rating_text_contradiction"] = [
            classify_contradiction(int(rating), text) if pd.notna(rating) else "INVALID_RATING"
            for rating, text in zip(result["rating"], texts)
        ]

    valid_mask = valid_review_mask(result)
    valid = result[valid_mask]
    aspect_counts = {}
    for aspect, keywords in aspects.items():
        match_column = f"aspect_{aspect}_matches"
        result[match_column] = texts.map(lambda text: ", ".join(find_matches(text, keywords, aspect=aspect)))
        aspect_counts[aspect] = int(result.loc[valid_mask, match_column].ne("").sum())

    contradiction_mask = valid_mask & result["rating_text_contradiction"].isin(CONTRADICTION_CODES)
    summary = {
        "total_reviews": int(len(result)),
        "valid_reviews": int(len(valid)),
        "rating_distribution": {str(int(key)): int(value) for key, value in result["rating"].value_counts().sort_index().items() if pd.notna(key)},
        "word_count": {
            "mean": round(float(valid["text_length_words"].mean()), 2) if len(valid) else 0,
            "median": round(float(valid["text_length_words"].median()), 2) if len(valid) else 0,
            "min": int(valid["text_length_words"].min()) if len(valid) else 0,
            "max": int(valid["text_length_words"].max()) if len(valid) else 0,
        },
        "rating_text_contradictions": int(contradiction_mask.sum()),
        "contradiction_breakdown": {str(key): int(value) for key, value in result.loc[contradiction_mask, "rating_text_contradiction"].value_counts().items()},
        "aspect_coverage": {aspect: {"reviews": count, "rate_percent": round(count / len(valid) * 100, 2) if len(valid) else 0} for aspect, count in aspect_counts.items()},
    }
    return result, summary


def main() -> None:
    parser = argparse.ArgumentParser(description="EDA cho dữ liệu review đã tiền xử lý")
    parser.add_argument("--input", default="data/processed/reviews_processed.csv")
    parser.add_argument("--output-dir", default="data/processed/eda")
    parser.add_argument("--aspects", default=DEFAULT_ASPECTS)
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    data = pd.read_csv(args.input)
    result, summary = build_report(data, load_aspects(args.aspects))
    detail_path = os.path.join(args.output_dir, "eda_review_details.csv")
    summary_path = os.path.join(args.output_dir, "eda_summary.json")
    result.to_csv(detail_path, index=False, encoding="utf-8-sig")
    with open(summary_path, "w", encoding="utf-8") as file:
        json.dump(summary, file, ensure_ascii=False, indent=2)

    print("=" * 64)
    print("EDA REPORT - CUSTOMER VOICE")
    print("=" * 64)
    print(f"Tổng review                 : {summary['total_reviews']}")
    print(f"Review hợp lệ               : {summary['valid_reviews']}")
    print(f"Nghịch lý rating - text     : {summary['rating_text_contradictions']}")
    print(f"Phân bố rating              : {summary['rating_distribution']}")
    print(f"Độ dài từ (mean / median)   : {summary['word_count']['mean']} / {summary['word_count']['median']}")
    print(f"Độ bao phủ aspect           : {summary['aspect_coverage']}")
    print(f"Chi tiết                    : {detail_path}")
    print(f"Tổng hợp                    : {summary_path}")


if __name__ == "__main__":
    main()
