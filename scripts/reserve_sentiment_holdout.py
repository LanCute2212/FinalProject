"""Reserve a reproducible, product-disjoint set for human annotation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.data_quality import normalize_text
from src.modeling.sentiment_holdout import blocked_holdout_rows


DATA_DIR = ROOT / "data" / "processed"
ID_COLUMNS = ("platform", "product_id", "review_id")
HOLDOUT_COLUMNS = (
    "platform", "product_id", "product_name", "review_id", "text", "text_model",
    "sentiment_manual", "sentiment_source", "annotation_status", "labelled_at",
)


def _unique_reviews(candidates: pd.DataFrame) -> pd.DataFrame:
    seen_ids: set[tuple[str, str]] = set()
    seen_texts: set[str] = set()
    selected_indices = []
    for index, row in candidates.iterrows():
        review_key = (row["platform"], row["review_id"])
        texts = {
            normalize_text(row[column].replace("_", " ")) for column in ("text", "text_model")
        } - {""}
        if review_key in seen_ids or seen_texts.intersection(texts):
            continue
        seen_ids.add(review_key)
        seen_texts.update(texts)
        selected_indices.append(index)
    return candidates.loc[selected_indices]


def reserve_reviews(
    reviews: pd.DataFrame, training: pd.DataFrame, reference: pd.DataFrame, *,
    count: int = 300, seed: int = 42,
) -> pd.DataFrame:
    """Pick from 1–2, 3 and 4–5 stars in equal proportions for coverage.

    The stars determine sampling only. They and all previous labels are
    omitted from the output so human annotators can judge text on its own.
    """
    if count < 3:
        raise ValueError("Chọn ít nhất 3 mẫu để lấy được cả ba nhóm số sao.")
    required = {
        *ID_COLUMNS, "product_name", "rating", "comment_text_raw", "comment_text_segmented",
        "is_valid_for_text_analysis",
    }
    if missing := required.difference(reviews.columns):
        raise ValueError("Tệp dữ liệu đã xử lý thiếu cột " + ", ".join(sorted(missing)))

    # Resolve older training rows without product IDs using their review IDs
    # in the snapshot, including rows now marked invalid for text analysis.
    review_keys = ["platform", "review_id"]
    linked = blocked_holdout_rows(
        reviews[review_keys], training.reindex(columns=review_keys), match_products=False,
    )
    linked_products = reviews.loc[linked, ["platform", "product_id", "product_name"]]
    exposed = pd.concat([training, linked_products.drop_duplicates()], ignore_index=True)

    valid = reviews["is_valid_for_text_analysis"].astype(str).str.strip().str.lower().isin({"true", "1"})
    rating = pd.to_numeric(reviews["rating"], errors="coerce")
    candidates = reviews.loc[valid & rating.isin(range(1, 6))].copy().reset_index(drop=True)
    for column in (*ID_COLUMNS, "comment_text_raw", "comment_text_segmented"):
        candidates[column] = candidates[column].fillna("").astype(str).str.strip()
    candidates["platform"] = candidates["platform"].map(normalize_text)
    candidates = candidates.loc[
        ~candidates["platform"].str.startswith("mock")
        & candidates[[*ID_COLUMNS, "comment_text_raw", "comment_text_segmented"]].ne("").all(axis=1)
    ]
    candidates = candidates.loc[
        ~blocked_holdout_rows(candidates, exposed)
        & ~blocked_holdout_rows(candidates, reference, match_products=False)
    ].copy()
    candidates["text"] = candidates["comment_text_raw"]
    candidates["text_model"] = candidates["comment_text_segmented"]
    candidates["rating_group"] = pd.to_numeric(candidates["rating"]).map({1: 0, 2: 0, 3: 1, 4: 2, 5: 2})
    candidates = _unique_reviews(
        candidates.sort_values([*ID_COLUMNS, "text", "text_model"]).sample(frac=1, random_state=seed)
    )

    quotas = [count // 3 + int(group < count % 3) for group in range(3)]
    pools = candidates.groupby(["platform", "product_id"], sort=True)
    products = pd.Series(list(pools.groups), dtype=object).sample(frac=1, random_state=seed)
    selected = []
    for product in products:
        rows = pools.get_group(product)
        for group, remaining in enumerate(quotas):
            # Limit each product's contribution so no single product dominates.
            chosen = rows.loc[rows["rating_group"].eq(group)].head(min(10, remaining))
            selected.extend(chosen.index)
            quotas[group] -= len(chosen)
        if not any(quotas):
            break
    if any(quotas):
        raise ValueError(
            f"Chưa đủ mẫu độc lập từ nhiều sản phẩm. Còn thiếu {sum(quotas)} trên {count} mẫu."
        )

    result = candidates.loc[selected].sample(frac=1, random_state=seed).reset_index(drop=True)
    return result.assign(
        sentiment_manual="", sentiment_source="", annotation_status="pending", labelled_at="",
    ).loc[:, HOLDOUT_COLUMNS]


def _read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, encoding="utf-8-sig", dtype=dict.fromkeys(ID_COLUMNS, "string"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Tạo tệp đánh giá kiểm thử độc lập để gán nhãn tay.")
    parser.add_argument("--reviews", type=Path, default=DATA_DIR / "reviews_processed.csv")
    parser.add_argument("--training", type=Path, default=DATA_DIR / "manual_labels.csv")
    parser.add_argument("--reference", type=Path, default=DATA_DIR / "manual_labels_test.csv")
    parser.add_argument("--output", type=Path, default=DATA_DIR / "manual_labels_test_independent.csv")
    parser.add_argument("--count", type=int, default=300)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--csv-only", action="store_true", help="Tạo tệp CSV riêng thay cho tập test dùng chung trên SQL Server.")
    args = parser.parse_args()

    try:
        if not args.csv_only:
            from src.modeling.shared_annotations import SharedAnnotations
            repository = SharedAnnotations(ROOT)
            bundle = repository.load_bundle(include_reviews=True)
            if not bundle["test"].empty:
                raise ValueError("SQL Server đã có tập kiểm thử. Giữ nguyên tập đã chọn.")
            selected = reserve_reviews(bundle["processed"], bundle["train"], bundle["reference"], count=args.count, seed=args.seed)
            repository.create_test(selected)
            print(f"Đã giữ riêng {len(selected)} nhận xét trên SQL Server dùng chung.")
            return
        if args.output.exists():
            raise FileExistsError(f"Tệp kiểm thử đã tồn tại. Giữ bản hiện tại tại {args.output}.")
        selected = reserve_reviews(
            _read_csv(args.reviews), _read_csv(args.training), _read_csv(args.reference),
            count=args.count, seed=args.seed,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        selected.to_csv(args.output, encoding="utf-8-sig", index=False, mode="x")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    products = selected[["platform", "product_id"]].drop_duplicates()
    print(f"Đã giữ riêng {len(selected)} đánh giá của {len(products)} sản phẩm tại {args.output}.")


if __name__ == "__main__":
    main()
