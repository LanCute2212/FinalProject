"""Exercise the visible recovery flow without connecting to a database."""

import os
from unittest.mock import patch
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest


def setUpModule():
    """These screens are tested without accounts, also on a computer where login is on."""
    login_off = patch.dict(os.environ, {"CVA_AUTH_ENABLED": "0"})
    login_off.start()
    unittest.addModuleCleanup(login_off.stop)


class DataLoadingUiTests(unittest.TestCase):
    def test_model_admin_uses_one_cached_review_snapshot(self):
        app_test = AppTest.from_string('''
from unittest.mock import Mock, patch
import pandas as pd
import streamlit as st
import app

frame = pd.DataFrame({"review_id":["r1"], "platform":["tiki"], "rating":[5],
    "comment_text_raw":["Đánh giá tốt"], "is_valid_for_analysis":[True]})
st.session_state["admin_mode"] = True
st.session_state["admin_page"] = "Huấn luyện / kiểm thử"
loader = Mock(return_value=frame)
lab = Mock()
with patch.object(app, "load_data", loader), patch.object(app, "render_research_lab", lab), \\
     patch.object(app, "_uses_ai_training_source", return_value=False):
    app.main()
    st.session_state.loader_calls = loader.call_count
    st.session_state.lab_args = lab.call_args.args
''', default_timeout=20).run()
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.session_state.loader_calls, 1)
        (reviews,) = app_test.session_state.lab_args
        self.assertEqual(reviews["review_id"].tolist(), ["r1"])
        self.assertEqual(reviews["comment_text_raw"].tolist(), ["Đánh giá tốt"])

    def test_attention_list_falls_back_to_legacy_comment_text(self):
        app_test = AppTest.from_string('''
from unittest.mock import patch
import pandas as pd
import app

class ReadOnlyStore:
    def __init__(self, **kwargs): pass
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def load_review_followups(self): return pd.DataFrame()

frame = pd.DataFrame({
    "review_id": ["legacy"], "platform": ["tiki"], "product_id": ["p1"],
    "product_name": ["Sản phẩm"], "rating": [1], "created_at": ["2026-01-01"],
    "comment_text_raw": [None], "comment_text": ["Nhận xét cũ cần được hiển thị"],
    "like_count": [0], "is_valid_for_analysis": [True],
    "rating_text_contradiction": ["NONE"],
})
with patch.object(app, "cached_build_report", return_value=(frame, {})), \\
     patch("ui.review_workflow.SQLServerStore", ReadOnlyStore):
    app.render_risk_attention(frame, {}, show_header=False)
''', default_timeout=20).run()
        self.assertFalse(app_test.exception)
        self.assertTrue(any("Nhận xét cũ cần được hiển thị" in item.value for item in app_test.markdown))
        app_test.toggle(key="attention_reviews_show_table").set_value(True).run()
        self.assertFalse(app_test.exception)
        self.assertEqual(len(app_test.dataframe), 1)
        self.assertEqual(
            app_test.dataframe[0].value["Nội dung nhận xét"].tolist(),
            ["Nhận xét cũ cần được hiển thị"],
        )

    def test_attention_list_counts_overlap_once_and_filters_both_reasons(self):
        app_test = AppTest.from_string('''
from unittest.mock import patch
import pandas as pd
import app

class ReadOnlyStore:
    def __init__(self, **kwargs): pass
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def load_review_followups(self): return pd.DataFrame()

frame = pd.DataFrame({
    "review_id": ["both", "low", "mismatch", "mock"],
    "platform": ["tiki", "tiki", "tiki", "mock_test"],
    "product_id": ["p1"] * 4,
    "product_name": ["Sản phẩm"] * 4,
    "category": ["Ngành hàng"] * 4,
    "reviewer_name": ["Khách hàng"] * 4,
    "created_at": pd.to_datetime(["2026-01-01"] * 4),
    "like_count": [0] * 4,
    "comment_text_raw": ["both", "low", "mismatch", "mock"],
    "rating": [2, 1, 5, 1],
    "sentiment_predicted": ["negative", "mixed", "positive", "negative"],
    "is_valid_for_analysis": [True] * 4,
    "rating_text_contradiction": [
        "LOW_RATING_WITH_POSITIVE_SIGNAL", "NONE",
        "HIGH_RATING_WITH_NEGATIVE_SIGNAL", "NONE"
    ],
})
with patch.object(app, "cached_build_report", return_value=(frame, {})), patch("ui.review_workflow.SQLServerStore", ReadOnlyStore):
    app.render_dynamic_executive_summary(frame, frame, {}, frame)
    app.render_risk_attention(frame, {})
''', default_timeout=20).run()
        self.assertFalse(app_test.exception)
        app_test.toggle(key="attention_reviews_show_table").set_value(True).run()
        self.assertFalse(app_test.exception)
        self.assertEqual(len(app_test.dataframe[0].value), 3)
        self.assertTrue(pd.api.types.is_numeric_dtype(app_test.dataframe[0].value["Số sao"]))
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(app_test.dataframe[0].value["Ngày đánh giá"]))
        self.assertTrue(any('>3 đánh giá<' in item.value for item in app_test.markdown))
        for reason, expected in (
            ("Có ý tiêu cực", {"both", "low"}),
            ("Số sao khác nội dung", {"both", "mismatch"}),
        ):
            app_test.radio(key="risk_signal_filter_selection").set_value(reason).run()
            self.assertFalse(app_test.exception)
            table = app_test.dataframe[0].value
            self.assertEqual(set(table["Nội dung nhận xét"]), expected)
            self.assertEqual(app_test.radio(key="risk_signal_filter_selection").value, reason)

    def test_connection_error_hides_details_and_retry_recovers(self):
        app_test = AppTest.from_string('''
from unittest.mock import Mock, patch
import pandas as pd
import streamlit as st
import app

def load_reviews(*args, **kwargs):
    st.session_state.attempts = st.session_state.get("attempts", 0) + 1
    if st.session_state.attempts <= 2:
        raise RuntimeError("PRIVATE_CONNECTION_STRING_AND_PASSWORD")
    return pd.DataFrame()

def clear_cache():
    st.session_state.clears = st.session_state.get("clears", 0) + 1

loader = Mock(side_effect=load_reviews)
loader.clear = clear_cache
with patch.object(app, "load_data", loader), patch.object(app.logger, "exception"):
    app.main()
''', default_timeout=20).run()
        self.assertFalse(app_test.exception)
        visible = "\n".join(str(item.value) for item in [*app_test.markdown, *app_test.error])
        self.assertIn("Chưa tải được đánh giá", visible)
        self.assertNotIn("PRIVATE_CONNECTION", visible)
        self.assertEqual(len(app_test.error), 1)

        app_test.button(key="retry_load_reviews").click().run()
        self.assertFalse(app_test.exception)
        self.assertFalse(app_test.error)
        self.assertEqual(app_test.session_state["clears"], 1)
        self.assertIn("Chưa có đánh giá thực tế", app_test.info[0].value)

    def test_mock_rows_do_not_enter_filters_or_reports(self):
        app_test = AppTest.from_string('''
from contextlib import ExitStack
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app

frame = pd.DataFrame({
    "platform": ["tiki", "mock_shopee_crawler", " MOCK_OTHER "],
    "category": ["Đồ gia dụng", "Ngành mô phỏng", "Ngành mô phỏng"],
    "product_name": ["Sản phẩm thực", "Sản phẩm mẫu", "Sản phẩm mẫu khác"],
    "rating": [2, 1, 5],
    "is_valid_for_analysis": [True, True, True],
})
def report(view, *args, **kwargs):
    st.session_state.report_platforms = view.platform.tolist()
    return view, {}

with ExitStack() as stack:
    stack.enter_context(patch.object(app, "load_data", return_value=frame))
    stack.enter_context(patch.object(app, "render_overview_landscape", side_effect=report))
    for name in ("render_dynamic_executive_summary", "render_overview_category", "render_overview_platform"):
        stack.enter_context(patch.object(app, name))
    app.main()
''', default_timeout=20).run()
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.selectbox(key="scope_platform").options, ["Tất cả sàn", "Tiki"])
        self.assertEqual(app_test.selectbox(key="scope_category").options, ["Tất cả ngành hàng", "Đồ gia dụng"])
        self.assertEqual(app_test.selectbox(key="scope_product").options, ["Tất cả sản phẩm", "Sản phẩm thực · Tiki"])
        self.assertEqual(app_test.session_state["report_platforms"], ["tiki"])


if __name__ == "__main__":
    unittest.main()
