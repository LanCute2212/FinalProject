"""Robustness checks for missing, malformed and unusually long review data."""

import json
import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest


EXPLORER_SCRIPT = '''
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app

frame = pd.DataFrame(st.session_state.get("fixture", [
    {"review_id":"a", "comment_text_raw":None, "comment_text":"C++ [chất lượng] KHÔNG ĐƯỢC CẮT " + "x" * 600,
     "rating":"10", "like_count":"10", "created_at":"ngày lỗi", "filter_status":"VALID"},
    {"review_id":"b", "comment_text_raw":"", "comment_text":"Giao hàng có khoảng trắng cuối.  ",
     "rating":"2", "like_count":"2", "created_at":"2026-12-06", "filter_status":"SPAM: EMPTY_TEXT"},
    {"review_id":"c", "comment_text_raw":"Văn bản gốc", "comment_text":"Không được ghi đè", 
     "rating":"bad", "like_count":"bad", "created_at":"2025-01-01", "filter_status":"VALID"},
]))

def browser(rows, columns=None, *, key):
    st.session_state.rendered_ids = rows["review_id"].tolist()
    st.session_state.rendered_text = rows.get("comment_text_raw", pd.Series(dtype=str)).tolist()
    st.session_state.rendered_columns = columns
    return rows.copy()

with patch.object(app, "render_review_browser", side_effect=browser):
    app.render_risk_explorer(frame, show_header=False)
'''


def visible_ids(app):
    return app.session_state.rendered_ids


class ExplorerRobustnessTests(unittest.TestCase):
    def test_blank_raw_text_falls_back_per_row_and_search_is_literal(self):
        app = AppTest.from_string(EXPLORER_SCRIPT, default_timeout=20).run()
        self.assertFalse(app.exception)
        app.text_input(key="risk_review_search").set_value("C++ [chất lượng]").run()
        self.assertFalse(app.exception)
        self.assertEqual(visible_ids(app), ["a"])
        self.assertEqual(app.session_state.rendered_text[0], "C++ [chất lượng] KHÔNG ĐƯỢC CẮT " + "x" * 600)
        self.assertIn("comment_text_raw", app.session_state.rendered_columns)

    def test_nonempty_raw_text_is_never_overwritten_by_clean_compatibility_text(self):
        app = AppTest.from_string(EXPLORER_SCRIPT, default_timeout=20).run()
        self.assertFalse(app.exception)
        app.text_input(key="risk_review_search").set_value("Không được ghi đè").run()
        self.assertFalse(app.exception)
        self.assertEqual(visible_ids(app), [])
        app.text_input(key="risk_review_search").set_value("Văn bản gốc").run()
        self.assertFalse(app.exception)
        self.assertEqual(visible_ids(app), ["c"])
        self.assertEqual(app.session_state.rendered_text, ["Văn bản gốc"])

    def test_malformed_numeric_and_date_columns_sort_without_exception(self):
        app = AppTest.from_string(EXPLORER_SCRIPT, default_timeout=20).run()
        app.selectbox(key="risk_review_sort_selection").select("Ít sao nhất").run()
        self.assertFalse(app.exception)
        self.assertEqual(visible_ids(app), ["b", "a", "c"])
        app.selectbox(key="risk_review_sort_selection").select("Mới nhất").run()
        self.assertFalse(app.exception)
        self.assertEqual(visible_ids(app), ["b", "c", "a"])

    def test_empty_schema_and_empty_search_have_recoverable_states(self):
        empty_script = '''
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app
def browser(rows, columns=None, *, key):
    st.session_state.rendered_ids = rows.get("review_id", pd.Series(dtype=str)).tolist()
    return rows
with patch.object(app, "render_review_browser", side_effect=browser):
    app.render_risk_explorer(pd.DataFrame(), show_header=False)
'''
        app = AppTest.from_string(empty_script, default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Không tìm thấy nhận xét phù hợp" in item.value for item in app.info))

        app = AppTest.from_string(EXPLORER_SCRIPT, default_timeout=20).run()
        app.text_input(key="risk_review_search").set_value("không có mục này").run()
        self.assertFalse(app.exception)
        self.assertEqual(visible_ids(app), [])
        self.assertTrue(any("Không tìm thấy nhận xét phù hợp" in item.value for item in app.info))

    def test_absent_optional_columns_and_missing_search_source_are_safe(self):
        script = EXPLORER_SCRIPT.replace('''frame = pd.DataFrame(st.session_state.get("fixture", [
    {"review_id":"a", "comment_text_raw":None, "comment_text":"C++ [chất lượng] KHÔNG ĐƯỢC CẮT " + "x" * 600,
     "rating":"10", "like_count":"10", "created_at":"ngày lỗi", "filter_status":"VALID"},
    {"review_id":"b", "comment_text_raw":"", "comment_text":"Giao hàng có khoảng trắng cuối.  ",
     "rating":"2", "like_count":"2", "created_at":"2026-12-06", "filter_status":"SPAM: EMPTY_TEXT"},
    {"review_id":"c", "comment_text_raw":"Văn bản gốc", "comment_text":"Không được ghi đè", 
     "rating":"bad", "like_count":"bad", "created_at":"2025-01-01", "filter_status":"VALID"},
]))''', '''frame = pd.DataFrame(st.session_state.get("fixture", [{"review_id":"one", "product_name":"Tên sản phẩm"}]))''')
        app = AppTest.from_string(script, default_timeout=20).run()
        self.assertFalse(app.exception)
        self.assertEqual(visible_ids(app), ["one"])
        self.assertTrue(any("không có cột trạng thái" in item.value for item in app.caption))
        app.selectbox(key="risk_review_sort_selection").select("Nhiều lượt thích nhất").run()
        self.assertFalse(app.exception)
        app.text_input(key="risk_review_search").set_value("không tồn tại").run()
        self.assertFalse(app.exception)
        self.assertEqual(visible_ids(app), [])
        self.assertEqual(app.session_state.rendered_text, [])


DETAIL_SCRIPT = '''
import json
import pandas as pd
import streamlit as st
import app
from ui.review_workflow import render_review_browser

class Store:
    def __init__(self, **kwargs): pass
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def load_review_followups(self): return pd.DataFrame()

full_text = "Ghi chú dài và giữ nguyên · <b>không diễn giải HTML</b> " + "nguyên văn " * 500
frame = pd.DataFrame([{"comment_text_raw":full_text, "rating":"không rõ"}])
render_review_browser(frame, key="long_review", store_factory=Store)
'''


class ReviewDetailRobustnessTests(unittest.TestCase):
    def test_long_original_comment_without_identity_remains_readable_not_savable(self):
        app = AppTest.from_string(DETAIL_SCRIPT, default_timeout=20).run()
        self.assertFalse(app.exception)
        choice = json.dumps(["missing", 0, ("Ghi chú dài và giữ nguyên · <b>không diễn giải HTML</b> " + "nguyên văn " * 500).strip()], ensure_ascii=False)
        app.selectbox(key="long_review_selected_review").select(choice).run()
        self.assertFalse(app.exception)
        shown = "\n".join(item.value for item in [*app.text, *app.markdown])
        self.assertIn("nguyên văn " * 100, shown)
        self.assertFalse(any(item.label == "Lưu theo dõi" for item in app.button))
        self.assertFalse(any("<b>không diễn giải HTML</b>" in item.value for item in app.markdown))
        self.assertTrue(any("thiếu mã sàn" in item.value for item in app.warning))


if __name__ == "__main__":
    unittest.main()
