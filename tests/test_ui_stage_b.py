"""Seller navigation and shared filter interactions, with isolated in-memory data."""

import os
from unittest.mock import patch
import json
import unittest
from datetime import date

from streamlit.testing.v1 import AppTest


def setUpModule():
    """These screens are tested without accounts, also on a computer where login is on."""
    login_off = patch.dict(os.environ, {"CVA_AUTH_ENABLED": "0"})
    login_off.start()
    unittest.addModuleCleanup(login_off.stop)


SCRIPT = '''
from contextlib import ExitStack
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app

frame = pd.DataFrame({
    "review_id": ["a", "b", "c", "d", "e"],
    "product_id": ["p1", "p2", "p1", "p1", "sample"],
    "platform": ["tiki", "tiki", "shopee", "tiki", "mock_test"],
    "product_name": ["Tên trùng", "Tên trùng", "Tên trùng", "Tên trùng", "Sản phẩm mẫu"],
    "category": ["Gia dụng"] * 5,
    "created_at": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", None, "2026-01-01"]),
    "rating": [1, 5, 3, 4, 5],
    "is_valid_for_analysis": [True, True, True, True, True],
})
def capture(view, *args, **kwargs):
    st.session_state.rendered = view.review_id.tolist()
def collect(*args, **kwargs):
    st.write("Trang thêm dữ liệu")
def management(*args, **kwargs):
    st.write("Trang quản trị")

with ExitStack() as stack:
    stack.enter_context(patch.object(app, "load_data", return_value=frame))
    stack.enter_context(patch.object(app, "_classify_dashboard_reviews", side_effect=lambda data: data))
    for name in ("render_overview_landscape", "render_absa_product", "render_risk_attention", "render_risk_explorer"):
        stack.enter_context(patch.object(app, name, side_effect=capture))
    for name in ("render_overview_category", "render_overview_platform", "render_absa_matrix", "render_risk_alerts"):
        stack.enter_context(patch.object(app, name))
    stack.enter_context(patch.object(app, "render_crawler", side_effect=collect))
    stack.enter_context(patch.object(app, "render_research_lab", side_effect=management))
    stack.enter_context(patch.object(app, "render_research_labeling", side_effect=management))
    app.main()
'''


def submit(app_test, label="Áp dụng"):
    return next(button for button in app_test.button if button.label == label).click().run()


class SellerScopeInteractionTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_string(SCRIPT, default_timeout=20).run()
        self.assertFalse(self.app.exception)

    def test_draft_apply_navigation_and_reset_share_one_product(self):
        app_test = self.app
        original = app_test.session_state["rendered"]
        key = json.dumps(["tiki", "id", "p1"], ensure_ascii=False)
        app_test.selectbox(key="scope_product").select(key)
        self.assertEqual(app_test.session_state["rendered"], original)
        submit(app_test)
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.session_state["rendered"], ["a", "d"])
        app_test.radio(key="seller_page").set_value("Sản phẩm").run()
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.session_state["rendered"], ["a", "d"])
        self.assertFalse(any("absa_product" in str(widget.key) for widget in app_test.selectbox))
        app_test.radio(key="seller_page").set_value("Thêm đánh giá").run()
        self.assertFalse(app_test.exception)
        self.assertFalse(app_test.get("form"))
        app_test.radio(key="seller_page").set_value("Tất cả đánh giá").run()
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.selectbox(key="scope_product").value, key)
        self.assertEqual(app_test.session_state["rendered"], ["a", "d"])
        submit(app_test, "Đặt lại")
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.selectbox(key="scope_product").value, "")
        self.assertEqual(app_test.session_state["rendered"], ["a", "b", "c", "d"])

    def test_date_range_is_inclusive_and_partial_range_does_not_apply(self):
        app_test = self.app
        app_test.selectbox(key="scope_period").select("Chọn khoảng ngày")
        app_test.date_input(key="scope_dates").set_value((date(2026, 1, 1),))
        submit(app_test)
        self.assertFalse(app_test.exception)
        self.assertTrue(app_test.warning)
        self.assertEqual(app_test.session_state["rendered"], ["a", "b", "c", "d"])
        app_test.date_input(key="scope_dates").set_value((date(2026, 1, 1), date(2026, 1, 2)))
        submit(app_test)
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.session_state["rendered"], ["a", "b"])
        self.assertTrue(any("thiếu ngày" in caption.value for caption in app_test.caption))

    def test_new_dates_apply_without_changing_period_and_all_time_clears_them(self):
        app_test = self.app
        app_test.date_input(key="scope_dates").set_value((date(2026, 1, 1), date(2026, 1, 2)))
        submit(app_test)
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.session_state["rendered"], ["a", "b"])
        self.assertEqual(app_test.selectbox(key="scope_period").value, "Chọn khoảng ngày")
        app_test.selectbox(key="scope_period").select("Tất cả thời gian")
        submit(app_test)
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.session_state["rendered"], ["a", "b", "c", "d"])
        self.assertFalse(app_test.date_input(key="scope_dates").value)

    def test_conflicting_product_and_platform_can_be_reset(self):
        app_test = self.app
        key = json.dumps(["tiki", "id", "p1"], ensure_ascii=False)
        app_test.selectbox(key="scope_product").select(key)
        app_test.selectbox(key="scope_platform").select("shopee")
        submit(app_test)
        self.assertFalse(app_test.exception)
        self.assertTrue(any("Không có đánh giá phù hợp" in item.value for item in app_test.info))
        submit(app_test, "Đặt lại")
        self.assertFalse(app_test.exception)
        self.assertEqual(app_test.session_state["rendered"], ["a", "b", "c", "d"])

    def test_filter_values_are_sent_on_every_run_for_a_form_drawn_later(self):
        app_test = self.app
        app_test.radio(key="seller_page").set_value("Đánh giá cần chú ý").run()
        self.assertFalse(app_test.exception)
        # The closed filter has not been drawn yet. Without the resend it opens unticked.
        for _ in range(2):
            box = app_test.checkbox(key="scope_valid_only")
            self.assertTrue(box.proto.set_value)
            self.assertTrue(box.proto.value)
            app_test.run()

    def test_scope_chips_always_name_product_platform_time_and_content(self):
        app_test = self.app
        chips = lambda: next(item.value for item in app_test.markdown if "scope-chips" in item.value)
        for text in ("Tất cả sản phẩm", "Tất cả sàn", "Tất cả thời gian", "Đủ nội dung phân tích"):
            self.assertIn(f">{text}<", chips())
        app_test.selectbox(key="scope_product").select(json.dumps(["tiki", "id", "p2"], ensure_ascii=False))
        submit(app_test)
        self.assertFalse(app_test.exception)
        self.assertEqual(chips().count('class="scope-chip"'), 4)
        self.assertIn(">Tiki<", chips())

    def test_management_is_separate_and_seller_navigation_closes_it(self):
        app_test = self.app
        self.assertEqual(app_test.radio(key="seller_page").options,
                         ["Tổng quan", "Sản phẩm", "Đánh giá cần chú ý", "Tất cả đánh giá", "Thêm đánh giá"])
        app_test.checkbox(key="admin_mode").check().run()
        self.assertFalse(app_test.exception)
        self.assertFalse(app_test.get("form"))
        self.assertTrue(app_test.sidebar.checkbox(key="admin_mode").value)
        app_test.radio(key="seller_page").set_value("Đánh giá cần chú ý").run()
        self.assertFalse(app_test.exception)
        self.assertFalse(app_test.checkbox(key="admin_mode").value)
        self.assertEqual(app_test.session_state["rendered"], ["a", "b", "c", "d"])


if __name__ == "__main__":
    unittest.main()
