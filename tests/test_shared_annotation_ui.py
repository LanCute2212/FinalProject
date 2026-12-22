"""Two editor sessions must not silently replace a teammate's saved labels."""

import unittest
from streamlit.testing.v1 import AppTest


SCRIPT = '''
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app
from src.storage.annotation_store import AnnotationConflictError

base = {"platform":"tiki", "product_id":"p1", "review_id":"r1", "product_name":"Sản phẩm",
        "comment_text_raw":"Giao hàng nhanh", "comment_text":"Giao hàng nhanh", "rating":5,
        "is_valid_for_analysis":True}
st.session_state.setdefault("server_version", 1)
st.session_state.setdefault("server_label", "Tích cực")
class Repository:
    def __init__(self, *args): pass
    def load_bundle(self):
        row = {**base, "text":base["comment_text_raw"], "text_model":base["comment_text_raw"],
               "sentiment_manual":st.session_state.server_label, "sentiment_source":"manual",
               "aspects_manual":"", "_annotation_key":"key", "_annotation_version":st.session_state.server_version}
        return {"train":pd.DataFrame([row]), "test":pd.DataFrame()}
    def save_training(self, record, expected_version):
        if expected_version != st.session_state.server_version:
            raise AnnotationConflictError("Nhãn đã được người khác cập nhật")
        st.session_state.server_version += 1
        st.session_state.server_label = record["sentiment_manual"]
        st.session_state.saved_record = record
class Pipeline:
    def process_single_text(self, text): return {"comment_text_segmented":text}
with patch.object(app, "SharedAnnotations", Repository), patch.object(app, "PreprocessingPipeline", Pipeline):
    app.render_research_labeling(pd.DataFrame([base]), {})
'''


class SharedAnnotationUiTests(unittest.TestCase):
    def open_editor(self):
        app = AppTest.from_string(SCRIPT, default_timeout=20).run()
        app.checkbox(key="show_labeled_manual_reviews").check().run()
        self.assertFalse(app.exception)
        return app

    def test_stale_form_keeps_draft_and_does_not_overwrite_remote_label(self):
        app = self.open_editor()
        app.session_state["server_version"] = 2
        app.session_state["server_label"] = "Hỗn hợp"
        next(item for item in app.selectbox if item.label == "Cảm xúc trong nội dung:").select("Tiêu cực")
        next(item for item in app.button if item.label == "Cập nhật nhãn").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.server_label, "Hỗn hợp")
        self.assertEqual(app.session_state.server_version, 2)
        self.assertTrue(any("người khác" in item.value for item in app.error))
        self.assertEqual(next(item for item in app.selectbox if item.label == "Cảm xúc trong nội dung:").value, "Tiêu cực")
        app.button(key="reload_training_annotation").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(next(item for item in app.selectbox if item.label == "Cảm xúc trong nội dung:").value, "Hỗn hợp")

    def test_successful_save_is_visible_on_next_render(self):
        app = self.open_editor()
        next(item for item in app.selectbox if item.label == "Cảm xúc trong nội dung:").select("Tiêu cực")
        next(item for item in app.button if item.label == "Cập nhật nhãn").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.server_label, "Tiêu cực")
        self.assertEqual(app.session_state.server_version, 2)

    def test_aspect_choices_are_saved_with_their_sentiment(self):
        app = self.open_editor()
        next(item for item in app.selectbox if item.label == "Giao hàng").select("positive")
        next(item for item in app.button if item.label == "Cập nhật nhãn").click().run()
        self.assertFalse(app.exception)
        saved = app.session_state.saved_record
        self.assertEqual((saved["aspect_sentiment"], saved["aspects_manual"]), ("delivery=positive", "delivery"))
        self.assertEqual(saved["absa_delivery_evidence_positive"], "Giao hàng nhanh")

    def test_overall_only_label_creates_no_aspect_label(self):
        app = self.open_editor()
        next(item for item in app.selectbox if item.label == "Cảm xúc trong nội dung:").select("Tiêu cực")
        next(item for item in app.button if item.label == "Cập nhật nhãn").click().run()
        self.assertNotIn("absa_guideline_version", app.session_state.saved_record)

    def test_progress_separates_unlabelled_reviews_from_labels_to_check(self):
        app = AppTest.from_string(SCRIPT, default_timeout=20).run()
        self.assertTrue(any("Đã gán **1** trên 1" in item.value and "**0** nhận xét chưa ai gán" in item.value
                            for item in app.caption), [item.value for item in app.caption])


TEST_SCRIPT = '''
from pathlib import Path
import pandas as pd
import streamlit as st
from ui.sentiment_workflow import render_independent_test
from src.storage.annotation_store import AnnotationConflictError
st.session_state.setdefault("server_version", 1)
st.session_state.setdefault("server_label", "")
class Repository:
    def load_bundle(self):
        return {"test":pd.DataFrame([{"platform":"tiki", "product_id":"p2", "review_id":"test1",
            "text":"Nhận xét cần đọc", "text_model":"nhận xét cần đọc",
            "sentiment_manual":st.session_state.server_label,
            "sentiment_source":"manual" if st.session_state.server_label else "",
            "annotation_status":"labelled" if st.session_state.server_label else "pending",
            "_annotation_key":"test-key", "_annotation_version":st.session_state.server_version}])}
    def save_test(self, row, sentiment, **kwargs):
        if kwargs["expected_version"] != st.session_state.server_version:
            raise AnnotationConflictError("Nhãn đã được người khác cập nhật")
        st.session_state.server_version += 1
        st.session_state.server_label = sentiment
root=Path("not-in-use")
render_independent_test(training_path=root/"train.csv", test_path=root/"test.csv",
    processed_path=root/"processed.csv", reference_path=root/"reference.csv",
    model_path=root/"model.joblib", metadata_path=root/"model.json", output_dir=root,
    repository=Repository())
'''


class SharedTestAnnotationUiTests(unittest.TestCase):
    def test_remote_annotation_keeps_open_review_and_requires_reload_before_save(self):
        app = AppTest.from_string(TEST_SCRIPT, default_timeout=20).run()
        self.assertFalse(app.exception)
        app.session_state["server_version"] = 2
        app.session_state["server_label"] = "Hỗn hợp"
        next(item for item in app.selectbox if item.label == "Nhãn chuẩn kiểm thử").select("Tiêu cực")
        next(item for item in app.button if item.label == "Lưu nhãn kiểm thử").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.server_label, "Hỗn hợp")
        self.assertTrue(app.error)
        self.assertEqual(next(item for item in app.selectbox if item.label == "Nhãn chuẩn kiểm thử").value, "Tiêu cực")
        app.button(key="reload_test_annotation").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(next(item for item in app.selectbox if item.label == "Nhãn chuẩn kiểm thử").value, "Hỗn hợp")


if __name__ == "__main__":
    unittest.main()
