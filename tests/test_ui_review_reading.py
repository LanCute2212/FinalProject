"""Reading aids for the seller lists: reasons, previews, cards, tables and suggestions."""

import unittest

import pandas as pd
from streamlit.testing.v1 import AppTest

from ui.filters import product_catalog, product_label_parts
from ui.presentation import OVERALL_COLUMN, REASON_COLUMN, review_table_data, review_table_style
from ui.review_workflow import (
    _review_card_html, _screen_table, attention_reason, listing_csv, review_preview, review_reasons, short_customer,
)


def row(**values):
    return {"platform": "tiki", "product_id": "p1", "review_id": "r1", "rating": 5, "sentiment_predicted": "positive",
            "sentiment_status": "predicted", "unfavorable_source": "", "rating_text_contradiction": "NONE", **values}


class ReasonAndPreviewTests(unittest.TestCase):
    def test_reason_names_the_topic_or_the_exact_star_mismatch(self):
        cases = (
            (row(unfavorable_source="Cảm xúc chung · Đóng gói · Giao hàng"), "có lời chê về đóng gói, giao hàng"),
            (row(unfavorable_source="Cảm xúc chung", sentiment_predicted="mixed"), "nội dung vừa khen vừa chê"),
            (row(unfavorable_source="Cảm xúc chung", sentiment_predicted="negative",
                 rating_text_contradiction="HIGH_RATING_WITH_NEGATIVE_SIGNAL"), "chấm 5 sao nhưng nội dung chung là lời chê"),
            (row(rating=1, rating_text_contradiction="LOW_RATING_WITH_POSITIVE_SIGNAL"), "chấm 1 sao nhưng nội dung có lời khen"),
            (row(rating=2), "khách chấm 2 sao"),
            (row(), ""),
        )
        for data, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(attention_reason(data), expected)

    def test_preview_ends_after_a_whole_word_or_sentence(self):
        self.assertEqual(review_preview("Hàng tốt."), "Hàng tốt.")
        words = review_preview("nguyên văn " * 60, 100)
        self.assertRegex(words, r"(nguyên|văn)…$")
        self.assertLessEqual(len(words), 101)
        self.assertEqual(review_preview("a" * 60 + ". " + "từ " * 40, 100), "a" * 60 + "…")
        self.assertEqual(review_preview("x" * 500, 100), "x" * 100 + "…")

    def test_customer_name_is_short_on_screen_and_in_the_download(self):
        self.assertEqual(short_customer("Nguyễn Văn An"), "An N. V.")
        self.assertEqual(short_customer(None), "Khách hàng")
        frame = pd.DataFrame([row(reviewer_name="Nguyễn Văn An", comment_text_raw="Tốt", sentiment_display="Tích cực",
                                  sentiment_source="trained_model", loai_tin_hieu="Có ý tiêu cực", followup_status="unseen",
                                  created_at="2026-01-01")])
        columns = ["loai_tin_hieu", "sentiment_display", "sentiment_source", "created_at", "reviewer_name", "rating", "comment_text_raw"]
        table = review_table_data(_screen_table(frame, columns, "attention_reviews"))
        self.assertEqual(list(table.columns), ["Nội dung nhận xét", OVERALL_COLUMN, "Số sao", "Ngày đánh giá",
                                               REASON_COLUMN, "Khách hàng", "Trạng thái đọc"])
        self.assertEqual(table["Khách hàng"].tolist(), ["An N. V."])
        self.assertIn("background-color", review_table_style(table).to_html())
        exported = listing_csv(frame, columns).decode("utf-8-sig")
        self.assertNotIn("Nguyễn", exported)
        self.assertEqual(frame["reviewer_name"].tolist(), ["Nguyễn Văn An"])
        for text in ("An N. V.", "Nguồn gán nhãn", "Mô hình tiêu chuẩn", "Nguồn ý tiêu cực"):
            self.assertIn(text, exported)

    def test_detail_reasons_are_short_sentences_about_this_review(self):
        self.assertEqual(review_reasons(row(unfavorable_source="Cảm xúc chung · Đóng gói", sentiment_predicted="mixed")),
                         ["Nội dung chung vừa khen vừa chê.", "Có lời chê về đóng gói."])

    def test_card_marks_read_reviews_and_escapes_customer_text(self):
        html = _review_card_html(row(followup_status="reviewed", comment_text_raw="<script>x</script>"))
        self.assertIn("is-reviewed", html)
        self.assertIn(">Đã xem<", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("Từ 5 lượt thích", _review_card_html(row(like_count=60)))

    def test_product_label_is_split_without_losing_a_duplicate_suffix(self):
        catalog = product_catalog(pd.DataFrame({"platform": ["tiki", "tiki", "shopee"], "product_id": ["1", "2", "3"],
                                                "product_name": ["Trùng tên", "Trùng tên", "Áo"]}))
        parts = {product_label_parts(key, label) for key, label in catalog.items()}
        self.assertEqual(parts, {("Trùng tên · mã 1", "Tiki"), ("Trùng tên · mã 2", "Tiki"), ("Áo", "Shopee")})


CARDS = '''
import pandas as pd
import streamlit as st
from src.storage.sql_server_store import FollowupConflictError
from ui.review_workflow import render_review_browser

class Store:
    def __init__(self, **kwargs): pass
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def load_review_followups(self): return pd.DataFrame(list(st.session_state.get("saved", {}).values()))
    def get_review_followup(self, platform, product_id, review_id): return st.session_state.get("saved", {}).get(review_id)
    def save_review_followup(self, platform, product_id, review_id, status, note, expected_version=0):
        if st.session_state.get("conflict"): raise FollowupConflictError("stale")
        record = {"platform": platform, "product_id": product_id, "review_id": review_id, "followup_status": status,
                  "followup_note": note, "followup_version": expected_version + 1}
        st.session_state.saved = {**st.session_state.get("saved", {}), review_id: record}
        return record

frame = pd.DataFrame({"platform": ["tiki"] * 2, "product_id": ["p"] * 2, "review_id": ["a", "b"], "rating": [1, 2],
                      "product_name": ["Tên"] * 2, "comment_text_raw": ["Một", "Hai"], "created_at": ["2026-01-01"] * 2})
render_review_browser(frame, key="attention_reviews", store_factory=Store)
'''


class CardActionTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_string(CARDS, default_timeout=20)
        self.app.session_state.saved = {"a": {"platform": "tiki", "product_id": "p", "review_id": "a",
                                              "followup_status": "unseen", "followup_note": "Giữ lại", "followup_version": 4}}
        self.app.run()
        self.assertFalse(self.app.exception)

    def buttons(self, label):
        return [item for item in self.app.button if item.label == label]

    def test_follow_and_unfollow_keep_the_note_and_the_version_chain(self):
        self.assertEqual(len(self.buttons("Đọc đầy đủ")), 2)
        self.buttons("Theo dõi")[0].click().run()
        self.assertFalse(self.app.exception)
        saved = self.app.session_state.saved["a"]
        self.assertEqual((saved["followup_status"], saved["followup_note"], saved["followup_version"]), ("following", "Giữ lại", 5))
        self.buttons("Bỏ theo dõi")[0].click().run()
        saved = self.app.session_state.saved["a"]
        self.assertEqual((saved["followup_status"], saved["followup_note"], saved["followup_version"]), ("reviewed", "Giữ lại", 6))
        self.assertFalse(self.buttons("Bỏ theo dõi"))

    def test_conflict_is_reported_and_nothing_is_claimed_saved(self):
        self.app.session_state.conflict = True
        self.buttons("Theo dõi")[0].click().run()
        self.assertFalse(self.app.exception)
        self.assertIn("Chưa lưu", self.app.error[0].value)
        self.assertEqual(self.app.session_state.saved["a"]["followup_version"], 4)

    def test_picker_is_only_offered_beside_the_table(self):
        keys = lambda: {item.key for item in self.app.selectbox}
        self.assertNotIn("attention_reviews_selected_review", keys())
        self.app.toggle(key="attention_reviews_show_table").set_value(True).run()
        self.assertFalse(self.app.exception)
        self.assertIn("attention_reviews_selected_review", keys())
        self.assertFalse(self.buttons("Đọc đầy đủ"))


SUGGESTIONS = '''
from unittest.mock import patch
import pandas as pd
import streamlit as st
import app

counts = st.session_state.get("counts", {"A": (40, 30), "B": (20, 10)})
frame = pd.DataFrame([{"review_id": f"{name}{i}", "platform": "tiki", "product_id": name, "product_name": f"Sản phẩm {name}",
                       "category": st.session_state.get("category", name), "rating": 5, "is_valid_for_analysis": True,
                       "rating_text_contradiction": "HIGH_RATING_WITH_NEGATIVE_SIGNAL" if i < st.session_state.get("mismatched", {}).get(name, 0) else "",
                       "like_count": 0, "comment_text_raw": "x", "sentiment_status": "predicted",
                       "sentiment_predicted": "negative" if i < bad else "positive"}
                      for name, (total, bad) in counts.items() for i in range(total)])
if st.session_state.get("mode") == "alerts":
    app.render_risk_alerts(frame, {})
else:
    app.render_product_suggestions(frame)
'''


class ScopeSummaryTests(unittest.TestCase):
    def run_app(self, **state):
        app = AppTest.from_string(SUGGESTIONS, default_timeout=20)
        for key, value in state.items():
            app.session_state[key] = value
        app.run()
        self.assertFalse(app.exception)
        return "\n".join(item.value for item in app.markdown)

    def test_two_suggestions_never_show_the_same_product(self):
        text = self.run_app()
        self.assertEqual((text.count("<h3>Sản phẩm A</h3>"), text.count("<h3>Sản phẩm B</h3>")), (1, 1))
        self.assertIn("cao thứ hai", text)
        self.assertIn("Cũng là sản phẩm có tỷ lệ ý tiêu cực cao nhất: 75,0%", text)
        self.assertIn("Chiếm 66,7% đánh giá đang xem", text)
        self.assertIn("Tỷ lệ có ý tiêu cực cao nhất<", self.run_app(counts={"A": (40, 10), "B": (20, 20)}))

    def test_small_samples_are_not_suggested_by_rate(self):
        text = self.run_app(counts={"A": (40, 10), "B": (5, 5), "C": (20, 0)})
        self.assertNotIn("<h3>Sản phẩm B</h3>", text)
        self.assertIn("<h3>Sản phẩm C</h3>", text)
        text = self.run_app(counts={"A": (5, 3), "B": (4, 4)})
        self.assertEqual(text.count("<h3>"), 1)
        self.assertIn("Nhiều đánh giá nhất", text)

    def test_more_suggestions_cover_mismatched_stars_and_praise(self):
        text = self.run_app(counts={"A": (50, 5), "B": (20, 18), "C": (20, 1), "D": (20, 0)}, mismatched={"C": 8, "B": 9})
        cards = [part.split("</div>")[-1] for part in text.split('<div class="product-suggestion">')[1:]]
        self.assertEqual(len(cards), 4)
        self.assertRegex(text, r"Số sao hay lệch với nội dung</span><h3>Sản phẩm C</h3>")
        self.assertIn("40,0% lệch số sao", text)
        self.assertRegex(text, r"Được khen nhiều</span><h3>Sản phẩm D</h3>")
        self.assertIn("100,0% chỉ có lời khen", text)

    def test_single_category_is_not_called_the_worst_one(self):
        self.assertIn("Ngành hàng nên đọc đánh giá trước", self.run_app(mode="alerts"))
        self.assertNotIn("Ngành hàng nên đọc đánh giá trước", self.run_app(mode="alerts", category="Một ngành"))


if __name__ == "__main__":
    unittest.main()
