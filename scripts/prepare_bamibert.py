"""Tính sẵn kết quả BamiBERT cho các đánh giá đang chờ, để website chỉ việc đọc.

Website tự gọi script này khi quản trị viên bấm chuẩn bị. Có thể chạy tay với --all
để xếp hàng toàn bộ đánh giá đủ điều kiện rồi tính. Dừng giữa chừng không mất phần đã tính.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.modeling import bamibert_runtime, bamibert_store


def queue_everything() -> int:
    """The same reviews the report pages analyse, read from SQL Server."""
    from src.modeling.review_runtime import classify_reviews
    from src.modeling.sentiment_runtime import load_shared_runtime_paths
    from src.storage.sql_server_store import SQLServerStore

    with SQLServerStore(initialize=False) as store:
        reviews = store.load_reviews_dataframe(include_raw_payload=False)
    classified = classify_reviews(reviews, load_shared_runtime_paths(ROOT), use_bamibert=False)
    return bamibert_store.enqueue(bamibert_runtime.eligible_texts(classified), complete=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="Xếp hàng mọi đánh giá đủ điều kiện trước khi tính")
    parser.add_argument("--linger", type=float, default=0, help="Số giây chờ thêm khi hết việc, để trả lời ngay câu mới")
    args = parser.parse_args()
    problems = bamibert_store.problems()
    if problems:
        raise SystemExit("\n".join(problems))
    if args.all:
        print("Đã xếp hàng", queue_everything(), "đánh giá chưa có kết quả", flush=True)
    if not bamibert_store.claim_worker():
        raise SystemExit("Đang có một tiến trình khác chuẩn bị kết quả.")
    bamibert_store.keep_alive()
    try:
        done = bamibert_store.run_queue(bamibert_runtime.compute_texts, linger=args.linger)
    except BaseException as error:
        bamibert_store.report_worker(status="failed", error=str(error) or type(error).__name__)
        raise
    print("Đã tính", done, "đánh giá", flush=True)


if __name__ == "__main__":
    main()
