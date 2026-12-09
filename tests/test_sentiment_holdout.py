"""Verify actual train/test separation and prediction without fitting the test."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from scripts.reserve_sentiment_holdout import reserve_reviews
from src.modeling.holdout_workflow import (
    annotation_progress, load_reserved_test, update_reserved_test_label,
)
from src.modeling.sentiment_evaluation import load_audited_training_data, train_and_save_best_model
from src.modeling.sentiment_holdout import blocked_holdout_rows, evaluate_holdout, predict_holdout


class HoldoutTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.training = self.root / "manual_labels.csv"
        self.test = self.root / "manual_labels_test_independent.csv"
        self.processed = self.root / "processed.csv"
        self.model = self.root / "model.joblib"
        self.metadata = self.root / "model.json"
        rows = []
        for label, texts in {
            "Tiêu cực": ["hàng hỏng vỏ nứt", "giao trễ quá lâu", "chất lượng rất tệ"],
            "Hỗn hợp": ["máy đẹp nhưng hay lỗi", "rẻ nhưng dùng kém", "giao nhanh nhưng hộp móp"],
            "Tích cực": ["đẹp quá rất thích", "giao nhanh hài lòng", "chất lượng tuyệt vời"],
        }.items():
            for text in texts:
                rows.append({"platform": "tiki", "product_id": "train", "product_name": "Train",
                             "review_id": str(len(rows)), "text": text, "text_model": text,
                             "sentiment_manual": label, "sentiment_source": "manual"})
        pd.DataFrame(rows).to_csv(self.training, index=False, encoding="utf-8-sig")
        data, _, audit = load_audited_training_data(self.training)
        evaluation = {"protocol": "fixture", "best_model": "logistic_word", "nested_selection": {
            "full_data_inner_best_params": {"C": 1, "class_weight": "balanced"},
            "final_model_name": "fixture", "protocol": "fixture", "outer_splits": 2,
            "outer_repeats": 1, "inner_splits": 2, "inner_selection_metric": "macro_f1",
            "outer_reporting_metrics": {}, "per_class_recall": {},
        }}
        train_and_save_best_model(data, evaluation, model_path=self.model, metadata_path=self.metadata,
                                  training_dataset_fingerprint=audit["training_dataset_fingerprint"])
        self.reserved = pd.DataFrame([
            {"platform": "tiki", "product_id": "test", "product_name": "Test", "review_id": f"h{i}",
             "text": text, "text_model": text, "sentiment_manual": "", "sentiment_source": "",
             "annotation_status": "pending", "labelled_at": ""}
            for i, text in enumerate(["hàng hỏng không dùng được", "sản phẩm đẹp nhưng giao quá chậm", "giao cực nhanh thích lắm"])
        ])
        self.write_test()

    def write_test(self):
        self.reserved.to_csv(self.test, index=False, encoding="utf-8-sig")

    def run_test(self, *, score=False, **kwargs):
        runner = evaluate_holdout if score else predict_holdout
        return runner(self.training, self.test, self.model, self.metadata, **kwargs)

    def label_test(self):
        self.reserved["sentiment_manual"] = ["Tiêu cực", "Hỗn hợp", "Tích cực"]
        self.reserved["sentiment_source"] = "manual"
        self.reserved["annotation_status"] = "labelled"
        self.write_test()

    def test_predictions_on_unlabelled_test_never_fit_or_change_inputs(self):
        paths = (self.training, self.test, self.model, self.metadata)
        before = [path.read_bytes() for path in paths]
        with patch("sklearn.pipeline.Pipeline.fit", side_effect=AssertionError("must not fit")):
            report, outcomes = self.run_test()
        self.assertFalse(report["scored"])
        self.assertNotIn("accuracy", report)
        self.assertTrue(report["artifact_binding_verified"])
        self.assertEqual(len(outcomes), 3)
        self.assertTrue(outcomes["sentiment_manual"].isna().all())
        self.assertEqual(before, [path.read_bytes() for path in paths])

    def test_scoring_requires_manual_gold_and_reports_each_class(self):
        with self.assertRaisesRegex(ValueError, "chưa gán nhãn"):
            self.run_test(score=True)
        self.label_test()
        report, outcomes = self.run_test(score=True)
        self.assertTrue(report["scored"])
        self.assertEqual(report["test_samples"], 3)
        self.assertEqual(set(report["per_class"]), {"negative", "mixed", "positive"})
        self.assertEqual(sum(map(sum, report["confusion_matrix"])), 3)
        self.assertEqual(report["accuracy"], outcomes["correct"].mean())
        self.assertFalse(report["deployment_ready"])
        self.reserved.loc[0, "sentiment_source"] = "ai"
        self.write_test()
        with self.assertRaisesRegex(ValueError, "do người gán"):
            self.run_test(score=True)

    def test_same_product_other_review_is_blocked_before_training_and_prediction(self):
        self.reserved.loc[0, "product_id"] = "train"
        self.write_test()
        with self.assertRaisesRegex(ValueError, "trùng sản phẩm"):
            load_audited_training_data(self.training)
        with self.assertRaisesRegex(ValueError, "trùng sản phẩm"):
            self.run_test()

    def test_legacy_training_product_is_resolved_through_processed_snapshot(self):
        original = pd.read_csv(self.training, dtype=str)
        original = original.drop(columns=["product_id", "product_name"])
        original.to_csv(self.training, index=False)
        snapshot = original.rename(columns={"text": "comment_text_raw"}).assign(product_id="test", product_name="Test")
        snapshot.to_csv(self.processed, index=False)
        with self.assertRaisesRegex(ValueError, "trùng sản phẩm"):
            load_audited_training_data(self.training, processed_path=self.processed)

    def test_same_text_with_token_boundaries_or_legacy_review_id_is_blocked(self):
        frame = pd.DataFrame([{"platform": "tiki", "product_id": "1", "review_id": "r", "text": "giao_hàng tốt"}])
        same_text = pd.DataFrame([{"platform": "shopee", "product_id": "2", "review_id": "other", "text": "Giao hàng TỐT"}])
        legacy = pd.DataFrame([{"review_id": "r"}])
        self.assertTrue(blocked_holdout_rows(frame, same_text).all())
        self.assertTrue(blocked_holdout_rows(frame, legacy).all())
        self.assertFalse(blocked_holdout_rows(frame, same_text.assign(text="khác")).any())

    def test_duplicate_test_text_cannot_be_scored_or_predicted(self):
        self.reserved.loc[1, ["text", "text_model"]] = self.reserved.loc[0, ["text", "text_model"]].values
        self.write_test()
        with self.assertRaisesRegex(ValueError, "trùng lặp"):
            self.run_test()

    def test_changed_training_labels_require_retraining(self):
        original = pd.read_csv(self.training)
        original.loc[0, "sentiment_manual"] = "Hỗn hợp"
        original.to_csv(self.training, index=False)
        with self.assertRaisesRegex(ValueError, "không khớp bộ nhãn"):
            self.run_test()

    def test_model_hash_mismatch_is_rejected_before_deserialization(self):
        self.model.write_bytes(self.model.read_bytes() + b"changed")
        with patch("src.modeling.sentiment_holdout.joblib.load") as loader:
            with self.assertRaisesRegex(ValueError, "mã kiểm tra"):
                self.run_test()
            loader.assert_not_called()

    def test_annotation_updates_only_reserved_row_and_never_training(self):
        before = self.training.read_bytes()
        updated = update_reserved_test_label(self.test, platform="tiki", review_id="h1", sentiment="Hỗn hợp")
        self.assertEqual(annotation_progress(updated), {"total": 3, "labelled": 1, "pending": 2, "excluded": 0})
        update_reserved_test_label(self.test, platform="tiki", review_id="h2", sentiment=None, excluded=True)
        self.assertEqual(annotation_progress(load_reserved_test(self.test))["excluded"], 1)
        with self.assertRaisesRegex(ValueError, "Không tìm thấy"):
            update_reserved_test_label(self.test, platform="tiki", review_id="unknown", sentiment="Tích cực")
        self.assertEqual(before, self.training.read_bytes())


class ReservationTests(unittest.TestCase):
    def test_reservation_is_reproducible_disjoint_and_hides_stars_and_labels(self):
        reviews = pd.DataFrame([
            {"platform": "tiki", "product_id": str(product), "product_name": f"Product {product}",
             "review_id": f"{product}-{rating}", "rating": rating,
             "comment_text_raw": f"Nội dung riêng {product} sao {rating}",
             "comment_text_segmented": f"nội_dung riêng {product} sao {rating}",
             "is_valid_for_text_analysis": True}
            for product in range(4) for rating in (1, 3, 5)
        ])
        training = reviews.iloc[[0]].copy()
        reference = reviews.iloc[[3]].copy()
        chosen = reserve_reviews(reviews, training, reference, count=6)
        pd.testing.assert_frame_equal(chosen, reserve_reviews(reviews, training, reference, count=6))
        self.assertEqual(len(chosen), 6)
        self.assertNotIn("0", chosen["product_id"].values)
        self.assertNotIn("1-1", chosen["review_id"].values)
        self.assertNotIn("rating", chosen)
        self.assertTrue(chosen["sentiment_manual"].eq("").all())
        self.assertFalse(blocked_holdout_rows(chosen, training).any())


if __name__ == "__main__":
    unittest.main()
