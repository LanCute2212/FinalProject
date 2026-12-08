import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.modeling.sentiment_evaluation import load_audited_training_data


class TrainingLabelSnapshotTests(unittest.TestCase):
    def test_database_snapshot_takes_precedence_over_stale_csv(self):
        stale = pd.DataFrame([{
            "review_id": "old", "platform": "tiki", "text": "Nội dung cũ",
            "sentiment_manual": "Tiêu cực", "sentiment_source": "manual",
        }])
        shared = pd.DataFrame([
            {"review_id": "new-a", "platform": "tiki", "text": "Hàng đẹp, giao nhanh",
             "text_model": "hàng đẹp giao nhanh", "sentiment_manual": "Tích cực", "sentiment_source": "manual", "revision": 1},
            {"review_id": "new-b", "platform": "tiki", "text": "Hàng hỏng, không dùng được",
             "text_model": "hàng hỏng không dùng được", "sentiment_manual": "Tiêu cực", "sentiment_source": "manual", "revision": 2},
        ])
        before = shared.copy(deep=True)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manual_labels.csv"
            stale.to_csv(path, index=False)
            data, _, summary = load_audited_training_data(
                path, labels_frame=shared, labels_source="SQL Server / dbo.manual_labels",
            )
            self.assertEqual(set(data.review_id), {"new-a", "new-b"})
            self.assertEqual(summary["manual_label_rows"], 2)
            self.assertEqual(summary["training_samples"], 2)
            self.assertEqual(summary["source_labels"], "SQL Server / dbo.manual_labels")
            self.assertEqual(pd.read_csv(path).review_id.tolist(), ["old"])
        pd.testing.assert_frame_equal(shared, before)

    def test_external_label_changes_update_training_fingerprint(self):
        frame = pd.DataFrame([{
            "review_id": "a", "platform": "tiki", "text": "Giao hàng nhanh",
            "sentiment_manual": "Tích cực", "sentiment_source": "manual",
        }])
        _, _, first = load_audited_training_data(labels_frame=frame)
        changed = frame.copy()
        changed.loc[0, "sentiment_manual"] = "Trung tính"
        _, _, second = load_audited_training_data(labels_frame=changed)
        self.assertNotEqual(first["training_dataset_fingerprint"], second["training_dataset_fingerprint"])

    def test_database_annotations_still_pass_existing_audit(self):
        frame = pd.DataFrame([
            {"review_id": "a", "platform": "tiki", "text": "Hài lòng với sản phẩm",
             "sentiment_manual": "Tích cực", "sentiment_source": "manual"},
            {"review_id": "b", "platform": "tiki", "text": "hài lòng với sản phẩm",
             "sentiment_manual": "Tích cực", "sentiment_source": "manual"},
            {"review_id": "c", "platform": "tiki", "text": "Nhãn do mô hình tạo",
             "sentiment_manual": "Tiêu cực", "sentiment_source": "ai"},
        ])
        data, issues, summary = load_audited_training_data(labels_frame=frame)
        self.assertEqual(len(data), 1)
        self.assertEqual(summary["manual_label_rows"], 3)
        self.assertGreater(len(issues), 0)


if __name__ == "__main__":
    unittest.main()
