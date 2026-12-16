"""Verify the frozen BamiBERT independent holdout artifact."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "full-check" / "2026-12-16-priority-5-bamibert"
REPORT = OUT / "independent_test_report.json"
PREDICTIONS = OUT / "independent_test_predictions.csv"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    report = json.loads(REPORT.read_text(encoding="utf8"))
    rows = list(csv.DictReader(PREDICTIONS.open(encoding="utf8", newline="")))
    if report["model"] != "bamibert_v1" or report["used_for_training"]:
        raise SystemExit("Unexpected BamiBERT independent-test metadata")
    if len(rows) != report["dataset"]["rows"] or len(rows) != 300:
        raise SystemExit(f"Expected 300 prediction rows, got {len(rows)}")
    if sha256(PREDICTIONS) != report["artifacts"]["predictions_sha256"]:
        raise SystemExit("Prediction artifact hash mismatch")
    if any(
        row.get("sentiment_status") == "predicted"
        and row.get("absa_prediction_source") != "bamibert_v1"
        for row in rows
    ):
        raise SystemExit("Prediction artifact contains a non-BamiBERT source")
    print(
        "BamiBERT independent holdout OK",
        f"rows={len(rows)}",
        f"overall_scored={report['dataset']['overall_scored']}",
        f"absa_exact={report['metrics']['absa_exact_match_correct']}/{report['metrics']['absa_exact_match_denominator']}",
    )


if __name__ == "__main__":
    main()
