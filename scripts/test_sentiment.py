"""Predict or score the reserved test without updating human labels or fitting."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.modeling.holdout_workflow import save_holdout_results
from src.modeling.sentiment_holdout import evaluate_holdout, predict_holdout
from src.modeling.shared_annotations import SharedAnnotations


def main() -> None:
    parser = argparse.ArgumentParser(description="Cho máy dự đoán tập kiểm thử; thêm --score khi đã có đủ nhãn chuẩn.")
    parser.add_argument("--training", type=Path, default=ROOT / "data/processed/manual_labels.csv")
    parser.add_argument("--test", type=Path, default=ROOT / "data/processed/manual_labels_test_independent.csv")
    parser.add_argument("--processed", type=Path, default=ROOT / "data/processed/reviews_processed.csv")
    parser.add_argument("--reference", type=Path, default=ROOT / "data/processed/manual_labels_test.csv")
    parser.add_argument("--model", type=Path, default=ROOT / "models/sentiment_model.joblib")
    parser.add_argument("--metadata", type=Path, default=ROOT / "models/sentiment_model_metadata.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/processed/evaluation/holdout")
    parser.add_argument("--score", action="store_true", help="Đối chiếu dự đoán với nhãn kiểm thử do người gán.")
    parser.add_argument("--csv-only", action="store_true", help="Dùng các tệp CSV đầu vào thay cho dữ liệu dùng chung trên SQL Server.")
    args = parser.parse_args()
    try:
        if args.csv_only:
            report, outcomes = _run(args)
        else:
            with SharedAnnotations(ROOT).snapshot() as paths:
                args.training, args.test = paths["train"], paths["test"]
                args.processed, args.reference = paths["processed"], paths["reference"]
                report, outcomes = _run(args)
        save_holdout_results(report, outcomes, args.output_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Đã lưu kết quả riêng tại {args.output_dir}")


def _run(args):
    runner = evaluate_holdout if args.score else predict_holdout
    return runner(args.training, args.test, args.model, args.metadata,
                  processed_path=args.processed, reference_path=args.reference)


if __name__ == "__main__":
    main()
