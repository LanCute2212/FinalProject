"""UI regression for explicit ABSA admin actions; all storage stays in memory."""
import unittest

from streamlit.testing.v1 import AppTest

SCRIPT = r'''
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import pandas as pd
import streamlit as st
import ui.absa_workflow as workflow
from src.modeling.absa_data import ASPECTS

report = {"joint_pair_micro":{"f1":0.75},"per_aspect":{"quality":{"joint_pair":{"support":1234,"f1":0.6}}}}
if "runs" not in st.session_state:
    st.session_state.runs = [
        {"run_id":"active-version-one", "report":report,"runtime_enabled":True,"created_at":"2026-12-12"},
        {"run_id":"candidate-two", "report":report,"runtime_enabled":False,"created_at":"2026-12-11"},
    ]
    st.session_state.active = "active-version-one"
    st.session_state.writes = []

class Store:
    def __enter__(self):
        if st.session_state.get("broken"):
            raise RuntimeError("fixture read failure")
        return self
    def __exit__(self, *args): pass
    def load_absa_bundle(self):
        return {"train":pd.DataFrame({"absa_complete":[True,False]}),"test":pd.DataFrame({"absa_complete":[True]})}
    def list_model_runs(self, limit):
        return st.session_state.runs
    def active_model_run(self, include_model):
        return next((r for r in st.session_state.runs if r["run_id"] == st.session_state.active), None)
    def select_active_model_run(self, selected, reason):
        st.session_state.writes = [*st.session_state.writes, ("activate",selected)]
        st.session_state.active = selected
        st.session_state.runs = [{**r,"runtime_enabled":r["run_id"] == selected} for r in st.session_state.runs]
    def disable_active_model(self, reason):
        st.session_state.writes = [*st.session_state.writes, ("disable",st.session_state.active)]
        st.session_state.active = None
        st.session_state.runs = [{**r,"runtime_enabled":False} for r in st.session_state.runs]

def train(store, output_root):
    st.session_state.writes = [*st.session_state.writes, ("train","new-version-three")]
    st.session_state.runs = [*st.session_state.runs, {"run_id":"new-version-three","report":report,"runtime_enabled":False}]
    return {"run_id":"new-version-three","test_report":report}

support = {a:{"positive":1,"negative":0,"mixed":0} for a in ASPECTS}
with patch.object(workflow,"_store",return_value=Store()), patch.object(workflow,"dataset_from_frame",return_value=SimpleNamespace(summary={"support":support})), patch.object(workflow,"train_shared_absa",side_effect=train), patch.object(workflow,"_clear_prediction_caches"):
    workflow.render_absa_training(root=Path("not-a-real-folder"),server="fixture",database="fixture")
'''


class AdminActionTests(unittest.TestCase):
    def new_app(self):
        return AppTest.from_string(SCRIPT, default_timeout=20).run()

    def test_open_and_choose_model_do_not_train_or_change_active_model(self):
        app = self.new_app()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["writes"], [])
        self.assertEqual(app.selectbox(key="absa_selected_run").value, "active-version-one")
        self.assertTrue(app.button(key="activate_absa").disabled)
        app.selectbox(key="absa_selected_run").select("candidate-two").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["writes"], [])
        self.assertEqual(app.session_state["active"], "active-version-one")
        self.assertFalse(app.button(key="activate_absa").disabled)
        self.assertTrue(any(item.label == "Độ tin cậy mô hình" for item in app.expander))

    def test_activation_still_requires_explicit_button_and_targets_selected_run(self):
        app = self.new_app()
        app.selectbox(key="absa_selected_run").select("candidate-two").run()
        app.button(key="activate_absa").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["writes"], [("activate","candidate-two")])
        self.assertEqual(app.session_state["active"], "candidate-two")
        self.assertTrue(app.button(key="activate_absa").disabled)
        self.assertTrue(any("Đã bật bản 11/12/2026" in item.value for item in app.success))

    def test_disable_retains_saved_runs_and_does_not_start_training(self):
        app = self.new_app()
        app.button(key="disable_absa").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["writes"], [("disable","active-version-one")])
        self.assertEqual(len(app.session_state["runs"]), 2)
        self.assertIsNone(app.session_state["active"])
        self.assertTrue(any("Đã tắt" in item.value for item in app.success))
        self.assertFalse(any(button.key == "disable_absa" for button in app.button))

    def test_training_saves_candidate_without_replacing_active_model(self):
        app = self.new_app()
        app.button(key="train_absa_shared").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["writes"], [("train","new-version-three")])
        self.assertEqual(app.session_state["active"], "active-version-one")
        self.assertEqual(app.selectbox(key="absa_selected_run").value, "active-version-one")
        self.assertEqual(app.session_state["absa_train_result"]["run_id"], "new-version-three")
        self.assertFalse(app.button(key="train_absa_shared").disabled)
        app.run()
        self.assertEqual(len(app.session_state["writes"]), 1)

    def test_failed_read_shows_error_without_write_controls_or_mutation(self):
        app = self.new_app()
        app.session_state["broken"] = True
        app.run()
        self.assertFalse(app.exception)
        self.assertTrue(app.error)
        self.assertNotIn("fixture", app.error[0].value)
        self.assertEqual(app.session_state["writes"], [])
        self.assertFalse(any(button.key in ("activate_absa","train_absa_shared","disable_absa") for button in app.button))


if __name__ == "__main__":
    unittest.main()
