"""Export confirmed training_data/test_data from SQL and share a frozen model.

This command never fits a model or imports labels from a teammate's CSV.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.modeling.ai_experiment import ai_experiment_paths
from src.modeling.experimental_holdout import evaluate_experimental_holdout
from src.modeling.holdout_workflow import save_holdout_results
from src.modeling.sentiment_evaluation import load_audited_training_data
from src.modeling.sentiment_holdout import evaluate_holdout
from src.storage.annotation_store import clean_annotations
from src.modeling.shared_annotations import SharedAnnotations
from src.storage.sentiment_bundle_store import SentimentBundleStore, materialize_bundle


def prepare(root: Path, *, output: Path, candidate: dict | None = None):
    """Use current SQL decisions; retain the model's original training snapshot.

    ``candidate`` holds the files of a newly trained model. Without it the
    shared model is exported again, together with its earlier approval.
    """
    previous = {}
    with SentimentBundleStore(initialize=False) if candidate else SentimentBundleStore() as store:
        try:
            stored = store.active_bundle()
        except ValueError:
            paths = candidate or ai_experiment_paths(root)
        else:
            if candidate:
                paths = candidate
                # Label confirmation covers the shared labels; scores and
                # approval belong to the old model and are not carried over.
                previous = {key: value for key, value in stored[3].items() if key == "confirmation_note"}
            else:
                paths = materialize_bundle(root, stored)
                previous = stored[3]
    if not paths:
        raise ValueError("Chưa có model và snapshot huấn luyện để chia sẻ.")
    output.mkdir(parents=True, exist_ok=True)
    bundle = SharedAnnotations(root).load_bundle()
    for name, key in (("training_data", "train"), ("test_data", "test")):
        clean_annotations(bundle[key]).to_csv(output / f"{name}.csv", index=False, encoding="utf-8-sig")
    _, _, audit = load_audited_training_data(output / "training_data.csv", holdout_path=output / "test_data.csv")
    metadata = json.loads(paths["metadata"].read_text(encoding="utf-8-sig"))
    if audit["training_dataset_fingerprint"] != metadata["training_dataset_fingerprint"]:
        raise ValueError("Nhãn huấn luyện đã thay đổi sau khi mô hình này được huấn luyện. Hãy huấn luyện lại rồi thử tiếp.")
    snapshot = paths.get("model_training", paths["training"])
    if metadata["label_source"] == "ai_assisted":
        report, outcomes = evaluate_experimental_holdout(snapshot, output / "test_data.csv", paths["model"], paths["metadata"])
    else:
        report, outcomes = evaluate_holdout(output / "training_data.csv", output / "test_data.csv", paths["model"], paths["metadata"])
    save_holdout_results(report, outcomes, output)
    files = {name: (output / name).read_bytes() for name in ("training_data.csv", "test_data.csv", "test_report.json", "test.csv")}
    files["test_snapshot.csv"] = files["test_data.csv"]
    files["training_snapshot.csv"] = snapshot.read_bytes()
    files.update({name: paths[key].read_bytes() for name, key in (
        ("sentiment_model.joblib", "model"), ("sentiment_model_metadata.json", "metadata"))})
    for name in ("summary.json", "nested_cv_summary.json", "model_comparison.csv", "input_audit.json"):
        path = paths["evaluation"] / name
        if path.exists():
            files[name] = path.read_bytes()
    manifest = {
        **{key: value for key, value in previous.items() if key != "files"},
        "human_confirmed": True, "training_label_source": "manual",
        "original_training_label_source": metadata["label_source"],
        "training_source_name": "training_data.csv", "test_source_name": "test_data.csv",
        "model_sha256": hashlib.sha256(files["sentiment_model.joblib"]).hexdigest(),
        "training_dataset_fingerprint": audit["training_dataset_fingerprint"],
        "train_rows": audit["training_samples"], "reserved_test_rows": len(bundle["test"]),
        "scored_test_rows": report["test_samples"], "excluded_test_rows": report["excluded_samples"],
        "test_accuracy": report["accuracy"], "test_macro_f1": report["macro_f1"],
        "published_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    # Sharing artifacts does not grant new permission to enable dashboard inference.
    manifest.setdefault("runtime_enabled", False)
    manifest.setdefault("runtime_scope", "project_dashboard")
    return files, manifest, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="CSV/report export directory; defaults to TEMP.")
    parser.add_argument("--publish", action="store_true", help="Store complete training_data/test_data/model on the shared SQL DB.")
    args = parser.parse_args()
    output = args.output_dir or Path(tempfile.mkdtemp(prefix="confirmed_sentiment_export_"))
    files, manifest, report = prepare(ROOT, output=output)
    if args.publish:
        with SentimentBundleStore() as store:
            bundle_id = store.publish(files, manifest)
        print("Published SQL bundle:", bundle_id)
    print(json.dumps({"output": str(output), "training_rows": manifest["train_rows"],
                      "test_rows": manifest["reserved_test_rows"], "scored": report["test_samples"],
                      "excluded": report["excluded_samples"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
