"""Review reading/follow-up interactions with a shared in-memory store."""

import json
import unittest

from streamlit.testing.v1 import AppTest


SCRIPT = '''
import pandas as pd
import streamlit as st
from ui.review_workflow import render_review_browser
from src.storage.sql_server_store import FollowupConflictError

class Store:
    def __init__(self, **kwargs):
        pass
    def __enter__(self):
        if st.session_state.get("db_down"):
            raise RuntimeError("private connection failure")
        return self
    def __exit__(self, *args):
        pass
    def load_review_followups(self):
        return pd.DataFrame(list(st.session_state.get("saved", {}).values()))
    def get_review_followup(self, platform, product_id, review_id):
        return st.session_state.get("saved", {}).get(json_key(platform, product_id, review_id))
    def save_review_followup(self, platform, product_id, review_id, status, note, expected_version=0):
        identity=json_key(platform, product_id, review_id)
        current=self.get_review_followup(platform, product_id, review_id)
        if st.session_state.get("save_down"):
            raise RuntimeError("private commit failure")
        if expected_version != (current or {}).get("followup_version", 0):
            raise FollowupConflictError("stale")
        record={"platform": platform, "product_id": product_id, "review_id": review_id,
                "followup_status": status, "followup_note": note,
                "followup_version": expected_version + 1,
                "followup_updated_at": "2026-12-06T09:00:00Z"}
        saved=dict(st.session_state.get("saved", {}))
        saved[identity]=record
        st.session_state.saved=saved
        return record

def json_key(platform, product_id, review_id):
    return "|".join((platform, product_id, review_id))

count=st.session_state.get("row_count", 63)
frame=pd.DataFrame({
    "platform":["tiki"] * count, "product_id":["123"] * count,
    "review_id":[f"r{i}" for i in range(count)],
    "product_name":["Tên sản phẩm"] * count,
    "rating":[1] * count, "created_at":["2026-12-06"] * count,
    "comment_text_raw":["  <script>alert('hi')</script>\\n nguyên văn  "] * count,
})
def opened(platform, product_id):
    st.session_state.opened=(platform,product_id)

if st.session_state.get("show_browser", True):
    matched=render_review_browser(frame, key="audit", store_factory=Store, on_open_product=opened,
                                  can_edit=st.session_state.get("can_edit", True))
    st.session_state.matched_ids=matched.review_id.tolist()
'''


def button(app_test, label):
    return next(item for item in app_test.button if item.label == label)


class ReviewBrowserInteractionTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_string(SCRIPT, default_timeout=15).run()
        self.assertFalse(self.app.exception)

    def open_first(self):
        self.app.selectbox(key="audit_selected_review").select(json.dumps(["tiki", "123", "r0"], ensure_ascii=False)).run()
        self.assertFalse(self.app.exception)

    def test_pagination_is_bounded_resets_on_scope_and_close_keeps_page(self):
        app = self.app
        self.assertEqual(len(app.dataframe[0].value), 25)
        button(app, "Trang sau").click().run()
        self.assertEqual(app.number_input(key="audit_page").value, 2)
        self.assertEqual(len(app.dataframe[0].value), 25)
        app.selectbox(key="audit_selected_review").select(json.dumps(["tiki", "123", "r25"])).run()
        button(app, "Đóng chi tiết").click().run()
        self.assertEqual(app.number_input(key="audit_page").value, 2)
        self.assertEqual(app.selectbox(key="audit_selected_review").value, "")
        app.session_state.row_count = 8
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.number_input(key="audit_page").value, 1)
        self.assertEqual(len(app.dataframe[0].value), 8)
        self.assertTrue(button(app, "Trang sau").disabled)

    def test_detail_renders_raw_text_without_html_and_product_action_keeps_identity(self):
        self.open_first()
        app = self.app
        # Native st.text trims indentation for rendering, without interpreting HTML.
        self.assertTrue(any("<script>alert('hi')</script>\nnguyên văn" in item.value for item in app.text))
        self.assertFalse(any("<script>" in item.value for item in app.markdown))
        button(app, "Xem báo cáo sản phẩm").click().run()
        self.assertEqual(tuple(app.session_state.opened), ("tiki", "123"))

    def test_save_is_confirmed_and_reopening_reads_persisted_status(self):
        self.open_first()
        app = self.app
        app.selectbox(key="audit_followup_status").select("following")
        app.text_area(key="audit_followup_note").input("Gọi lại khách hàng")
        button(app, "Lưu theo dõi").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(any("Đã lưu trạng thái" in item.value for item in app.success))
        self.assertEqual(app.session_state.saved["tiki|123|r0"]["followup_note"], "Gọi lại khách hàng")
        button(app, "Đóng chi tiết").click().run()
        self.open_first()
        self.assertEqual(app.selectbox(key="audit_followup_status").value, "following")
        self.assertEqual(app.text_area(key="audit_followup_note").value, "Gọi lại khách hàng")
        self.assertEqual(app.session_state["audit_editor"]["followup_version"], 1)

    def test_stale_writer_keeps_draft_and_version_until_explicit_reload(self):
        self.open_first()
        app = self.app
        app.text_area(key="audit_followup_note").input("Bản nháp của tôi")
        app.session_state.saved = {"tiki|123|r0": {
            "platform": "tiki", "product_id": "123", "review_id": "r0",
            "followup_status": "reviewed", "followup_note": "Bản của bạn khác",
            "followup_version": 1,
        }}
        button(app, "Lưu theo dõi").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.success)
        self.assertTrue(any("Chưa lưu" in item.value for item in app.warning))
        self.assertEqual(app.text_area(key="audit_followup_note").value, "Bản nháp của tôi")
        self.assertEqual(app.session_state["audit_editor"]["followup_version"], 0)
        self.assertEqual(app.session_state.saved["tiki|123|r0"]["followup_note"], "Bản của bạn khác")
        button(app, "Tải lại bản đã lưu").click().run()
        self.assertEqual(app.text_area(key="audit_followup_note").value, "Bản của bạn khác")
        self.assertEqual(app.session_state["audit_editor"]["followup_version"], 1)

    def test_store_failure_does_not_hide_list_or_claim_saved(self):
        app = self.app
        app.session_state.db_down = True
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.dataframe[0].value), 25)
        self.assertTrue(app.selectbox(key="audit_followup_filter").disabled)
        self.open_first()
        self.assertTrue(button(app, "Lưu theo dõi").disabled)
        self.assertFalse(app.success)
        app.session_state.db_down = False
        button(app, "Tải lại bản đã lưu").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(button(app, "Lưu theo dõi").disabled)

    def test_failed_commit_retains_notes_and_does_not_confirm_success(self):
        self.open_first()
        app = self.app
        app.session_state.save_down = True
        app.text_area(key="audit_followup_note").input("Ghi chú cần giữ")
        button(app, "Lưu theo dõi").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.success)
        self.assertTrue(any("Chưa xác nhận được" in item.value for item in app.error))
        self.assertEqual(app.text_area(key="audit_followup_note").value, "Ghi chú cần giữ")
        self.assertEqual(app.session_state["audit_editor"]["followup_version"], 0)

    def test_unsaved_note_returns_when_the_review_is_opened_again(self):
        self.open_first()
        app = self.app
        app.selectbox(key="audit_followup_status").select("following")
        app.text_area(key="audit_followup_note").input("Gọi lại sau")
        button(app, "Đóng chi tiết").click().run()
        self.assertTrue(any("chưa được lưu" in item.value for item in app.toast))
        self.assertNotIn("saved", app.session_state)
        # Another review does not receive this text.
        app.selectbox(key="audit_selected_review").select(json.dumps(["tiki", "123", "r1"])).run()
        self.assertEqual(app.text_area(key="audit_followup_note").value, "")
        self.open_first()
        self.assertEqual(app.text_area(key="audit_followup_note").value, "Gọi lại sau")
        self.assertEqual(app.selectbox(key="audit_followup_status").value, "following")
        self.assertTrue(any("nhập dở" in item.value for item in app.info))
        button(app, "Lưu theo dõi").click().run()
        self.assertEqual(app.session_state.saved["tiki|123|r0"]["followup_note"], "Gọi lại sau")
        button(app, "Đóng chi tiết").click().run()
        self.assertFalse(app.toast)
        self.open_first()
        self.assertFalse(any("nhập dở" in item.value for item in app.info))

    def test_kept_note_still_detects_a_change_made_by_somebody_else(self):
        self.open_first()
        app = self.app
        app.text_area(key="audit_followup_note").input("Bản nháp của tôi").run()
        button(app, "Đóng chi tiết").click().run()
        app.session_state.saved = {"tiki|123|r0": {
            "platform": "tiki", "product_id": "123", "review_id": "r0",
            "followup_status": "reviewed", "followup_note": "Bản của bạn khác", "followup_version": 1,
        }}
        self.open_first()
        button(app, "Lưu theo dõi").click().run()
        self.assertTrue(any("Chưa lưu" in item.value for item in app.warning))
        self.assertEqual(app.session_state.saved["tiki|123|r0"]["followup_note"], "Bản của bạn khác")
        self.assertEqual(app.text_area(key="audit_followup_note").value, "Bản nháp của tôi")

    def test_unsaved_note_survives_leaving_the_screen(self):
        self.open_first()
        app = self.app
        app.text_area(key="audit_followup_note").input("Đang viết dở").run()
        app.session_state.show_browser = False
        app.run()
        app.session_state.show_browser = True
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.text_area(key="audit_followup_note").value, "Đang viết dở")

    def test_view_only_account_reads_followups_without_any_way_to_change_them(self):
        app = self.app
        app.session_state.can_edit = False
        app.session_state.saved = {"tiki|123|r0": {
            "platform": "tiki", "product_id": "123", "review_id": "r0",
            "followup_status": "following", "followup_note": "Chờ kiểm tra lô hàng", "followup_version": 1,
        }}
        app.run()
        self.open_first()
        self.assertTrue(any("Cần theo dõi" in item.value for item in app.caption))
        self.assertTrue(any("Chờ kiểm tra lô hàng" in item.value for item in app.text))
        self.assertFalse(app.text_area)
        self.assertFalse(any(item.label in ("Lưu theo dõi", "Theo dõi", "Tải lại bản đã lưu") for item in app.button))

    def test_changing_page_scrolls_to_the_list_once(self):
        app = self.app

        def scripts():
            return [item for item in app.main if "scrollIntoView" in str(getattr(item, "proto", ""))]
        self.assertFalse(scripts())
        button(app, "Trang sau").click().run()
        self.assertTrue(scripts())
        app.run()
        self.assertFalse(scripts())
        app.number_input(key="audit_page").set_value(3).run()
        self.assertTrue(scripts())

    def test_returned_download_scope_is_all_pages_and_obeys_status_filter(self):
        app = self.app
        self.assertEqual(len(app.session_state.matched_ids), 63)
        button(app, "Trang sau").click().run()
        self.assertEqual(len(app.session_state.matched_ids), 63)
        app.session_state.saved = {"tiki|123|r0": {
            "platform": "tiki", "product_id": "123", "review_id": "r0",
            "followup_status": "following", "followup_note": "Đang kiểm tra",
            "followup_version": 1,
        }}
        app.selectbox(key="audit_followup_filter").select("following").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.matched_ids, ["r0"])
        self.assertEqual(app.number_input(key="audit_page").value, 1)

    def test_page_and_detail_survive_leaving_the_screen_and_returning(self):
        app = self.app
        button(app, "Trang sau").click().run()
        choice = json.dumps(["tiki", "123", "r25"])
        app.selectbox(key="audit_selected_review").select(choice).run()
        app.selectbox(key="audit_followup_status").select("following")
        app.text_area(key="audit_followup_note").input("Đã lưu trước khi chuyển trang")
        button(app, "Lưu theo dõi").click().run()
        app.session_state.show_browser = False
        app.run()
        self.assertFalse(app.selectbox)
        app.session_state.show_browser = True
        app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.number_input(key="audit_page").value, 2)
        self.assertEqual(app.selectbox(key="audit_selected_review").value, choice)
        self.assertEqual(app.selectbox(key="audit_followup_status").value, "following")
        self.assertEqual(app.text_area(key="audit_followup_note").value, "Đã lưu trước khi chuyển trang")

    def test_save_refreshes_status_filter_and_download_even_when_row_disappears(self):
        app = self.app
        app.session_state.saved = {"tiki|123|r0": {
            "platform": "tiki", "product_id": "123", "review_id": "r0",
            "followup_status": "following", "followup_note": "Cần xem lại",
            "followup_version": 1,
        }}
        app.selectbox(key="audit_followup_filter").select("following").run()
        self.open_first()
        app.selectbox(key="audit_followup_status").select("reviewed")
        button(app, "Lưu theo dõi").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state.saved["tiki|123|r0"]["followup_status"], "reviewed")
        self.assertEqual(app.session_state.matched_ids, [])
        self.assertFalse(app.dataframe)
        self.assertTrue(any("Đã lưu trạng thái" in item.value for item in app.success))


if __name__ == "__main__":
    unittest.main()
