import queue
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import pandas as pd
import ui.collection as collection
from ui.collection import collection_running, drain_collection_events, start_collection_job, product_preparation_context


class PendingThread:
    def __init__(self, target, kwargs, daemon):
        self.target, self.kwargs, self.started = target, kwargs, False

    def start(self):
        self.started = True

    def is_alive(self):
        return self.started


class CollectionJobTests(unittest.TestCase):
    def test_context_priority_preserves_canonical_before_unknown_and_duplicates(self):
        history = pd.DataFrame([
            {"platform": "tiki", "product_id": "p1", "review_id": "dup", "is_duplicate": True},
            {"platform": "tiki", "product_id": "p1", "review_id": "canonical", "is_duplicate": False},
            {"platform": "tiki", "product_id": "p1", "review_id": "unknown", "is_duplicate": None},
        ])
        incoming = pd.DataFrame([
            {"platform": "tiki", "product_id": "p1", "review_id": "canonical", "comment_text": "fresh"},
            {"platform": "tiki", "product_id": "p1", "review_id": "new", "comment_text": "new text"},
        ])
        context = product_preparation_context(history, incoming)
        self.assertEqual(context.review_id.tolist(), ["canonical", "unknown", "new", "dup"])
        self.assertEqual(context.iloc[0].comment_text, "fresh")
        self.assertEqual(len(context), 4)
        self.assertEqual(set(context.columns), set(history.columns) | set(incoming.columns))

    def test_duplicate_click_does_not_start_second_worker(self):
        state = {}
        self.assertTrue(start_collection_job(state, lambda **kwargs: None, {}, PendingThread))
        original = state["collection_job"]
        self.assertFalse(start_collection_job(state, lambda **kwargs: None, {}, PendingThread))
        self.assertIs(state["collection_job"], original)
        self.assertTrue(collection_running(state))

    def test_done_sentinel_never_turns_error_log_into_success(self):
        thread = PendingThread(None, {}, True)
        thread.started = True
        events = queue.Queue()
        events.put("Source unavailable")
        events.put("__DONE__")
        job = {"events": events, "thread": thread, "logs": [], "done": False}
        self.assertTrue(drain_collection_events(job))
        self.assertEqual(job["result"]["status"], "failed")
        self.assertFalse(job["result"]["analysis_ready"])
        self.assertFalse(drain_collection_events(job))

    def test_structured_partial_result_survives_completion(self):
        thread = PendingThread(None, {}, True)
        events = queue.Queue()
        events.put({"type": "progress", "message": "Đang chuẩn bị"})
        events.put({"type": "result", "status": "partial", "analysis_ready": False, "collected": 3})
        events.put("__DONE__")
        job = {"events": events, "thread": thread, "logs": [], "done": False}
        self.assertTrue(drain_collection_events(job))
        self.assertEqual(job["result"]["status"], "partial")
        self.assertEqual(job["result"]["collected"], 3)
        self.assertEqual(job["stage"], "Đang chuẩn bị")

    def test_dead_worker_without_completion_is_failure(self):
        job = {"events": queue.Queue(), "thread": PendingThread(None, {}, True), "logs": [], "done": False}
        self.assertTrue(drain_collection_events(job))
        self.assertEqual(job["result"]["status"], "failed")


SCRIPT = '''
from unittest.mock import patch
import pandas as pd
import streamlit as st
import ui.collection as collection

class ImmediateThread:
    def __init__(self, target, kwargs, daemon):
        self.target, self.kwargs = target, kwargs
    def start(self):
        self.target(**self.kwargs)
    def is_alive(self):
        return False

def worker(**kwargs):
    st.session_state.worker_calls = st.session_state.get('worker_calls', 0) + 1
    st.session_state.worker_product = kwargs['product_id']
    result = {'type':'result', 'status':st.session_state.get('outcome','completed'),
              'analysis_ready':st.session_state.get('outcome','completed')=='completed',
              'platform':kwargs['platform'], 'product_id':kwargs['product_id'],
              'collected':3, 'requested':100, 'inserted':2, 'updated':1,
              'duplicates_in_batch':0, 'not_received':97, 'preview':[]}
    kwargs['log_queue'].put(result)
    kwargs['log_queue'].put('__DONE__')

def open_product(platform, product_id):
    st.session_state.opened_product = (platform, product_id)

def clear_cache():
    st.session_state.clear_calls = st.session_state.get('clear_calls',0) + 1

with patch.object(collection.threading,'Thread',ImmediateThread):
    collection.render_collection(worker,open_product,sql_server='test',database_name='test',
                                 output_dir='not-a-real-folder',clear_data_cache=clear_cache,
                                 load_history=lambda:pd.DataFrame())
'''


class CollectionInteractionTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_string(SCRIPT, default_timeout=20).run()
        self.assertFalse(self.app.exception)

    def set_link(self, text="https://tiki.vn/a-p123.html"):
        self.app.text_input(key="collection_url").set_value(text).run()
        self.app.button(key="collection_check").click().run()
        self.assertFalse(self.app.exception)

    def test_link_check_is_local_and_start_requires_explicit_confirmation(self):
        self.set_link()
        self.assertNotIn("worker_calls", self.app.session_state)
        self.app.button(key="collection_start").click().run()
        self.assertFalse(self.app.exception)
        self.assertEqual(self.app.session_state["worker_calls"], 1)
        self.assertEqual(self.app.session_state["worker_product"], "123")
        self.assertEqual(self.app.session_state["clear_calls"], 1)
        self.app.button(key="collection_open_product").click().run()
        self.assertEqual(self.app.session_state["opened_product"], ("tiki", "123"))

    def test_open_product_leaves_the_fragment_with_an_app_wide_rerun(self):
        # AppTest always reruns the whole script, so it cannot show this by itself.
        result = {"status": "completed", "analysis_ready": True, "platform": "tiki", "product_id": "123"}
        with patch.object(collection, "st") as fake, patch.object(collection, "render_kpi"):
            fake.columns.return_value = [fake.container()] * 3
            fake.button.return_value = False
            collection._render_result(result, lambda *args: None)
            fake.rerun.assert_not_called()
            fake.button.return_value = True
            collection._render_result(result, lambda *args: None)
            fake.rerun.assert_called_once_with(scope="app")

    def test_change_after_confirmation_requires_recheck(self):
        self.set_link()
        self.app.text_input(key="collection_url").set_value("https://tiki.vn/b-p456.html").run()
        self.assertFalse(any(button.key == "collection_start" for button in self.app.button))
        self.assertNotIn("worker_calls", self.app.session_state)

    def test_malicious_or_short_link_cannot_start_worker(self):
        self.set_link("https://tiki.vn.evil.test/a-p123.html")
        self.assertTrue(self.app.error)
        self.assertFalse(any(button.key == "collection_start" for button in self.app.button))
        self.assertNotIn("worker_calls", self.app.session_state)

    def test_partial_result_is_visible_and_retry_keeps_input(self):
        self.app.session_state["outcome"] = "partial"
        self.set_link()
        self.app.button(key="collection_start").click().run()
        self.assertFalse(self.app.exception)
        self.assertTrue(self.app.warning)
        self.assertFalse(any(button.key == "collection_open_product" for button in self.app.button))
        self.app.button(key="collection_retry").click().run()
        self.assertEqual(self.app.text_input(key="collection_url").value, "https://tiki.vn/a-p123.html")
        self.assertNotIn("collection_confirmation", self.app.session_state)
        self.assertEqual(self.app.session_state["worker_calls"], 1)

    def test_unconfirmed_draft_survives_navigating_away_and_back(self):
        script = SCRIPT.replace(
            "    collection.render_collection(",
            "    if st.session_state.get('show_collection',True):\n        collection.render_collection(",
        )
        app_test = AppTest.from_string(script, default_timeout=20).run()
        app_test.text_input(key="collection_url").set_value("https://tiki.vn/a-p123.html").run()
        app_test.session_state["show_collection"] = False
        app_test.run()
        app_test.session_state["show_collection"] = True
        app_test.run()
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.text_input(key="collection_url").value, "https://tiki.vn/a-p123.html")


if __name__ == "__main__":
    unittest.main()
