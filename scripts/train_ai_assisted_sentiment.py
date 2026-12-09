"""Run an isolated, explicit experiment with AI-assisted sentiment labels.

The manual SQL workflow and active model remain separate. Reserved test labels
are never used for fitting, selecting parameters or reporting CV metrics.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.modeling.ai_assisted_training import load_ai_assisted_training_data
from src.modeling.sentiment_evaluation import (
    evaluate_models,
    train_and_save_best_model,
    write_evaluation_artifacts,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument(
        "--reserved-test", type=Path,
        default=ROOT / "data/processed/manual_labels_test_independent.csv",
        help="Only identities and text are read to check train/test separation.",
    )
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--model-dir", type=Path)
    parser.add_argument("--splits", type=int, default=5)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--nested-outer-splits", type=int, default=5)
    parser.add_argument("--nested-inner-splits", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    run_id = "ai_assisted_" + datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output = args.output_dir or ROOT / "data/processed/evaluation" / run_id
    model_dir = args.model_dir or ROOT / "models/experiments" / run_id
    if output.exists() or model_dir.exists():
        parser.error("Use new output/model directories to preserve earlier experiment results.")
    if min(args.splits, args.nested_outer_splits, args.nested_inner_splits) < 2 or args.repeats < 1:
        parser.error("CV split counts must be at least 2; repeats must be positive.")

    print("Checking AI label provenance and reserved-test separation...", flush=True)
    data, issues, audit = load_ai_assisted_training_data(args.labels, holdout_path=args.reserved_test)
    audit.update({
        "all_input_rows_used_as_training": True,
        "validation_policy": "Former validation_pool rows are included in training; tuning uses CV only.",
        "metrics_scope": "Cross-validation agreement with AI-assisted labels; independent human-labelled test pending.",
        "sql_annotations_updated": False,
        "active_model_updated": False,
        "test_labels_used": False,
    })
    output.mkdir(parents=True)
    # This is an experiment snapshot, not a replacement for the source labels.
    data.to_csv(output / "training_snapshot.csv", index=False, encoding="utf-8-sig")
    (output / "input_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    print(json.dumps({
        "training_samples": len(data), "classes": audit["class_distribution"],
        "output_dir": str(output), "model_dir": str(model_dir),
    }, ensure_ascii=False), flush=True)
    print("Running repeated CV model comparisons and nested CV parameter selection...", flush=True)
    evaluation = evaluate_models(
        data, n_splits=args.splits, n_repeats=args.repeats,
        nested_outer_splits=args.nested_outer_splits,
        nested_inner_splits=args.nested_inner_splits, random_state=args.seed,
    )
    metadata = train_and_save_best_model(
        data, evaluation, model_path=model_dir / "sentiment_model.joblib",
        metadata_path=model_dir / "sentiment_model_metadata.json",
        training_dataset_fingerprint=audit["training_dataset_fingerprint"],
        audit_summary=audit, random_state=args.seed, label_source="ai_assisted",
    )
    write_evaluation_artifacts(evaluation, output_dir=output, audit_summary=audit, issues=issues)
    current_source_hash = hashlib.sha256(args.labels.read_bytes()).hexdigest()
    if current_source_hash != audit["source_labels_sha256"]:
        raise RuntimeError("Source CSV changed during this run; review the immutable training snapshot before using the result.")
    run = {
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "label_source": metadata["label_source"],
        "source_unchanged": True,
        "training_samples": len(data),
        "output_dir": str(output.resolve()),
        "model_path": str((model_dir / "sentiment_model.joblib").resolve()),
        "metadata_path": str((model_dir / "sentiment_model_metadata.json").resolve()),
        "model_sha256": metadata["model_sha256"],
        "nested_cv_metrics": evaluation["nested_selection"]["outer_reporting_metrics"],
        "independent_test_scored": False,
        "deployment_ready": False,
    }
    (output / "run_manifest.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(run, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
