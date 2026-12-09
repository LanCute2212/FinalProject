"""Check that dashboard labels and model readiness match the underlying source."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from src.sentiment_schema import SCHEMA_ID, LABELS
from app import predict_validated_sentiment
from ui.charts import chart_sentiment_distribution, chart_sentiment_trend


class ModelReadinessTests(unittest.TestCase):
    def test_unapproved_or_invalid_metadata_never_loads_model(self):
        cases = [None, "broken JSON", "[]", "{}"] + [
            json.dumps({"deployment_ready": value})
            for value in (False, "true", 1, None)
        ]
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "model.joblib"
            metadata = Path(directory) / "metadata.json"
            model.touch()
            for content in cases:
                with self.subTest(metadata=content):
                    if content is None:
                        metadata.unlink(missing_ok=True)
                    else:
                        metadata.write_text(content, encoding="utf-8")
                    with patch("app.joblib.load") as loader, patch("app.logger.exception"):
                        label, _ = predict_validated_sentiment("nhận xét", model, metadata)
                    self.assertIsNone(label)
                    loader.assert_not_called()

    def test_ready_model_returns_vietnamese_class(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "model.joblib"
            metadata = Path(directory) / "metadata.json"
            model.touch()
            metadata.write_text(json.dumps({"deployment_ready": True, "label_schema": SCHEMA_ID, "classes": list(LABELS)}), encoding="utf-8")
            for prediction, expected in (
                ("negative", "Tiêu cực"), ("mixed", "Hỗn hợp"), ("positive", "Tích cực")
            ):
                with self.subTest(prediction=prediction):
                    estimator = Mock()
                    estimator.predict.return_value = [prediction]
                    with patch("app.joblib.load", return_value=estimator):
                        result = predict_validated_sentiment("nhận xét", model, metadata)
                    self.assertEqual(result, (expected, "Sẵn sàng"))
                    estimator.predict.assert_called_once_with(["nhận xét"])

    def test_failed_model_is_not_presented_as_neutral(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "model.joblib"
            metadata = Path(directory) / "metadata.json"
            model.touch()
            metadata.write_text(json.dumps({"deployment_ready": True, "label_schema": SCHEMA_ID, "classes": list(LABELS)}), encoding="utf-8")
            estimator = Mock()
            estimator.predict.return_value = ["unknown"]
            for load_options in ({"side_effect": OSError("unavailable")}, {"return_value": estimator}):
                with self.subTest(load_options=load_options):
                    with patch("app.joblib.load", **load_options), patch("app.logger.exception"):
                        label, status = predict_validated_sentiment("nhận xét", model, metadata)
                    self.assertIsNone(label)
                    self.assertEqual(status, "Chưa có kết quả")


class ChartSourceLabelsTests(unittest.TestCase):
    def test_distribution_distinguishes_ratings_from_text_sentiment(self):
        frame = pd.DataFrame({"Số lượng đánh giá": [12, 3, 5]}, index=["Tích cực", "Tiêu cực", "Trung tính"])
        ratings = chart_sentiment_distribution(frame, rating_groups=True).data[0]
        self.assertEqual(list(ratings.x), ["1–2 sao", "3 sao", "4–5 sao"])
        self.assertEqual(list(ratings.y), [3, 5, 12])
        sentiment = chart_sentiment_distribution(frame.rename(index={"Trung tính": "Hỗn hợp"})).data[0]
        self.assertEqual(list(sentiment.x), ["Tiêu cực", "Hỗn hợp", "Tích cực"])

    def test_trend_labels_preserve_values_even_with_missing_group(self):
        frame = pd.DataFrame({"Tích cực": [12, 15], "Tiêu cực": [3, 4]}, index=["2026-01", "2026-02"])
        ratings = chart_sentiment_trend(frame, rating_groups=True)
        self.assertEqual([trace.name for trace in ratings.data], ["1–2 sao", "4–5 sao"])
        self.assertEqual(list(ratings.data[0].y), [3, 4])
        self.assertIn("1–2 sao", ratings.data[0].hovertemplate)
        sentiment = chart_sentiment_trend(frame)
        self.assertEqual([trace.name for trace in sentiment.data], ["Tiêu cực", "Tích cực"])


if __name__ == "__main__":
    unittest.main()
