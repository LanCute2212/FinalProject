"""Choosing the overall-sentiment model; storage and scoring stay in memory."""
import unittest

from streamlit.testing.v1 import AppTest

SCRIPT = r'''
from pathlib import Path
from unittest.mock import patch
import streamlit as st
import ui.sentiment_models as page

def manifest(code, accuracy):
    return {"model_sha256": code, "test_accuracy": accuracy, "test_macro_f1": 0.7,
            "train_rows": 4237, "scored_test_rows": 283}

if "bundles" not in st.session_state:
    st.session_state.bundles = [
        {"bundle_id": "a" * 64, "manifest": manifest("model-a", 0.784), "active": True, "published_at": "2026-12-10 08:29:40"},
        {"bundle_id": "b" * 64, "manifest": manifest("model-b", 0.75), "active": False, "published_at": "2026-12-01 08:00:00"},
    ]
    st.session_state.writes = []

class Store:
    def __enter__(self):
        if st.session_state.get("broken"):
            raise RuntimeError("[Microsoft][ODBC Driver 17] private host")
        return self
    def __exit__(self, *args): pass
    def list_bundles(self): return st.session_state.bundles
    def activate_bundle(self, name):
        st.session_state.writes = [*st.session_state.writes, ("activate", name[:1])]
        st.session_state.bundles = [{**b, "active": b["bundle_id"] == name} for b in st.session_state.bundles]
    def publish(self, files, value):
        st.session_state.writes = [*st.session_state.writes, ("publish", value["runtime_enabled"])]
        st.session_state.bundles = [{"bundle_id": "c" * 64, "manifest": value, "active": True, "published_at": "2026-12-22 01:00:00"},
                                    *({**b, "active": False} for b in st.session_state.bundles)]
        return "c" * 64

def prepare(root, output, candidate):
    if st.session_state.get("labels_changed"):
        raise ValueError("Nhãn huấn luyện đã thay đổi. Hãy huấn luyện lại rồi thử tiếp.")
    return {"file": b"x"}, {**manifest("new-model", 0.8), "runtime_enabled": False}, {"test_samples": 283}

known = {b["manifest"]["model_sha256"] for b in st.session_state.bundles}
found = ({"model": "x"}, "new-model") if st.session_state.get("trained") and "new-model" not in known else (None, "")
with patch.object(page, "_store", return_value=Store()), patch.object(page, "_new_candidate", return_value=found), \
     patch.object(page, "prepare", side_effect=prepare), patch.object(page, "check_bundle"), \
     patch.object(page, "_clear_prediction_caches"):
    page.render_sentiment_models(root=Path("unused"), server="fixture", database="fixture")
'''


class SentimentModelPageTests(unittest.TestCase):
    def new_app(self, **state):
        app = AppTest.from_string(SCRIPT, default_timeout=20)
        for name, value in state.items():
            app.session_state[name] = value
        app.run()
        self.assertFalse(app.exception)
        return app

    def keys(self, app):
        return {button.key for button in app.button}

    def test_opening_and_choosing_change_nothing_and_active_version_has_no_switch(self):
        app = self.new_app()
        self.assertNotIn("activate_sentiment", self.keys(app))
        app.selectbox(key="sentiment_selected_bundle").select("b" * 64).run()
        self.assertIn("activate_sentiment", self.keys(app))
        self.assertEqual(app.session_state["writes"], [])

    def test_going_back_to_an_older_version_is_confirmed_on_screen(self):
        app = self.new_app()
        app.selectbox(key="sentiment_selected_bundle").select("b" * 64).run()
        app.button(key="activate_sentiment").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["writes"], [("activate", "b")])
        self.assertTrue(any("Báo cáo đã chuyển sang bản lưu lúc 15:00 01/12/2026" in item.value for item in app.success))
        self.assertNotIn("activate_sentiment", self.keys(app))

    def test_new_model_must_be_scored_before_it_can_reach_reports(self):
        app = self.new_app(trained=True)
        self.assertNotIn("publish_sentiment", self.keys(app))
        app.button(key="score_sentiment_candidate").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["writes"], [])
        self.assertEqual(app.dataframe[0].value["Độ chính xác"].tolist(), ["80,0%", "78,4%"])
        app.button(key="publish_sentiment").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["writes"], [("publish", True)])
        self.assertTrue(any("chuyển sang mô hình mới" in item.value for item in app.success))
        self.assertNotIn("score_sentiment_candidate", self.keys(app))
        self.assertEqual(app.selectbox(key="sentiment_selected_bundle").value, "c" * 64)

    def test_scoring_problem_is_explained_and_leaves_reports_alone(self):
        app = self.new_app(trained=True, labels_changed=True)
        app.button(key="score_sentiment_candidate").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Hãy huấn luyện lại" in item.value for item in app.error))
        self.assertNotIn("publish_sentiment", self.keys(app))
        self.assertEqual(app.session_state["writes"], [])

    def test_storage_failure_hides_technical_details(self):
        app = self.new_app(broken=True)
        self.assertEqual(len(app.error), 1)
        self.assertNotIn("ODBC", app.error[0].value)


if __name__ == "__main__":
    unittest.main()