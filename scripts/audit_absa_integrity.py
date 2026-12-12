"""Read-only audit of submitted ABSA labels, shared SQL and saved baselines.

This script does not fit models, change labels or select a runtime model.
Reports contain aggregate counts and hashes, not customer review contents.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import sys
import time
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from threadpoolctl import threadpool_limits

from src.modeling.absa_baseline import evaluate_baseline
from src.modeling.absa_data import (
    ABSA_COLUMNS, ASPECTS, KEY_COLUMNS, POLARITIES, apply_review_mask,
    dataset_from_frame, load_absa_csv, sha256_file, validate_disjoint,
)
from src.modeling.absa_runtime import apply_absa_model, load_active_absa
from src.storage.absa_store import AbsaAnnotationStore


SOURCE_HASHES = {
    "train": "6b11b22ad5bfdcc9b73034102e79f3b52ad643af69a5761889a463bbb562e4da",
    "test": "aa75c8f499a615152f645e43e93c4166c4b77c4f860a62d450655ada7e65c806",
}
REVIEW_MASK = {"1104186": ("quality", "packaging"), "10542150": ("quality",),
               "11226505": ("design",), "8312285": ("delivery",)}


def _json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def _sorted(frame, columns):
    return frame[[*KEY_COLUMNS, *columns]].fillna("").astype(str).set_index(list(KEY_COLUMNS)).sort_index()


def _partial_confirmed(dataset):
    return int(dataset.sentiment_mask[~dataset.complete].sum())


def audit(*, server=None, database=None, output=None):
    started = time.perf_counter()
    checks = []

    def check(name, success, detail=None):
        entry = {"name": name, "passed": bool(success)}
        if detail is not None:
            entry["detail"] = detail
        checks.append(entry)

    source_dir = ROOT / "data/exports/absa_manual_v2"
    sources = {}
    for name, expected_rows in (("train", 4237), ("test", 300)):
        path = source_dir / f"{name}_data_result.csv"
        sources[name] = load_absa_csv(path, original_path=source_dir / f"{name}_data.csv", expected_rows=expected_rows)
        check(f"{name}_submitted_csv_sha256", sources[name].source_sha256 == SOURCE_HASHES[name])
    split_report = validate_disjoint(sources["train"], sources["test"])
    check("csv_sources_and_raw_evidence_valid", True, {k: v.summary for k, v in sources.items()})
    check("train_test_disjoint", True, split_report)

    with AbsaAnnotationStore(server=server, database_name=database, initialize=False) as store:
        sql = store.load_absa_bundle()
        rows = store.connection.cursor().execute(
            "SELECT dataset_name, annotation_key, sample_order, payload_json, annotation_version "
            "FROM dbo.annotation_samples WHERE dataset_name IN (N'train', N'test') "
            "ORDER BY dataset_name, sample_order, annotation_key"
        ).fetchall()
        current = {name: {} for name in sources}
        for name, identity, order, payload, version in rows:
            current[name][identity] = {"payload": json.loads(payload), "sample_order": int(order), "version": int(version)}
        revisions = store.connection.cursor().execute(
            "SELECT dataset_name, snapshot_json FROM dbo.annotation_dataset_revisions "
            "WHERE reason LIKE N'User authorized importing both annotated ABSA v3 files%'"
        ).fetchall()
        backups = {name: json.loads(snapshot) for name, snapshot in revisions}
        for name in sources:
            expected = sources[name]
            dataset = dataset_from_frame(sql[name])
            pd.testing.assert_frame_equal(_sorted(sql[name], ABSA_COLUMNS), _sorted(expected.frame, ABSA_COLUMNS), check_dtype=False)
            check(f"{name}_all_45_sql_absa_cells_equal_csv", True)
            check(f"{name}_sql_raw_text_and_identity_equal_csv", dataset.keys == expected.keys and np.array_equal(dataset.texts, expected.texts))
            check(f"{name}_sql_versions_increment_once", np.array_equal(
                sql[name]["_annotation_version"].to_numpy(dtype=int), expected.frame["_annotation_version"].to_numpy(dtype=int) + 1))
            matched, count = True, 0
            for backup in backups.get(name, []):
                identity = backup["annotation_key"]
                live = current[name].get(identity)
                previous = json.loads(backup["payload_json"])
                without_absa = lambda record: {k: v for k, v in record.items() if k not in ABSA_COLUMNS}
                matched &= bool(live and without_absa(live["payload"]) == without_absa(previous)
                                and live["sample_order"] == int(backup["sample_order"])
                                and live["version"] == int(backup["annotation_version"]) + 1)
                count += 1
            check(f"{name}_non_absa_payload_order_and_versions_unchanged_since_import", matched and count == len(expected.frame),
                  {"checked_rows": count, "current_version_distribution": dict(Counter(map(int, sql[name]["_annotation_version"])))})
        counts = store.connection.cursor().execute("SELECT dataset_name, COUNT(*) FROM dbo.absa_aspect_labels GROUP BY dataset_name").fetchall()
        check("sql_unpivot_views_keep_all_seven_targets", dict(counts) == {"train": 29659, "test": 2100}, dict(counts))
        run_records = store.list_model_runs(limit=200)
        active = store.active_model_run(include_model=False)
        check("at_most_one_runtime_model", sum(r["runtime_enabled"] for r in run_records) <= 1)
        model_artifacts = [store.get_model_run(record["run_id"]) for record in run_records]
        store.connection.commit()

    train, test = sources["train"], sources["test"]
    scoring, mask_report = apply_review_mask(test, REVIEW_MASK)
    check("frozen_audit_mask_has_five_targets", len(mask_report["masked_aspect_cells"]) == 5)
    check("frozen_test_scoring_population", scoring.summary["confirmed_pairs"] == 403 and int(scoring.complete.sum()) == 268,
          {"confirmed_pairs": scoring.summary["confirmed_pairs"], "complete_rows": int(scoring.complete.sum()),
           "unknown_target_cells": int((~scoring.presence_mask).sum())})
    pd.testing.assert_frame_equal(scoring.frame, test.frame)
    check("test_mask_does_not_change_source_gold", True)

    local_root = ROOT / "data/processed/evaluation/absa"
    local_models = {p.parent.name: p for p in local_root.glob("*/absa_baseline.joblib")}
    artifacts = []
    for artifact in model_artifacts:
        digest = artifact["run_id"]
        check(f"sql_model_hash_{digest[:12]}", hashlib.sha256(artifact["model_bytes"]).hexdigest() == digest == artifact["model_sha256"])
        model = joblib.load(io.BytesIO(artifact["model_bytes"]))
        with threadpool_limits(limits=1):
            report, predictions = evaluate_baseline(model, scoring)
        check(f"recomputed_report_equals_sql_{digest[:12]}", report == artifact["report"])
        metadata = artifact["metadata"]
        check(f"sql_metadata_has_correct_task_and_model_{digest[:12]}", metadata.get("model_sha256") == digest
              and metadata.get("task") == "aspect_opinion_pair_and_polarity"
              and metadata.get("guideline_version") == "absa_v3_20261211"
              and metadata.get("test_used_to_fit_or_select_model") is False)
        per_run = {"run_id": digest, "runtime_enabled": artifact["runtime_enabled"],
                   "model_bytes": len(artifact["model_bytes"]), "recomputed_test_report": report, "local_runs": []}
        for name, model_path in local_models.items():
            if sha256_file(model_path) != digest:
                continue
            local = model_path.parent
            check(f"local_model_and_report_equal_sql_{name}", _json(local / "test_report.json") == artifact["report"])
            saved_predictions = pd.read_csv(local / "test_predictions.csv", dtype=str, keep_default_na=False)
            columns = ["platform", "product_id", "review_id", "aspect_sentiment_predicted", "prediction_status", *[f"pred_{a}_sentiment" for a in ASPECTS]]
            pd.testing.assert_frame_equal(saved_predictions[columns], predictions[columns].astype(str), check_dtype=False)
            check(f"saved_test_predictions_match_recomputed_{name}", True)
            cv = _json(local / "cv_report.json")
            groups = set(train.products)
            expected_splits = list(GroupKFold(n_splits=cv["fold_count"]).split(train.texts, groups=train.products))
            valid_products = []
            valid_row_count = 0
            cv_matches = len(cv["splits"]) == 3 and cv.get("test_used_for_selection") is False
            for split, (development, validation) in zip(cv["splits"], expected_splits):
                a, b = set(split["train_products"]), set(split["validation_products"])
                cv_matches &= not bool(a & b) and a | b == groups and not bool((a | b) & set(test.products))
                cv_matches &= a == set(train.products[development]) and b == set(train.products[validation])
                cv_matches &= split["train_rows"] == len(development) and split["validation_rows"] == len(validation)
                valid_products += list(b)
                valid_row_count += len(validation)
            cv_matches &= set(valid_products) == groups and len(valid_products) == len(groups) and valid_row_count == len(train.frame)
            check(f"cv_product_folds_disjoint_and_complete_{name}", cv_matches,
                  {"folds": cv["fold_count"], "selected_candidate": cv["selected_candidate"],
                   "mean_macro_pair_f1": {key: value["mean_joint_pair_macro_aspect_f1"] for key, value in cv["candidate_results"].items()}})
            manifest = _json(local / "run_manifest.json")
            listed = manifest.get("files")
            if listed:
                all_hashes = all((local / filename).exists() and sha256_file(local / filename) == expected for filename, expected in listed.items())
                check(f"manifest_hashes_{name}", all_hashes, {"files_checked": len(listed)})
            else:
                check(f"manifest_hashes_{name}", False, "Legacy dashboard run has no artifact hash map; implementation should add one for future runs.")
            per_run["local_runs"].append(name)
        artifacts.append(per_run)

    runtime = load_active_absa(server=server, database=database)
    runtime_input = test.frame[[*KEY_COLUMNS]].copy()
    runtime_input["comment_text_raw"] = test.texts
    runtime_start = time.perf_counter()
    runtime_predictions = apply_absa_model(runtime_input, runtime)
    runtime_seconds = time.perf_counter() - runtime_start
    check("runtime_uses_current_sql_selection", (runtime is None and active is None)
          or (runtime is not None and active is not None and runtime["run_id"] == active["run_id"]))
    if runtime is not None:
        direct = runtime["model"].predict_texts(test.texts)
        check("runtime_raw_only_predictions_equal_direct_model", np.array_equal(runtime_predictions["aspect_sentiment_predicted"], direct["aspect_sentiment_predicted"]))
        changed = runtime_input.assign(rating=1, aspect_sentiment="service=negative", sentiment_manual="negative", text_model="invented cleaned model text")
        alternate = apply_absa_model(changed, runtime)
        check("runtime_ignores_stars_gold_and_cleaned_text", runtime_predictions["aspect_sentiment_predicted"].equals(alternate["aspect_sentiment_predicted"]))
    active_id = runtime["run_id"] if runtime else None

    class_limits = []
    for aspect in ASPECTS:
        for sentiment in POLARITIES:
            train_count = train.summary["support"][aspect][sentiment]
            test_count = test.summary["support"][aspect][sentiment]
            if train_count < 10 or test_count == 0:
                class_limits.append({"aspect": aspect, "sentiment": sentiment, "train": train_count, "test": test_count})
    result = {
        "created_at": datetime.now(ZoneInfo("Asia/Saigon")).isoformat(),
        "operation": "read_only_audit_no_fit_no_label_or_selection_writes",
        "status": "passed" if all(c["passed"] for c in checks) else "findings",
        "passed_checks": sum(c["passed"] for c in checks), "total_checks": len(checks),
        "checks": checks, "source_hashes": SOURCE_HASHES,
        "source_summaries": {k: v.summary for k, v in sources.items()},
        "confirmed_pairs_in_pending_rows": {k: _partial_confirmed(v) for k, v in sources.items()},
        "active_run_id": active_id, "runtime_test_300_seconds": runtime_seconds,
        "model_artifacts": artifacts, "limited_or_unobserved_classes": class_limits,
        "limitations": [
            "Evidence exact-substring validation checks structure, not independent human semantic agreement.",
            "ABSA annotator/source fields remain unspecified in all submitted rows; do not claim two independent human annotations.",
            "Disjoint text check covers normalized exact duplicates, not every semantic near-duplicate.",
            "Known pending targets remain masked; class support and test coverage limit generalization claims.",
            "PhoBERT must retain frozen train/test identity and masks, fit preprocessing on train only and tune on train development folds, never this held-out test.",
        ],
        "elapsed_seconds": time.perf_counter() - started,
    }
    output = Path(output or local_root / "full_check_20261211/integrity.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server")
    parser.add_argument("--database")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = audit(server=args.server, database=args.database, output=args.output)
    print(json.dumps({key: result[key] for key in ("status", "passed_checks", "total_checks", "active_run_id", "runtime_test_300_seconds", "elapsed_seconds")}, ensure_ascii=False))
    print(json.dumps({"findings": [c for c in result["checks"] if not c["passed"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
