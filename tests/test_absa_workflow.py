"""The shared ABSA run is train-only, auditable and never activates runtime."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src.modeling.absa_data import ABSA_COLUMNS, ASPECTS, GUIDELINE_VERSION
from src.modeling.absa_workflow import train_shared_absa


class FakeModel:
    class_weight = "balanced"

    def predict_texts(self, texts):
        return pd.DataFrame({"text": list(texts), "aspect_sentiment_predicted": [""] * len(texts)})


def review(review_id: str, product_id: str, text: str) -> dict:
    row = {column: "" for column in ABSA_COLUMNS}
    row.update(platform="tiki", product_id=product_id, review_id=review_id, text=text,
               absa_complete="true", absa_annotation_status="completed",
               absa_guideline_version=GUIDELINE_VERSION)
    for aspect in ASPECTS:
        row[f"absa_{aspect}_status"] = "not_present"
    return row


class FakeStore:
    def __init__(self, frames, existing=None):
        self.frames, self.existing, self.archived, self.selected = frames, existing, [], False

    def load_absa_bundle(self): return self.frames
    def get_model_run(self, run_id): return self.existing
    def archive_model_run(self, run_id, model_bytes, metadata, report):
        self.archived.append((run_id, model_bytes, metadata, report))
        return {"run_id": run_id, "model_sha256": run_id, "runtime_enabled": False}
    def select_active_model_run(self, *args, **kwargs):
        self.selected = True
        raise AssertionError("Training must never activate a model.")


def frames():
    train = pd.DataFrame([review("train-1", "train-product-1", "train one"),
                          review("train-2", "train-product-2", "train two"),
                          review("train-3", "train-product-3", "train three")])
    test = pd.DataFrame([review("1104186", "test-product-1", "test one"),
                         review("test-2", "test-product-2", "test two")])
    return {"train": train, "test": test}


class SharedAbsaWorkflowTests(unittest.TestCase):
    def _run(self, store, directory, events=None):
        events = events if events is not None else []
        model, report = FakeModel(), {"joint_pair_micro": {"f1": 0.5}, "complete_rows_for_exact_match": 1}

        def fit(dataset, **kwargs):
            events.append("fit")
            self.assertEqual({key[2] for key in dataset.keys}, {"train-1", "train-2", "train-3"})
            self.assertEqual(kwargs["n_splits"], 3)
            self.assertEqual(len(list(Path(directory).glob("data/processed/evaluation/absa/*/test_review_mask.json"))), 1)
            return model, {"selected_candidate": "balanced", "feature_spec": {"text_only": True}}

        def score(actual, dataset):
            events.append("score")
            self.assertEqual(events[:2], ["fit", "score"])
            self.assertIs(actual, model)
            self.assertFalse(dataset.presence_mask[0, 0])
            self.assertFalse(dataset.complete[0])
            self.assertTrue(dataset.complete[1])
            return report, model.predict_texts(dataset.texts)

        def dump(actual, path, **kwargs): Path(path).write_bytes(b"deterministic-test-model")

        with patch("src.modeling.absa_workflow.train_select_baseline", side_effect=fit), \
             patch("src.modeling.absa_workflow.evaluate_baseline", side_effect=score), \
             patch("src.modeling.absa_workflow.joblib.dump", side_effect=dump), \
             patch("src.modeling.absa_workflow.joblib.load", return_value=model):
            return train_shared_absa(store, output_root=directory)

    def test_fit_is_train_only_mask_is_frozen_and_labels_are_unchanged(self):
        source, original = frames(), None
        original = {name: frame.copy(deep=True) for name, frame in source.items()}
        store = FakeStore(source)
        with tempfile.TemporaryDirectory() as directory:
            result = self._run(store, directory)
            run = Path(result["run_directory"])
            self.assertTrue((run / "test_review_mask.json").exists())
            self.assertTrue((run / "test_predictions.csv").exists())
            manifest = json.loads((run / "run_manifest.json").read_text(encoding="utf-8"))
            self.assertNotIn("model_bytes", json.dumps(manifest, ensure_ascii=False))
        for name in source: pd.testing.assert_frame_equal(source[name], original[name])
        self.assertEqual(len(store.archived), 1)
        self.assertFalse(store.selected)
        self.assertFalse(store.archived[0][2]["runtime_enabled"])

    def test_identical_existing_artifact_is_reused_without_overwrite(self):
        store = FakeStore(frames())
        with tempfile.TemporaryDirectory() as directory: first = self._run(store, directory)
        store.existing = {"model_bytes": b"deterministic-test-model", "model_sha256": first["run_id"],
                          "report": first["test_report"], "runtime_enabled": True, "metadata": first["metadata"]}
        store.archived.clear()
        with tempfile.TemporaryDirectory() as directory: second = self._run(store, directory)
        self.assertTrue(second["archive"]["reused_existing"])
        self.assertTrue(second["archive"]["original_metadata_preserved"])
        self.assertEqual(store.archived, [])
        self.assertTrue(second["runtime_enabled"])

    def test_failure_writes_phase_file_and_does_not_archive(self):
        store = FakeStore(frames())
        with tempfile.TemporaryDirectory() as directory, patch("src.modeling.absa_workflow.train_select_baseline", side_effect=RuntimeError("fit failed")):
            with self.assertRaisesRegex(RuntimeError, "fit failed"): train_shared_absa(store, output_root=directory)
            failed = list(Path(directory).glob("data/processed/evaluation/absa/*/FAILED.json"))
            self.assertEqual(len(failed), 1)
            payload = json.loads(failed[0].read_text(encoding="utf-8"))
            self.assertEqual(payload["phase"], "train_only_selection")
            self.assertFalse(payload["sql_model_archive_saved"])
        self.assertEqual(store.archived, [])

    def test_overlap_and_count_mismatch_stop_before_fit(self):
        source = frames(); source["test"].loc[0, "product_id"] = "train-product-1"
        store = FakeStore(source)
        with tempfile.TemporaryDirectory() as directory, patch("src.modeling.absa_workflow.train_select_baseline") as fit:
            with self.assertRaisesRegex(ValueError, "giao nhau"): train_shared_absa(store, output_root=directory)
            fit.assert_not_called()
        store = FakeStore(frames())
        with tempfile.TemporaryDirectory() as directory, patch("src.modeling.absa_workflow.train_select_baseline") as fit:
            with self.assertRaisesRegex(ValueError, "không khớp"):
                train_shared_absa(store, output_root=directory, expected_counts={"train": 4237})
            fit.assert_not_called()


if __name__ == "__main__": unittest.main()
