"""Exercise human annotation and prediction as separate actions in Streamlit."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest
import json
import hashlib
from src.sentiment_schema import SCHEMA_ID, LABELS
from ui.sentiment_workflow import _saved_result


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

    def test_ai_assisted_experiment_uses_its_predictor_and_identifies_training_source(self):
        (self.root / "model.json").write_text(json.dumps({
            "label_schema": SCHEMA_ID, "classes": list(LABELS),
            "label_source": "ai_assisted", "training_samples": 4237,
        }))
        script = self.script.replace('patch("ui.sentiment_workflow.predict_holdout"',
                                     'patch("ui.sentiment_workflow.predict_experimental_holdout"')
        app = AppTest.from_string(script, default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertTrue(any("AI" in item.value and "4.237" in item.value for item in app.caption))
        app.button(key="predict_holdout").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.predict_calls, 1)
        self.assertTrue((self.root / "results/test_snapshot.csv").exists())

    def test_authorized_assistant_decisions_are_complete_and_show_their_source(self):
        rows = pd.read_csv(self.test_path, keep_default_na=False)
        rows["sentiment_manual"] = ["Tiêu cực", "Hỗn hợp", "Tích cực"]
        rows["sentiment_source"] = ["manual", "assistant_adjudicated", "manual"]
        rows["annotation_status"] = "labelled"
        rows["label_schema"] = SCHEMA_ID
        rows["adjudication_user_authorized"] = [False, True, False]
        rows.to_csv(self.test_path, index=False, encoding="utf-8-sig")
        app = AppTest.from_string(self.script, default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.button(key="score_holdout").disabled)
        self.assertTrue(any("2 nhãn do người gán" in item.value and "1 nhãn do trợ lý" in item.value for item in app.caption))
        self.assertTrue(any("toàn bộ" in item.value for item in app.success))
        self.assertFalse(any(item.label == "Chọn nhận xét kiểm thử" for item in app.selectbox))
        rows.loc[1, "adjudication_user_authorized"] = False
        rows.to_csv(self.test_path, index=False, encoding="utf-8-sig")
        app.run()
        self.assertTrue(app.button(key="score_holdout").disabled)
        self.assertTrue(any(item.label == "Chọn nhận xét kiểm thử" for item in app.selectbox))

    def test_saved_predictions_disappear_after_gold_labels_or_model_change(self):
        output = self.root / "results"
        output.mkdir()
        snapshot = output / "test_snapshot.csv"
        snapshot.write_bytes(self.test_path.read_bytes())
        model, metadata_path = self.root / "model.joblib", self.root / "model.json"
        metadata = {"model_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
                    "training_dataset_fingerprint": "frozen-training"}
        metadata_path.write_text(json.dumps(metadata))
        report = {"scored": False, "label_schema": SCHEMA_ID,
                  "model_sha256": metadata["model_sha256"],
                  "metadata_sha256": hashlib.sha256(metadata_path.read_bytes()).hexdigest(),
                  "training_dataset_fingerprint": "frozen-training",
                  "test_snapshot_sha256": hashlib.sha256(snapshot.read_bytes()).hexdigest()}
        (output / "predictions_report.json").write_text(json.dumps(report))
        reserved = pd.read_csv(self.test_path, dtype=str, keep_default_na=False)
        reserved.assign(sentiment_predicted="negative").to_csv(output / "predictions.csv", index=False)
        self.assertIsNotNone(_saved_result(output, reserved, model, metadata_path, metadata))
        changed = reserved.copy()
        changed.loc[0, "sentiment_manual"] = "Tiêu cực"
        self.assertIsNone(_saved_result(output, changed, model, metadata_path, metadata))
        changed = reserved.copy()
        changed["adjudication_user_authorized"] = True
        self.assertIsNone(_saved_result(output, changed, model, metadata_path, metadata))
        model.write_bytes(b"different-model")
        self.assertIsNone(_saved_result(output, reserved, model, metadata_path, metadata))


if __name__ == "__main__":
    unittest.main()
