"""Complete navigation from charts to evidence and back, without external I/O."""

import os
from unittest.mock import patch
import json
import unittest

from streamlit.testing.v1 import AppTest


def setUpModule():
    """These screens are tested without accounts, also on a computer where login is on."""
    login_off = patch.dict(os.environ, {"CVA_AUTH_ENABLED": "0"})
    login_off.start()
    unittest.addModuleCleanup(login_off.stop)


SCRIPT = '''
from contextlib import ExitStack
from unittest.mock import Mock, patch
import json
import pandas as pd
import streamlit as st
import app

frame = pd.DataFrame({
    "platform": ["tiki", "tiki", "tiki", "shopee"],
    "product_id": ["123", "123", "456", "123"],
    "review_id": ["a", "b", "c", "a"],
    "product_name": ["Sản phẩm A", "Sản phẩm A", "Sản phẩm B", "Sản phẩm C"],
    "category": ["Gia dụng"] * 4, "rating": [1, 5, 3, 4],
    "created_at": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"]),
    "comment_text_raw": ["giao hàng chậm", "sản phẩm tốt", "giá bình thường", "giao hàng tốt"],
    "like_count": [7, 0, 0, 0], "is_valid_for_analysis": [True] * 4,
    "filter_status": ["VALID"] * 4,
    "sentiment_predicted": ["negative", "positive", "mixed", "positive"],
})
def browser(rows, columns=None, *, key):
    st.session_state["rendered_ids"] = list(zip(rows.platform, rows.product_id, rows.review_id))
    st.session_state["rendered_key"] = key
    if not rows.empty:
        first = rows.iloc[0]
        st.button("Mở báo cáo từ đánh giá", on_click=app.open_review_product, args=(first.platform, first.product_id))
    return rows

st.button("Mở sản phẩm vừa thu thập giả lập", on_click=app.open_collected_product, args=("tiki", "456"))
loader = Mock(return_value=frame)
loader.clear = Mock()
with ExitStack() as stack:
    stack.enter_context(patch.object(app, "load_data", loader))
    stack.enter_context(patch.object(app, "_classify_dashboard_reviews", side_effect=lambda rows: rows.copy()))
    stack.enter_context(patch.object(app, "render_review_browser", side_effect=browser))
    stack.enter_context(patch.object(app, "render_crawler"))
    stack.enter_context(patch.object(app, "render_absa_matrix"))
    stack.enter_context(patch.object(app, "load_aspects", return_value={"delivery": ["giao hàng"], "price": ["giá"]}))
    app.main()
'''


def click(app, key):
    app.button(key=key).click().run()
    assert not app.exception
    return app


class EvidenceNavigationTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_string(SCRIPT, default_timeout=20).run()
        self.assertFalse(self.app.exception)

    def test_chart_opens_exact_rows_and_back_preserves_product_scope(self):
        app = self.app
        product_key = json.dumps(["tiki", "id", "123"], ensure_ascii=False)
        app.selectbox(key="scope_product").select(product_key)
        next(button for button in app.button if button.label == "Áp dụng").click().run()
        click(app, "overview_aspects_open_evidence")
        self.assertEqual(app.radio(key="seller_page").value, "Tất cả đánh giá")
        self.assertEqual(app.session_state["rendered_ids"], [("tiki", "123", "a")])
        self.assertEqual(app.session_state["review_evidence"]["value"], "delivery")
        self.assertEqual(app.selectbox(key="scope_product").value, product_key)
        click(app, "back_from_evidence")
        self.assertEqual(app.radio(key="seller_page").value, "Tổng quan")
        self.assertEqual(app.selectbox(key="scope_product").value, product_key)

    def test_open_product_from_evidence_then_back_restores_evidence_list(self):
        app = self.app
        click(app, "overview_sentiments_open_evidence")
        self.assertEqual(app.session_state["rendered_ids"], [("tiki", "123", "a")])
        next(button for button in app.button if button.label == "Mở báo cáo từ đánh giá").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.radio(key="seller_page").value, "Sản phẩm")
        self.assertEqual(app.session_state["rendered_ids"], [("tiki", "123", "a"), ("tiki", "123", "b")])
        click(app, "back_from_product")
        self.assertEqual(app.radio(key="seller_page").value, "Tất cả đánh giá")
        self.assertEqual(app.session_state["review_evidence"]["kind"], "sentiment")
        self.assertEqual(app.session_state["rendered_ids"], [("tiki", "123", "a")])

    def test_clear_or_manual_navigation_removes_evidence_without_resetting_scope(self):
        app = self.app
        click(app, "overview_aspects_open_evidence")
        self.assertEqual(len(app.session_state["rendered_ids"]), 2)
        click(app, "clear_evidence")
        self.assertEqual(len(app.session_state["rendered_ids"]), 4)
        self.assertNotIn("review_evidence", app.session_state)
        app.radio(key="seller_page").set_value("Tổng quan").run()
        click(app, "overview_sentiments_open_evidence")
        app.radio(key="seller_page").set_value("Đánh giá cần chú ý").run()
        self.assertFalse(app.exception)
        self.assertNotIn("review_evidence", app.session_state)

    def test_collected_product_opens_exact_platform_and_includes_unprepared_rows(self):
        app = self.app
        click(app, "overview_sentiments_open_evidence")
        next(button for button in app.button if button.label == "Mở sản phẩm vừa thu thập giả lập").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.radio(key="seller_page").value, "Sản phẩm")
        self.assertEqual(app.session_state["rendered_ids"], [("tiki", "456", "c")])
        self.assertFalse(app.checkbox(key="scope_valid_only").value)
        self.assertEqual(app.session_state["review_scope"]["dates"], ())
        self.assertNotIn("review_evidence", app.session_state)


if __name__ == "__main__":
    unittest.main()
