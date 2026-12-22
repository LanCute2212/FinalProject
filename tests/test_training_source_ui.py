"""The selected training source must also determine which model is tested."""

import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from src.modeling.ai_experiment import ai_experiment_paths, save_ai_training_run


def setUpModule():
    """These screens are tested without accounts, also on a computer where login is on."""
    login_off = patch.dict(os.environ, {"CVA_AUTH_ENABLED": "0"})
    login_off.start()
    unittest.addModuleCleanup(login_off.stop)


SOURCE_SCRIPT = '''
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app
root = Path("unused-source-fixture")
experiment = {"training": root/"ai.csv", "model": root/"ai.joblib", "metadata":root/"ai.json",
              "evaluation":root/"evaluation", "holdout":root/"holdout"}
paths = {name:root/(name+".csv") for name in ("train", "test", "processed", "reference")}
def training(paths, *, experiment=None):
    st.session_state.selected_training = str(experiment["training"] if experiment else paths["train"])
def holdout(**kwargs):
    st.session_state.selected_training = str(kwargs["training_path"])
    st.session_state.selected_model = str(kwargs["model_path"])
with patch.object(app, "_selected_training_experiment", return_value=experiment), \
     patch.object(app, "_render_training_model_section", side_effect=training), \
     patch.object(app, "render_independent_test", side_effect=holdout):
    app._render_research_lab(pd.DataFrame(), None, repository=None, paths=paths)
'''


class TrainingSourceUiTests(unittest.TestCase):
    def test_csv_training_page_does_not_load_the_full_sql_review_bank(self):
        script = '''
from unittest.mock import patch
import streamlit as st
import app
st.session_state.admin_mode = True
st.session_state.admin_page = "Huấn luyện / kiểm thử"
def render(view, processed=None):
    st.session_state.empty_review_bank = processed.empty
with patch.object(app, "_selected_training_experiment", return_value={"training":"selected.csv"}), \\
     patch.object(app, "load_data", side_effect=AssertionError("unnecessary review-bank read")), \\
     patch.object(app, "render_research_lab", side_effect=render):
    app.main()
'''
        app = AppTest.from_string(script, default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertTrue(app.session_state.empty_review_bank)

    def test_csv_is_default_and_same_source_follows_to_test(self):
        app = AppTest.from_string(SOURCE_SCRIPT, default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state.selected_training.endswith("ai.csv"))
        app.radio(key="sentiment_model_workflow").set_value("Tập kiểm thử").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state.selected_training.endswith("ai.csv"))
        self.assertTrue(app.session_state.selected_model.endswith("ai.joblib"))
        app.selectbox(key="sentiment_training_source").select("Nhãn thủ công trên SQL Server").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state.selected_training.endswith("train.csv"))
        self.assertFalse(app.session_state.selected_model.endswith("ai.joblib"))

    def test_shared_sql_labels_train_while_saved_model_tests_its_frozen_inputs(self):
        script = SOURCE_SCRIPT.replace(
            '"evaluation":root/"evaluation", "holdout":root/"holdout"}',
            '"evaluation":root/"evaluation", "holdout":root/"holdout", '
            '"model_training":root/"frozen_training.csv", "confirmed":True, "storage":"sql"}',
        )
        app = AppTest.from_string(script, default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state.selected_training.endswith("train.csv"))
        app.radio(key="sentiment_model_workflow").set_value("Tập kiểm thử").run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state.selected_training.endswith("frozen_training.csv"))
        self.assertTrue(app.session_state.selected_model.endswith("ai.joblib"))

    def test_published_model_is_selected_without_a_local_experiment(self):
        import app

        shared = {"training":Path("training_data.csv"), "model":Path("shared.joblib"),
                  "model_training":Path("frozen.csv"), "human_confirmed":True}
        with patch.object(app, "_shared_model_paths", return_value=shared), \
             patch.object(app, "ai_experiment_paths", side_effect=AssertionError("local artifacts required")):
            selected = app._selected_training_experiment()
        self.assertEqual(selected["training"], Path("training_data.csv"))
        self.assertEqual(selected["model_training"], Path("frozen.csv"))
        self.assertTrue(selected["confirmed"])
        self.assertEqual(selected["storage"], "sql")

    def test_confirmed_training_uses_manual_targets_and_retains_confirmation_for_saver(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "training_data.csv").write_text("confirmed fixture", encoding="utf-8")
            script = f'''
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app
root = Path({str(root)!r})
experiment = {{"training":root/"training_data.csv", "evaluation":root/"evaluation",
              "metadata":root/"model.json", "confirmed":True}}
paths = {{name:root/(name+".csv") for name in ("train", "test", "processed", "reference")}}
data = pd.DataFrame([{{"review_id":f"manual-{{i}}", "comment_text_raw":f"text{{i}}",
                     "text":f"text{{i}}", "label":label}}
                     for i,label in enumerate(["negative", "mixed", "positive"]*3)])
audit = {{"training_samples":9, "audit_issue_rows":0, "training_dataset_fingerprint":"confirmed-fp"}}
def load(path, *, holdout_path):
    assert path == experiment["training"] and holdout_path == paths["test"]
    return data, pd.DataFrame(), dict(audit)
def save(selected_root, rows, evaluation, audit, issues):
    assert audit["label_source"] == "manual" and audit["manual_review_scope"] == "user_confirmed"
    st.session_state.confirmed_saved = True
    return {{"model_name":"logistic_word", "label_source":"manual"}}
with patch.object(app, "ROOT", root), \\
     patch.object(app, "load_audited_training_data", side_effect=load), \\
     patch.object(app, "load_ai_assisted_training_data", side_effect=AssertionError("AI loader on confirmed data")), \\
     patch.object(app, "evaluate_models", return_value={{"models":[], "best_model":"logistic_word"}}), \\
     patch.object(app, "save_ai_training_run", side_effect=save):
    app._render_training_model_section(paths, experiment=experiment)
'''
            app = AppTest.from_string(script, default_timeout=30).run()
            self.assertFalse(app.exception)
            self.assertTrue(any("training_data.csv" in item.value and "SQL Server" in item.value for item in app.caption))
            next(button for button in app.button if button.label.startswith("Đánh giá và huấn luyện")).click().run()
            self.assertFalse(app.exception)
            self.assertTrue(app.session_state.confirmed_saved)

    def test_retraining_uses_csv_rows_and_ai_saver_without_manual_loader(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "training.csv").write_text("source csv fixture", encoding="utf-8")
            script = f'''
from pathlib import Path
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app
root = Path({str(root)!r})
experiment = {{"training":root/"training.csv", "evaluation":root/"evaluation", "metadata":root/"model.json"}}
paths = {{name:root/(name+".csv") for name in ("train", "test", "processed", "reference")}}
data = pd.DataFrame([{{"review_id":f"ai-{{i}}", "comment_text_raw":f"text{{i}}", "text":f"text{{i}}", "label":label}}
                     for i,label in enumerate(["negative", "mixed", "positive"]*3)])
audit = {{"training_samples":9, "audit_issue_rows":0, "training_dataset_fingerprint":"csv-fingerprint"}}
def load(path, *, holdout_path):
    assert path == experiment["training"] and holdout_path == paths["test"]
    return data, pd.DataFrame(), audit
def evaluate(rows, **kwargs):
    st.session_state.fitted_ids = rows.review_id.tolist()
    return {{"models":[], "best_model":"logistic_word"}}
def save(selected_root, rows, evaluation, audit, issues):
    assert audit["training_dataset_fingerprint"] == "csv-fingerprint"
    st.session_state.ai_saved = True
    return {{"model_name":"logistic_word", "label_source":"ai_assisted"}}
with patch.object(app, "ROOT", root), \
     patch.object(app, "load_ai_assisted_training_data", side_effect=load), \
     patch.object(app, "load_audited_training_data", side_effect=AssertionError("manual source selected accidentally")), \
     patch.object(app, "evaluate_models", side_effect=evaluate), \
     patch.object(app, "save_ai_training_run", side_effect=save):
    app._render_training_model_section(paths, experiment=experiment)
'''
            app = AppTest.from_string(script, default_timeout=30).run()
            self.assertFalse(app.exception)
            next(button for button in app.button if button.label.startswith("Đánh giá và huấn luyện")).click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state.fitted_ids, [f"ai-{i}" for i in range(9)])
            self.assertTrue(app.session_state.ai_saved)


class AiTrainingRunSelectionTests(unittest.TestCase):
    def test_new_training_preserves_existing_run_and_selects_complete_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            old_model = root / "models/experiments/ai_assisted_20261209_final/sentiment_model.joblib"
            old_model.parent.mkdir(parents=True)
            old_model.write_bytes(b"previous frozen model")
            data = pd.DataFrame([{"review_id":"new-ai", "text":"new text", "label":"positive"}])
            def save(data, evaluation, *, model_path, metadata_path, **kwargs):
                self.assertEqual(kwargs["label_source"], "ai_assisted")
                model_path.parent.mkdir(parents=True)
                model_path.write_bytes(b"new experiment")
                metadata_path.write_text('{"label_source":"ai_assisted"}', encoding="utf-8")
                return {"model_sha256":"hash"}
            with patch("src.modeling.ai_experiment.train_and_save_best_model", side_effect=save):
                save_ai_training_run(root, data, {"models":[]}, {"training_dataset_fingerprint":"fp"}, pd.DataFrame())
            selected = ai_experiment_paths(root)
            self.assertNotEqual(selected["model"], old_model)
            self.assertEqual(old_model.read_bytes(), b"previous frozen model")
            self.assertTrue((selected["evaluation"] / "summary.json").exists())
            self.assertEqual(pd.read_csv(selected["training"]).review_id.tolist(), ["new-ai"])

    def test_failed_training_keeps_previous_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pointer = root / "data/processed/evaluation/ai_assisted_current.json"
            pointer.parent.mkdir(parents=True)
            original = json.dumps({"run_id":"ai_assisted_previous"})
            pointer.write_text(original, encoding="utf-8")
            with patch("src.modeling.ai_experiment.train_and_save_best_model", side_effect=RuntimeError("fit failed")):
                with self.assertRaisesRegex(RuntimeError, "fit failed"):
                    save_ai_training_run(root, pd.DataFrame(), {}, {"training_dataset_fingerprint":"fp"}, pd.DataFrame())
            self.assertEqual(pointer.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
