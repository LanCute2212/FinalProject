"""Exercise human annotation and prediction as separate actions in Streamlit."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest
import json
from src.sentiment_schema import SCHEMA_ID, LABELS


class SentimentWorkflowUiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.test_path = self.root / "test.csv"
        pd.DataFrame([
            {"platform": "tiki", "product_id": "test", "review_id": f"r{i}",
             "text": text, "text_model": text, "sentiment_manual": "", "sentiment_source": "",
             "annotation_status": "pending", "labelled_at": ""}
            for i, text in enumerate(["Hàng giao chậm", "Chưa mở hộp", "Dùng rất tốt"])
        ]).to_csv(self.test_path, index=False, encoding="utf-8-sig")
        (self.root / "model.joblib").write_bytes(b"fixture")
        (self.root / "model.json").write_text(json.dumps({"label_schema": SCHEMA_ID, "classes": list(LABELS)}))
        self.script = f'''
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import streamlit as st
from ui.sentiment_workflow import render_independent_test
root = Path({str(self.root)!r})
def predict(*args, **kwargs):
    st.session_state.predict_calls = st.session_state.get("predict_calls", 0) + 1
    frame = pd.read_csv(root / "test.csv").assign(sentiment_predicted=["negative", "mixed", "positive"])
    return {{"scored": False, "predicted_samples": 3}}, frame
with patch("ui.sentiment_workflow.predict_holdout", side_effect=predict):
    render_independent_test(training_path=root / "train.csv", test_path=root / "test.csv",
        processed_path=root / "processed.csv", reference_path=root / "reference.csv",
        model_path=root / "model.joblib", metadata_path=root / "model.json", output_dir=root / "results")
'''

    def test_unlabelled_test_can_predict_but_cannot_score_and_keeps_gold_blank(self):
        app = AppTest.from_string(self.script, default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.button(key="predict_holdout").disabled)
        self.assertTrue(app.button(key="score_holdout").disabled)
        before = self.test_path.read_bytes()
        app.button(key="predict_holdout").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.predict_calls, 1)
        self.assertTrue((self.root / "results/predictions.csv").exists())
        self.assertEqual(before, self.test_path.read_bytes())

    def test_annotation_form_shows_text_without_machine_labels_and_saves_separately(self):
        app = AppTest.from_string(self.script, default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.text[0].value, "Hàng giao chậm")
        sentiment = next(item for item in app.selectbox if item.label == "Nhãn chuẩn kiểm thử")
        sentiment.select("Tiêu cực")
        next(item for item in app.button if item.label == "Lưu nhãn kiểm thử").click().run()
        self.assertFalse(app.exception)
        frame = pd.read_csv(self.test_path, keep_default_na=False)
        self.assertEqual(frame.loc[0, "sentiment_manual"], "Tiêu cực")
        self.assertEqual(frame.loc[0, "sentiment_source"], "manual")
        self.assertEqual(frame.loc[1, "sentiment_manual"], "")
        self.assertEqual(app.text[0].value, "Chưa mở hộp")
        self.assertFalse((self.root / "train.csv").exists())

    def test_missing_model_disables_prediction(self):
        (self.root / "model.joblib").unlink()
        app = AppTest.from_string(self.script, default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertTrue(app.button(key="predict_holdout").disabled)


if __name__ == "__main__":
    unittest.main()
