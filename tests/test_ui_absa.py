"""Dashboard pair counts, original text and model selection remain independent."""
import unittest
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from ui.trained_absa import aspect_prediction_display, aspect_sentiment_counts, attach_absa_predictions


def predicted_frame():
    return pd.DataFrame([
        {"review_id": "1", "comment_text_raw": "Sách hay nhưng đóng gói kém", "absa_prediction_status": "predicted",
         "pred_quality_sentiment": "positive", "pred_packaging_sentiment": "negative", "absa_model_sha256": "fixture"},
        {"review_id": "2", "comment_text_raw": "Giấy đẹp nhưng có trang lem", "absa_prediction_status": "predicted",
         "pred_quality_sentiment": "mixed", "absa_model_sha256": "fixture"},
        {"review_id": "3", "comment_text_raw": "Tạm được", "absa_prediction_status": "predicted",
         "absa_model_sha256": "fixture"},
        {"review_id": "4", "comment_text_raw": "Outside vocabulary", "absa_prediction_status": "no_vocabulary",
         "pred_quality_sentiment": "negative", "absa_model_sha256": "fixture"},
    ]).fillna("")


class TrainedAbsaUiTests(unittest.TestCase):
    def test_counts_are_aspect_sentiment_pairs_not_review_overall(self):
        frame = predicted_frame().assign(sentiment_predicted="negative")
        counts = aspect_sentiment_counts(frame)
        self.assertEqual(counts.loc["quality", "positive"], 1)
        self.assertEqual(counts.loc["quality", "mixed"], 1)
        self.assertEqual(counts.loc["quality", "negative"], 0)
        self.assertEqual(counts.loc["packaging", "negative"], 1)
        self.assertEqual(counts.to_numpy().sum(), 3)
        self.assertEqual(len(counts), 7)

    def test_display_distinguishes_empty_pair_set_and_unavailable(self):
        frame = predicted_frame()
        self.assertIn("Chất lượng: Tích cực", aspect_prediction_display(frame.iloc[0]))
        self.assertIn("Đóng gói: Tiêu cực", aspect_prediction_display(frame.iloc[0]))
        self.assertIn("Chưa phát hiện", aspect_prediction_display(frame.iloc[2]))
        self.assertIn("chưa từng gặp", aspect_prediction_display(frame.iloc[3]))
        self.assertIn("Chưa bật mô hình", aspect_prediction_display({"absa_prediction_status": "unavailable"}))

    def test_attach_excludes_gold_and_keeps_duplicate_source_indices(self):
        source = predicted_frame().iloc[:2].drop(columns=["absa_prediction_status", "absa_model_sha256"])
        source.index = [7, 7]
        source["aspect_sentiment"] = "quality=negative"
        source["rating"] = 1
        before = source.copy(deep=True)
        bundle = {"model_sha256": "fixture", "run_id": "fixture", "report": {}}

        def fake_predict(inputs, digest, _bundle):
            self.assertNotIn("rating", inputs)
            self.assertNotIn("aspect_sentiment", inputs)
            self.assertNotIn("pred_quality_sentiment", inputs)
            self.assertEqual(inputs["comment_text_raw"].tolist(), source["comment_text_raw"].tolist())
            return predicted_frame().iloc[:2].drop(columns=["review_id", "comment_text_raw"])

        with patch("ui.trained_absa.shared_absa_bundle", return_value=bundle), patch(
            "ui.trained_absa._predict_inputs", side_effect=fake_predict
        ):
            result = attach_absa_predictions(source)
        self.assertEqual(result.index.tolist(), [7, 7])
        self.assertEqual(result["pred_quality_sentiment"].tolist(), ["positive", "mixed"])
        self.assertEqual(result["aspect_sentiment"].tolist(), source["aspect_sentiment"].tolist())
        pd.testing.assert_frame_equal(source, before)

    def test_render_chart_and_review_filters_show_same_pairs(self):
        records = predicted_frame().to_dict("records")
        script = f'''
import pandas as pd
from ui.trained_absa import render_aspect_sentiments
render_aspect_sentiments(pd.DataFrame({records!r}), key="test_absa")
'''
        app = AppTest.from_string(script, default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.get("plotly_chart")), 1)
        app.selectbox(key="test_absa_aspect").select("quality")
        app.selectbox(key="test_absa_sentiment").select("mixed").run()
        self.assertFalse(app.exception)
        review_table = app.dataframe[-1].value
        self.assertEqual(len(review_table), 1)
        self.assertEqual(review_table.iloc[0]["Mã đánh giá"], "2")
        self.assertEqual(review_table.iloc[0]["Cảm xúc dự đoán"], "Hỗn hợp")


if __name__ == "__main__":
    unittest.main()
