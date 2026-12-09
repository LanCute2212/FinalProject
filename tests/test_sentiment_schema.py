"""Changing the class definition must preserve old gold and reject old models."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src.data_quality import prepare_training_labels
from src.sentiment_schema import SCHEMA_ID, LABELS, compatible_model, label_needs_review
from src.storage.annotation_store import mark_legacy_neutral, AnnotationStore
from src.modeling.sentiment_evaluation import evaluate_models
from src.modeling.sentiment_holdout import predict_holdout
from src.modeling.holdout_workflow import annotation_progress
from app import manual_label_candidates
from test_annotation_store import bundle, instance, record


class SentimentSchemaTests(unittest.TestCase):
    def test_neutral_is_preserved_for_review_and_never_becomes_mixed(self):
        original = {"sentiment_manual": "Trung tính", "text": "Mô tả sản phẩm", "annotation_status": "labelled"}
        changed = mark_legacy_neutral(original)
        self.assertEqual(changed["sentiment_manual"], "Trung tính")
        self.assertEqual(changed["legacy_sentiment_manual"], "Trung tính")
        self.assertEqual(changed["annotation_status"], "needs_review")
        self.assertEqual(original["annotation_status"], "labelled")

    def test_legacy_neutral_and_excluded_rows_are_not_training_targets(self):
        rows = pd.DataFrame([
            {"review_id": "a", "platform": "tiki", "text": "Hàng đẹp nhưng kém bền", "sentiment_manual": "Hỗn hợp", "sentiment_source": "manual"},
            {"review_id": "b", "platform": "tiki", "text": "Đen", "sentiment_manual": "Trung tính", "sentiment_source": "manual"},
            {"review_id": "c", "platform": "tiki", "text": "Không sử dụng", "sentiment_manual": "Tích cực", "sentiment_source": "manual", "annotation_status": "excluded"},
        ])
        usable, _ = prepare_training_labels(rows)
        self.assertEqual(usable.review_id.tolist(), ["a"])
        self.assertEqual(usable.sentiment_label.tolist(), ["mixed"])

    def test_new_human_annotation_is_not_blocked_by_a_reference_from_old_schema(self):
        training = pd.DataFrame([{"platform": "tiki", "review_id": "r1", "text": "Máy đẹp nhưng giao chậm",
                                  "sentiment_manual": "Hỗn hợp", "sentiment_source": "manual", "label_schema": SCHEMA_ID}])
        reference = training.assign(sentiment_manual="Tích cực").drop(columns=["label_schema"])
        usable, issues = prepare_training_labels(training, reference=reference)
        self.assertEqual(usable.sentiment_label.tolist(), ["mixed"])
        self.assertIn("legacy_schema_reference_disagreement", issues.issue_code.values)

    def test_old_labels_return_to_annotation_queue_but_skipped_rows_do_not(self):
        frame = pd.DataFrame({"platform": ["tiki"] * 3, "product_id": ["p1"] * 3,
                              "review_id": ["positive", "old", "skipped"], "is_valid_for_analysis": [True] * 3})
        labels = [{"platform": "tiki", "review_id": "positive", "sentiment_manual": "Tích cực"},
                  {"platform": "tiki", "review_id": "old", "sentiment_manual": "Trung tính"},
                  {"platform": "tiki", "review_id": "skipped", "annotation_status": "excluded"}]
        candidates = manual_label_candidates(frame, labels, reserved=pd.DataFrame())
        self.assertEqual(candidates.review_id.tolist(), ["old"])

    def test_empty_label_set_keeps_all_unlabelled_reviews(self):
        frame = pd.DataFrame({"platform": ["tiki"] * 2, "product_id": ["p1"] * 2,
                              "review_id": ["new-a", "new-b"], "is_valid_for_analysis": [True] * 2})
        candidates = manual_label_candidates(frame, [], reserved=pd.DataFrame())
        self.assertEqual(candidates.review_id.tolist(), ["new-a", "new-b"])

    def test_review_queue_prioritizes_legacy_labels_and_keeps_unlabelled_rows(self):
        frame = pd.DataFrame({"platform": ["tiki"] * 4, "product_id": ["p1"] * 4,
                              "review_id": ["new", "done", "old", "skipped"],
                              "is_valid_for_analysis": [True] * 4})
        labels = [{"platform": "tiki", "review_id": "done", "sentiment_manual": "Tích cực"},
                  {"platform": "tiki", "review_id": "old", "sentiment_manual": "Trung tính"},
                  {"platform": "tiki", "review_id": "skipped", "annotation_status": "excluded"}]
        candidates = manual_label_candidates(frame, labels, reserved=pd.DataFrame())
        self.assertEqual(candidates.review_id.tolist(), ["old", "new"])
        all_rows = manual_label_candidates(frame, labels, show_labeled=True, reserved=pd.DataFrame())
        self.assertEqual(all_rows.review_id.tolist(), ["old", "new", "done", "skipped"])

    def test_platform_label_takes_precedence_over_legacy_label_with_same_id(self):
        frame = pd.DataFrame({"platform": ["tiki", "shopee", "tiki"],
                              "product_id": ["p1"] * 3, "review_id": ["shared", "shared", "new"],
                              "is_valid_for_analysis": [True] * 3})
        labels = [{"platform": "", "review_id": "shared", "sentiment_manual": "Trung tính"},
                  {"platform": "tiki", "review_id": "shared", "sentiment_manual": "Tích cực"}]
        candidates = manual_label_candidates(frame, labels, reserved=pd.DataFrame())
        self.assertEqual(list(zip(candidates.platform, candidates.review_id)),
                         [("shopee", "shared"), ("tiki", "new")])

    def test_legacy_test_labels_are_pending_not_counted_as_completed(self):
        frame = pd.DataFrame({"sentiment_manual": ["Trung tính", "Hỗn hợp", ""],
                              "sentiment_source": ["manual", "manual", ""],
                              "annotation_status": ["labelled", "labelled", "excluded"]})
        self.assertEqual(annotation_progress(frame), {"total": 3, "labelled": 1, "pending": 1, "excluded": 1})

    def test_training_without_any_mixed_examples_stops_before_fitting(self):
        data = pd.DataFrame({"text": ["tốt", "tệ"] * 5, "label": ["positive", "negative"] * 5})
        with self.assertRaisesRegex(ValueError, "Hỗn hợp"):
            evaluate_models(data)

    def test_legacy_model_cannot_predict_as_if_neutral_meant_mixed(self):
        self.assertFalse(compatible_model({"classes": ["negative", "neutral", "positive"]}))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            metadata = root / "model.json"
            metadata.write_text(json.dumps({"classes": ["negative", "neutral", "positive"]}))
            with patch("src.modeling.sentiment_holdout.joblib.load") as loader:
                with self.assertRaisesRegex(ValueError, "Mô hình cũ"):
                    predict_holdout(root / "train.csv", root / "test.csv", root / "model.joblib", metadata)
                loader.assert_not_called()

    def test_saving_mixed_keeps_previous_manual_label_in_history(self):
        previous = {**record(), "sentiment_manual": "Trung tính", "annotation_status": "needs_review"}
        store, _ = instance(bundle(train=pd.DataFrame([previous])))
        saved = store.save_annotation("train", {**record(), "sentiment_manual": "Hỗn hợp"}, expected_version=1)
        self.assertEqual(saved["label_history"][0]["sentiment_manual"], "Trung tính")
        self.assertEqual(saved["sentiment_manual"], "Hỗn hợp")
        self.assertEqual(saved["label_schema"], SCHEMA_ID)

    def test_exclusion_preserves_history_and_rejects_new_neutral_assignments(self):
        store, _ = instance(bundle(train=pd.DataFrame([record()])))
        saved = store.save_annotation("train", {**record(), "annotation_status": "excluded"}, expected_version=1)
        self.assertEqual(saved["sentiment_manual"], "")
        self.assertEqual(saved["label_history"][0]["sentiment_manual"], "Tích cực")
        store, _ = instance(bundle())
        with self.assertRaisesRegex(ValueError, "Hỗn hợp"):
            store.save_annotation("train", {**record(), "sentiment_manual": "Trung tính"}, expected_version=0)


if __name__ == "__main__":
    unittest.main()
