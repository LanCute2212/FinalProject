"""Prepared BamiBERT answers: opt-in rules, resuming, and what each visitor sees."""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from streamlit.testing.v1 import AppTest

from src.modeling import bamibert_runtime as runtime
from src.modeling import bamibert_store as store


ANSWERS = {
    "hàng tốt": ("positive", {"quality": "positive"}, False),
    "giao chậm": ("negative", {"delivery": "negative"}, False),
    "đẹp nhưng đắt": ("mixed", {"design": "positive", "price": "negative"}, True),
}


def predict(texts):
    return {text: ANSWERS[text] for text in texts}


class IsolatedStore(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.use_checkpoint("a" * 64)
        for item in (patch.object(runtime, "MODEL_DIR", self.folder),
                     patch.object(runtime, "MANIFEST", self.folder / "deployment_manifest.json"),
                     patch.dict(os.environ, {runtime.ENVIRONMENT_FLAG: ""})):
            item.start()
            self.addCleanup(item.stop)
        self.addCleanup(store._loaded.clear)

    def use_checkpoint(self, digest):
        (self.folder / "deployment_manifest.json").write_text(json.dumps(
            {"checkpoint_sha256": digest, "deployment_ready": True, "runtime_enabled": True, "base_files": {}}), encoding="utf-8")

    def prepare(self, texts=tuple(ANSWERS)):
        store.enqueue(texts, complete=True)
        self.assertTrue(store.claim_worker())
        return store.run_queue(predict)


class StoreTests(IsolatedStore):
    def test_reading_creates_nothing_and_the_model_is_off_by_default(self):
        self.assertFalse(store.offered())
        self.assertEqual(store.prepared(), {})
        self.assertFalse(store.store_path().exists())

    def test_offered_only_when_allowed_and_completely_prepared(self):
        store.set_allowed(True)
        self.assertFalse(store.offered())
        self.assertEqual(self.prepare(), 3)
        self.assertTrue(store.offered())
        self.assertEqual(store.prepared()[store.text_key("đẹp nhưng đắt")], ANSWERS["đẹp nhưng đắt"])
        store.set_allowed(False)
        self.assertFalse(store.offered())

    def test_environment_beats_the_switch(self):
        self.prepare()
        store.set_allowed(True)
        with patch.dict(os.environ, {runtime.ENVIRONMENT_FLAG: "0"}):
            self.assertFalse(store.offered())
        store.set_allowed(False)
        with patch.dict(os.environ, {runtime.ENVIRONMENT_FLAG: "1"}):
            self.assertTrue(store.offered())

    def test_another_checkpoint_never_reuses_old_answers(self):
        store.set_allowed(True)
        self.prepare()
        self.use_checkpoint("b" * 64)
        self.assertFalse(store.offered())
        self.assertEqual(store.prepared(), {})
        self.assertEqual(len(store.missing_texts(ANSWERS)), 3)

    def test_pause_keeps_finished_answers_and_resume_does_only_the_rest(self):
        store.enqueue(ANSWERS, complete=True)
        store.claim_worker()

        def one_then_pause(texts):
            store.request_stop()
            return predict(texts)

        self.assertEqual(store.run_queue(one_then_pause, batch=1), 1)
        self.assertEqual(store.worker()["status"], "stopped")
        self.assertFalse(store.ready())
        self.assertFalse(store.prepare_new(["hàng tốt"]))
        with patch.object(store.subprocess, "Popen") as process, patch.object(store, "_process", None):
            process.return_value.pid = 1
            store.start_worker()
        store.report_worker(status="stopped")
        seen = []
        store.claim_worker()
        store.run_queue(lambda texts: seen.extend(texts) or predict(texts))
        self.assertEqual(len(seen), 2)
        self.assertTrue(store.ready())

    def test_failed_batch_loses_nothing(self):
        store.enqueue(ANSWERS, complete=True)
        store.claim_worker()
        with self.assertRaises(MemoryError):
            store.run_queue(lambda texts: (_ for _ in ()).throw(MemoryError()))
        self.assertEqual(store.queued(), 3)
        self.assertFalse(store.ready())

    def test_new_reviews_wait_without_withdrawing_the_model(self):
        store.set_allowed(True)
        self.prepare(["hàng tốt"])
        with patch.object(store, "start_worker") as start:
            self.assertTrue(store.prepare_new(["hàng tốt", "giao chậm"]))
        start.assert_called_once()
        self.assertEqual(store.queued(), 1)
        self.assertTrue(store.offered())

    def test_only_one_process_works_and_a_dead_one_is_noticed(self):
        self.assertTrue(store.claim_worker())
        with patch.object(store.os, "getpid", return_value=-1):
            self.assertFalse(store.claim_worker())
        with patch.object(store.time, "time", return_value=time.time() + store.STALE_SECONDS + 5):
            self.assertEqual(store.worker()["status"], "failed")
            store.report_worker(step="waiting", seen=0)
            self.assertEqual(store.worker()["status"], "idle")

    def test_text_is_not_kept_after_it_was_answered(self):
        self.prepare()
        self.assertEqual(store.queued(), 0)

    def test_answers_apply_only_to_reviews_the_routing_accepted(self):
        self.prepare()
        frame = pd.DataFrame({
            "comment_text_raw": ["hàng tốt", "giao chậm", "chưa tính"],
            "sentiment_status": ["predicted", "needs_review", "predicted"],
            "sentiment_predicted": ["negative", "", "positive"], "sentiment_source": ["trained_model"] * 3,
            "sentiment_model_sha256": [""] * 3, "sentiment_display": ["", "", ""],
        }, index=[4, 4, 4])
        with patch.object(runtime, "predict_texts", side_effect=AssertionError("pages must not run the model")):
            result = runtime.apply_overall(frame, prepared=store.prepared())
        self.assertEqual(result["sentiment_predicted"].tolist(), ["positive", "", "positive"])
        self.assertEqual(result["sentiment_source"].tolist(), ["trained_bamibert", "trained_model", "trained_model"])
        self.assertEqual(result["bamibert_changed_from_baseline"].tolist(), [True, False, False])


FRAME = '''
import pandas as pd
frame = pd.DataFrame({
    "platform": ["tiki"] * 3, "product_id": ["1"] * 3, "review_id": ["a", "b", "c"], "rating": [5, 5, 3],
    "comment_text_raw": ["hàng tốt", "giao chậm", "đẹp nhưng đắt"], "is_valid_for_analysis": [True] * 3,
    "sentiment_status": ["predicted"] * 3, "sentiment_predicted": ["positive"] * 3, "sentiment_display": ["Tích cực"] * 3,
    "sentiment_source": ["trained_model"] * 3, "sentiment_model_sha256": [""] * 3})
'''
VISITOR = FRAME + '''
import streamlit as st
from ui import bamibert
bamibert.render_toggle()
answers = bamibert.session_answers(frame)
st.session_state["answers"] = answers if answers is None else len(answers)
'''
ADMIN = FRAME + '''
from ui import bamibert
bamibert.render_toggle()
bamibert.render_admin(frame, lambda view, bamibert=None: view,
    lambda: {"accuracy": 0.784, "macro_f1": 0.77, "pair_f1": 0.626, "rows": 283})
'''


class ScreenTests(IsolatedStore):
    def setUp(self):
        super().setUp()
        starter = patch.object(store, "start_worker")
        self.start = starter.start()
        self.addCleanup(starter.stop)

    def run_script(self, script):
        app = AppTest.from_string(script, default_timeout=20).run()
        self.assertFalse(app.exception)
        return app

    def test_visitor_sees_nothing_until_allowed_then_chooses(self):
        self.prepare()
        app = self.run_script(VISITOR)
        self.assertFalse(app.checkbox)
        store.set_allowed(True)
        app.run()
        self.assertFalse(app.checkbox[0].value)
        self.assertIsNone(app.session_state["answers"])
        app.checkbox[0].check().run()
        self.assertEqual(app.session_state["answers"], 3)
        store.set_allowed(False)
        app.run()
        self.assertFalse(app.checkbox)
        self.assertIsNone(app.session_state["answers"])

    def test_choice_survives_a_reload_of_the_same_sign_in_only(self):
        self.prepare()
        store.set_allowed(True)
        script = VISITOR.replace("render_toggle()", "render_toggle(st.query_params['login'])")

        def visit(login):
            app = AppTest.from_string(script, default_timeout=20)
            app.query_params["login"] = login
            return app.run()

        first = visit("one")
        first.checkbox[0].check().run()
        self.assertTrue(visit("one").checkbox[0].value)
        self.assertFalse(visit("two").checkbox[0].value)
        first.checkbox[0].uncheck().run()
        self.assertFalse(visit("one").checkbox[0].value)

    def test_new_review_is_announced_and_queued(self):
        self.prepare(["hàng tốt", "giao chậm"])
        store.set_allowed(True)
        app = self.run_script(VISITOR)
        store.report_worker(status="running", seen=time.time(), pid=None)
        app.checkbox[0].check().run()
        self.assertFalse(app.exception)
        self.assertIn("đang đọc 1 nội dung mới", app.info[0].value)
        self.start.assert_called_once()

    def test_unreadable_results_are_said_aloud(self):
        self.prepare()
        store.set_allowed(True)
        app = self.run_script(VISITOR)
        with patch.object(store, "prepared", side_effect=OSError("disk")):
            app.checkbox[0].check().run()
        self.assertIn("mô hình tiêu chuẩn", app.warning[0].value)
        self.assertIsNone(app.session_state["answers"])

    def test_admin_prepares_then_allows(self):
        with patch.object(store, "problems", return_value=[]):
            app = self.run_script(ADMIN)
            self.assertTrue(app.toggle[0].disabled)
            app.button(key="bamibert_prepare").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(store.queued(), 3)
            self.start.assert_called_once()
            store.claim_worker()
            store.run_queue(predict)
            app.run()
            self.assertFalse(app.toggle[0].disabled)
            self.assertFalse(app.checkbox)
            app.toggle[0].set_value(True).run()
            self.assertFalse(app.exception)
            self.assertTrue(store.allowed())
            self.assertEqual(len(app.checkbox), 1)
            changes = app.dataframe[-1].value.set_index("Chỉ số")
            self.assertEqual(changes.loc["Tiêu cực", ["Tiêu chuẩn", "BamiBERT", "Chênh lệch"]].tolist(), ["0", "1", "+1"])

    def test_admin_is_told_what_is_missing(self):
        with patch.object(store, "problems", return_value=["Thiếu tệp đã huấn luyện."]):
            app = self.run_script(ADMIN)
        self.assertIn("Thiếu tệp đã huấn luyện.", [item.value for item in app.error])
        self.assertTrue(app.button(key="bamibert_prepare").disabled)


if __name__ == "__main__":
    unittest.main()