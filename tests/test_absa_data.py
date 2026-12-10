import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.modeling.absa_data import (
    ABSA_COLUMNS, ASPECTS, GUIDELINE_VERSION, apply_review_mask, load_absa_csv,
    validate_disjoint, dataset_from_frame,
)


def row(review="r1", product="p1", text="Chưa dùng nhưng giao nhanh."):
    result = {c: "" for c in ABSA_COLUMNS}
    result.update(platform="tiki", product_id=product, review_id=review, text=text,
                  absa_complete="true", absa_annotation_status="completed",
                  absa_guideline_version=GUIDELINE_VERSION)
    for a in ASPECTS:
        result[f"absa_{a}_status"] = "not_present"
    return result


class AbsaDataTests(unittest.TestCase):
    def test_sql_snapshot_is_independent_of_source_frame_and_index(self):
        frame = pd.DataFrame([row()], index=[17])
        source = frame.copy(deep=True)
        dataset = dataset_from_frame(frame, source_path="sql:train", source_sha256="snapshot")
        self.assertEqual(dataset.source_path, "sql:train")
        self.assertEqual(dataset.source_sha256, "snapshot")
        self.assertEqual(dataset.frame.index.tolist(), [0])
        dataset.frame.loc[0, "text"] = "Changed snapshot"
        pd.testing.assert_frame_equal(frame, source)

    def load_rows(self, rows):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "labels.csv"
        pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")
        return load_absa_csv(path)

    def test_partial_labels_mask_only_unknown_and_keep_known_empty(self):
        record = row()
        record.update(aspect_sentiment="delivery=positive", absa_complete="false",
                      absa_annotation_status="needs_review", absa_quality_status="needs_review",
                      absa_delivery_status="confirmed", absa_delivery_sentiment="positive",
                      absa_delivery_evidence_positive="giao nhanh")
        dataset = self.load_rows([record])
        self.assertFalse(dataset.presence_mask[0, 0])
        self.assertFalse(dataset.sentiment_mask[0, 0])
        self.assertTrue(dataset.presence_mask[0, 1])
        self.assertEqual(dataset.presence_y[0, 1], 0)
        self.assertFalse(dataset.sentiment_mask[0, 1])
        self.assertTrue(dataset.sentiment_mask[0, 5])
        self.assertEqual(dataset.presence_y[0, 5], 1)

    def test_completed_empty_is_not_unresolved(self):
        dataset = self.load_rows([row(text="Hài lòng!")])
        self.assertTrue(dataset.complete[0])
        self.assertTrue(dataset.presence_mask.all())
        self.assertEqual(dataset.presence_y.sum(), 0)
        self.assertEqual(dataset.summary["completed_empty_pair_set_rows"], 1)

    def test_exact_evidence_rejects_paraphrase_and_lost_negation(self):
        record = row(text="Máy không chạy.")
        record.update(aspect_sentiment="quality=negative", absa_quality_status="confirmed",
                      absa_quality_sentiment="negative", absa_quality_evidence_negative="Máy bị lỗi")
        with self.assertRaisesRegex(ValueError, "evidence"):
            self.load_rows([record])

    def test_source_edits_fail_even_if_labels_valid(self):
        with tempfile.TemporaryDirectory() as directory:
            path, original = Path(directory) / "new.csv", Path(directory) / "original.csv"
            pd.DataFrame([row()]).to_csv(original, index=False, encoding="utf-8-sig")
            pd.DataFrame([row(text="Đã sửa nguồn")]).to_csv(path, index=False, encoding="utf-8-sig")
            with self.assertRaisesRegex(ValueError, "cột nguồn"):
                load_absa_csv(path, original_path=original)

    def test_same_product_different_review_is_blocked_from_holdout(self):
        train = self.load_rows([row("a", "same", "Hài lòng!")])
        test = self.load_rows([row("b", "same", "Chưa dùng.")])
        with self.assertRaisesRegex(ValueError, "giao nhau"):
            validate_disjoint(train, test)

    def test_review_mask_preserves_source_and_confirmed_other_aspect(self):
        record = row(text="Sách đẹp, giao nhanh.")
        record.update(aspect_sentiment="design=positive; delivery=positive", absa_design_status="confirmed",
                      absa_design_sentiment="positive", absa_design_evidence_positive="Sách đẹp",
                      absa_delivery_status="confirmed", absa_delivery_sentiment="positive",
                      absa_delivery_evidence_positive="giao nhanh")
        original = self.load_rows([record])
        masked, report = apply_review_mask(original, {"r1": ("design",)})
        self.assertTrue(original.complete[0])
        self.assertFalse(masked.complete[0])
        self.assertFalse(masked.sentiment_mask[0, 2])
        self.assertTrue(masked.sentiment_mask[0, 5])
        pd.testing.assert_frame_equal(original.frame, masked.frame)
        self.assertFalse(report["source_labels_changed"])


if __name__ == "__main__":
    unittest.main()
