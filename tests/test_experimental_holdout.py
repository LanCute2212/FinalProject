"""Frozen AI-assisted models never fit or silently score a partial holdout."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from src.data_quality import dataset_fingerprint
from src.modeling.experimental_holdout import evaluate_experimental_holdout, predict_experimental_holdout
from src.modeling.holdout_workflow import annotation_progress
from src.sentiment_schema import LABEL_NAMES, SCHEMA_ID


class ExperimentalHoldoutTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.training_path = self.root / "training.csv"
        self.test_path = self.root / "test.csv"
        self.model_path = self.root / "model.joblib"
        self.metadata_path = self.root / "metadata.json"
        self.training = pd.DataFrame([
            {"platform": "tiki", "product_id": "train", "review_id": f"train-{i}",
             "text": text, "comment_text_raw": text, "text_model": text, "label": label}
            for i, (text, label) in enumerate([
                ("beautiful excellent", "positive"), ("broken poor", "negative"),
                ("beautiful but broken", "mixed"),
            ])
        ])
        self.training.to_csv(self.training_path, index=False, encoding="utf-8-sig")
        self.test = pd.DataFrame([
            {"platform": "tiki", "product_id": "reserved", "review_id": f"test-{i}",
             "text": text, "text_model": text, "sentiment_manual": LABEL_NAMES[label],
             "sentiment_source": "manual", "annotation_status": "labelled"}
            for i, (text, label) in enumerate([
                ("excellent condition", "positive"), ("poor condition", "negative"),
                ("excellent but poor delivery", "mixed"),
            ])
        ])
        self._write_test()
        model = Pipeline([("tfidf", TfidfVectorizer()), ("classifier", LogisticRegression())])
        model.fit(self.training["text"], self.training["label"])
        joblib.dump(model, self.model_path)
        self.metadata = {
            "label_source": "ai_assisted", "label_schema": SCHEMA_ID,
            "classes": list(LABEL_NAMES), "training_samples": len(self.training),
            "training_dataset_fingerprint": dataset_fingerprint(self.training[["review_id", "text", "label"]]),
            "model_sha256": hashlib.sha256(self.model_path.read_bytes()).hexdigest(),
        }
        self.metadata_path.write_text(json.dumps(self.metadata), encoding="utf-8")

    def _write_test(self):
        self.test.to_csv(self.test_path, index=False, encoding="utf-8-sig")

    def _run(self, score=False):
        runner = evaluate_experimental_holdout if score else predict_experimental_holdout
        return runner(self.training_path, self.test_path, self.model_path, self.metadata_path)

    def test_predicts_pending_without_fit_or_partial_metrics_and_preserves_sources(self):
        self.test.loc[0, ["sentiment_manual", "sentiment_source", "annotation_status"]] = ["", "", "needs_review"]
        self._write_test()
        paths = [self.training_path, self.test_path, self.model_path, self.metadata_path]
        before = [path.read_bytes() for path in paths]
        with patch("sklearn.pipeline.Pipeline.fit", side_effect=AssertionError("must not fit")):
            report, outcomes = self._run()
        self.assertFalse(report["scored"])
        self.assertEqual(report["pending_samples"], 1)
        self.assertEqual(len(outcomes), 3)
        self.assertNotIn("accuracy", report)
        self.assertNotIn("correct", outcomes)
        self.assertEqual(before, [path.read_bytes() for path in paths])
        with patch("src.modeling.experimental_holdout.joblib.load") as loader:
            with self.assertRaisesRegex(ValueError, "cần xem lại|chưa gán nhãn"):
                self._run(score=True)
            loader.assert_not_called()

    def test_scores_complete_manual_holdout_and_reports_exclusions(self):
        excluded = self.test.iloc[[0]].copy()
        excluded["review_id"] = "test-excluded"
        excluded[["text", "text_model"]] = "no opinion to classify"
        excluded[["sentiment_manual", "sentiment_source"]] = ""
        excluded["annotation_status"] = "excluded"
        self.test = pd.concat([self.test, excluded], ignore_index=True)
        self._write_test()
        with patch("sklearn.pipeline.Pipeline.fit", side_effect=AssertionError("must not fit")):
            report, outcomes = self._run(score=True)
        self.assertTrue(report["scored"])
        self.assertEqual(report["test_samples"], 3)
        self.assertEqual(report["reserved_samples"], 4)
        self.assertEqual(report["excluded_samples"], 1)
        self.assertEqual(report["accuracy"], outcomes["correct"].mean())
        self.assertEqual(sum(map(sum, report["confusion_matrix"])), 3)
        self.assertFalse(report["deployment_ready"])
        self.assertFalse(report["test_used_for_tuning"])

    def test_overlap_is_blocked_by_product_id_review_id_or_any_text(self):
        original = self.test.copy()
        for column, value in [("product_id", "train"), ("review_id", "train-0"),
                              ("text", "BEAUTIFUL  EXCELLENT")]:
            with self.subTest(column=column):
                self.test = original.copy()
                self.test.loc[0, column] = value
                self._write_test()
                with patch("src.modeling.experimental_holdout.joblib.load") as loader:
                    with self.assertRaisesRegex(ValueError, "trùng"):
                        self._run()
                    loader.assert_not_called()

    def test_model_and_training_tampering_rejected_before_deserialization(self):
        model_bytes = self.model_path.read_bytes()
        self.model_path.write_bytes(model_bytes + b"changed")
        with patch("src.modeling.experimental_holdout.joblib.load") as loader:
            with self.assertRaisesRegex(ValueError, "mã kiểm tra"):
                self._run()
            loader.assert_not_called()
        self.model_path.write_bytes(model_bytes)
        self.training.loc[0, "label"] = "negative"
        self.training.to_csv(self.training_path, index=False, encoding="utf-8-sig")
        with patch("src.modeling.experimental_holdout.joblib.load") as loader:
            with self.assertRaisesRegex(ValueError, "không khớp ảnh chụp"):
                self._run()
            loader.assert_not_called()

    def test_scoring_rejects_ai_targets_and_old_schema(self):
        self.test.loc[0, "sentiment_source"] = "ai"
        self._write_test()
        with self.assertRaisesRegex(ValueError, "do người gán"):
            self._run(score=True)
        self.metadata["label_source"] = "manual"
        self.metadata_path.write_text(json.dumps(self.metadata), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "AI-assisted"):
            self._run()

    def test_authorized_assistant_adjudication_is_scored_without_losing_provenance(self):
        self.test.loc[0, "sentiment_source"] = "assistant_adjudicated"
        self.test.loc[0, "adjudication_user_authorized"] = "TRUE"
        self.test.loc[0, "label_schema"] = SCHEMA_ID
        self._write_test()
        original = self.test_path.read_bytes()
        report, outcomes = self._run(score=True)
        self.assertEqual(annotation_progress(self.test)["pending"], 0)
        self.assertEqual(report["test_label_source"], "human_with_assistant_adjudication")
        self.assertEqual(report["assistant_adjudicated_samples"], 1)
        self.assertEqual(report["test_label_source_distribution"], {"manual": 2, "assistant_adjudicated": 1})
        self.assertEqual(outcomes.loc[0, "sentiment_source"], "assistant_adjudicated")
        self.assertEqual(original, self.test_path.read_bytes())

    def test_unapproved_or_incompatible_assistant_adjudication_is_not_gold(self):
        for authorized, schema in [("", SCHEMA_ID), ("FALSE", SCHEMA_ID), ("TRUE", "old-schema")]:
            with self.subTest(authorized=authorized, schema=schema):
                self.test.loc[0, "sentiment_source"] = "assistant_adjudicated"
                self.test.loc[0, "adjudication_user_authorized"] = authorized
                self.test.loc[0, "label_schema"] = schema
                self._write_test()
                self.assertEqual(annotation_progress(self.test)["pending"], 1)
                with patch("src.modeling.experimental_holdout.joblib.load") as loader:
                    with self.assertRaisesRegex(ValueError, "ủy quyền"):
                        self._run(score=True)
                    loader.assert_not_called()


if __name__ == "__main__":
    unittest.main()
