import hashlib
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.modeling.ai_assisted_training import load_ai_assisted_training_data
from src.sentiment_schema import SCHEMA_ID


class AiAssistedTrainingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.labels = self.root / "ai_labels.csv"
        self.holdout = self.root / "test.csv"
        self.train = pd.DataFrame([
            {
                "platform": "tiki", "product_id": "train-product", "review_id": f"train-{i}",
                "comment_text_raw": text, "text_model": text.replace(" ", "_"),
                "sentiment": sentiment, "sentiment_manual": sentiment,
                "sentiment_ai_draft": sentiment, "sentiment_source": "manual_spot_checked",
                "label_schema": SCHEMA_ID, "annotation_status": "draft_labeled",
                "candidate_status": "approved_gold_candidate", "human_review_status": "approved",
                "split": "validation_pool" if i == 2 else "train_pool",
            }
            for i, (text, sentiment) in enumerate([
                ("hang tot", "positive"), ("hang hong", "negative"), ("tot nhung dat", "mixed"),
            ])
        ])
        self.test = pd.DataFrame([{
            "platform": "tiki", "product_id": "reserved-product", "review_id": "test-1",
            "comment_text_raw": "chua dung", "text_model": "chua_dung",
            "sentiment_manual": "", "annotation_status": "pending",
        }])
        self._write()

    def _write(self):
        self.train.to_csv(self.labels, index=False, encoding="utf-8-sig")
        self.test.to_csv(self.holdout, index=False, encoding="utf-8-sig")

    def test_preserves_provenance_and_never_modifies_files(self):
        before = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (self.labels, self.holdout)}
        data, issues, summary = load_ai_assisted_training_data(self.labels, holdout_path=self.holdout)
        self.assertEqual(data["sentiment_source"].tolist(), ["manual_spot_checked"] * 3)
        self.assertEqual(data["annotation_status"].tolist(), ["draft_labeled"] * 3)
        self.assertEqual(data["sentiment_manual"].tolist(), self.train["sentiment_manual"].tolist())
        self.assertEqual(data["text"].tolist(), self.train["text_model"].tolist())
        self.assertEqual(set(data["label"]), {"negative", "mixed", "positive"})
        self.assertTrue(issues.empty)
        self.assertEqual(summary["label_source"], "ai_assisted")
        self.assertEqual(summary["validation_pool_used_for_training"], 1)
        self.assertEqual(summary["manual_review_scope"], "not_independently_verified")
        self.assertFalse(summary["reserved_test_labels_used"])
        self.assertFalse(summary["independent_test_available"])
        for p, digest in before.items():
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), digest)

    def test_rejects_invalid_labels_provenance_statuses_and_schema(self):
        cases = [
            ("sentiment", ""), ("sentiment", "neutral"),
            ("sentiment_source", "manual"), ("sentiment_source", "unknown"),
            ("annotation_status", "needs_review"), ("annotation_status", "excluded"),
            ("annotation_status", "pending"), ("candidate_status", "blocked"),
            ("label_schema", "old-neutral-schema"), ("split", "test_reserved"),
            ("comment_text_raw", ""), ("text_model", ""), ("platform", "mock_shopee_crawler"),
        ]
        original = self.train.copy()
        for column, value in cases:
            with self.subTest(column=column, value=value):
                self.train = original.copy()
                self.train.loc[0, column] = value
                self._write()
                with self.assertRaises(ValueError):
                    load_ai_assisted_training_data(self.labels, holdout_path=self.holdout)

    def test_rejects_product_review_and_text_exposure_to_reserved_test(self):
        for column, value in [
            ("product_id", "train-product"), ("review_id", "train-0"),
            ("comment_text_raw", "HANG   TOT"), ("text_model", "tot_nhung_dat"),
        ]:
            with self.subTest(column=column):
                test = self.test.copy()
                test.loc[0, column] = value
                test.to_csv(self.holdout, index=False, encoding="utf-8-sig")
                with self.assertRaisesRegex(ValueError, "overlaps reserved test"):
                    load_ai_assisted_training_data(self.labels, holdout_path=self.holdout)

    def test_rejects_duplicate_ids_and_equivalent_text_even_with_different_labels(self):
        original = self.train.copy()
        for column, value in [
            ("review_id", "train-0"), ("comment_text_raw", "HANG   TOT"),
            ("text_model", "hang_tot"),
        ]:
            with self.subTest(column=column):
                self.train = original.copy()
                self.train.loc[1, column] = value
                self._write()
                with self.assertRaisesRegex(ValueError, "duplicate/conflicting"):
                    load_ai_assisted_training_data(self.labels, holdout_path=self.holdout)

    def test_holdout_targets_do_not_affect_training_or_identity_fingerprint(self):
        data_before, _, summary_before = load_ai_assisted_training_data(self.labels, holdout_path=self.holdout)
        self.test["sentiment_manual"] = "not-a-valid-label"
        self.test["annotation_status"] = "excluded"
        self.test["sentiment_ai_draft"] = "negative"
        self.test["explanation"] = "untrusted target-related text"
        self.test.to_csv(self.holdout, index=False, encoding="utf-8-sig")
        data_after, _, summary_after = load_ai_assisted_training_data(self.labels, holdout_path=self.holdout)
        pd.testing.assert_frame_equal(data_before, data_after)
        self.assertEqual(summary_before["training_dataset_fingerprint"], summary_after["training_dataset_fingerprint"])
        self.assertEqual(summary_before["reserved_test_identity_fingerprint"], summary_after["reserved_test_identity_fingerprint"])
        self.assertNotEqual(summary_before["reserved_test_file_sha256"], summary_after["reserved_test_file_sha256"])

    def test_requires_reserved_test_file_with_real_identities(self):
        with self.assertRaises(FileNotFoundError):
            load_ai_assisted_training_data(self.labels, holdout_path=self.root / "missing.csv")
        self.test.loc[0, "review_id"] = ""
        self.test.to_csv(self.holdout, index=False, encoding="utf-8-sig")
        with self.assertRaisesRegex(ValueError, "review_id must not be empty"):
            load_ai_assisted_training_data(self.labels, holdout_path=self.holdout)


if __name__ == "__main__":
    unittest.main()
