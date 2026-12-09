import io
import unittest

import pandas as pd

from ui.charts import chart_sentiment_distribution
from ui.presentation import (
    display_review_table,
    format_date,
    format_number,
    review_csv_bytes,
    review_table_columns,
    review_table_data,
    review_table_style,
    status_label_vn,
)


class PresentationFormattingTests(unittest.TestCase):
    def test_numbers_use_vietnamese_separators_without_treating_missing_as_zero(self):
        self.assertEqual(format_number(20644), "20.644")
        self.assertEqual(format_number(4.378, 2), "4,38")
        self.assertEqual(format_number(-12345.6, 1), "-12.345,6")
        self.assertEqual(format_number(0), "0")
        self.assertEqual(format_number(1234567890123456789), "1.234.567.890.123.456.789")
        for value in (None, pd.NA, float("nan"), float("inf"), "not a number"):
            with self.subTest(value=value):
                self.assertEqual(format_number(value), "Chưa có thông tin")

    def test_dates_include_day_month_year_and_missing_state(self):
        self.assertEqual(format_date("2026-12-06T09:30:00"), "06/12/2026")
        self.assertEqual(format_date("06/12/2026"), "06/12/2026")
        self.assertEqual(format_date("2026-12-06T18:00:00Z"), "07/12/2026")
        for value in (None, pd.NaT, "", "invalid"):
            with self.subTest(value=value):
                self.assertEqual(format_date(value), "Chưa có ngày")

    def test_status_codes_are_readable_and_unknown_codes_are_hidden(self):
        self.assertEqual(status_label_vn("VALID"), "Đủ điều kiện phân tích")
        self.assertEqual(status_label_vn("SPAM: EMPTY_TEXT"), "Không có nội dung")
        self.assertEqual(status_label_vn("DUPLICATE_REVIEW"), "Đánh giá trùng")
        self.assertEqual(status_label_vn("new_internal_status"), "Cần kiểm tra")
        self.assertEqual(status_label_vn(None), "Chưa xác định")


class ReviewDisplayTests(unittest.TestCase):
    def test_display_translates_metadata_but_preserves_customer_content_and_ids(self):
        frame = pd.DataFrame({
            "review_id": ["0000123456789"],
            "product_name": ["LOCK&LOCK - English product name"],
            "platform": ["tiki"],
            "created_at": [pd.Timestamp("2026-12-06")],
            "rating": [4],
            "like_count": [1234],
            "comment_text_raw": ["good quality, tôi rất thích!"],
            "comment_text": ["do not show twice"],
            "comment_text_segmented": ["internal_segmented"],
            "raw_payload": ["internal source object"],
            "filter_status": ["VALID"],
            "is_duplicate": [False],
            "sentiment_manual": ["positive"],
            "sentiment_name": ["Tích cực"],
            "aspects_manual": ["quality, delivery"],
            "aspect_quality": [1],
            "aspect_quality_matches": ["chất lượng"],
        })
        original = frame.copy(deep=True)
        display = display_review_table(frame)
        self.assertEqual(display.at[0, "Mã đánh giá"], "0000123456789")
        self.assertEqual(display.at[0, "Sản phẩm"], original.at[0, "product_name"])
        self.assertEqual(display.at[0, "Nội dung nhận xét"], original.at[0, "comment_text_raw"])
        self.assertEqual(display.at[0, "Ngày đánh giá"], "06/12/2026")
        self.assertEqual(display.at[0, "Lượt thích"], "1.234")
        self.assertEqual(display.at[0, "Đánh giá trùng"], "Không")
        self.assertEqual(display.at[0, "Cảm xúc do người gán nhãn"], "Tích cực")
        self.assertEqual(display.at[0, "Nhóm theo số sao"], "4–5 sao")
        self.assertEqual(display.at[0, "Nội dung do người gán nhãn"], "Chất lượng, Giao hàng")
        self.assertEqual(display.at[0, "Nhắc đến Chất lượng"], "Có")
        self.assertNotIn("raw_payload", display.columns)
        self.assertNotIn("comment_text_segmented", display.columns)
        self.assertEqual(list(display.columns).count("Nội dung nhận xét"), 1)
        pd.testing.assert_frame_equal(frame, original)

    def test_display_boolean_strings_do_not_turn_false_into_true(self):
        frame = pd.DataFrame({"is_valid_for_analysis": [True, "False", 0, 1, None]})
        values = display_review_table(frame)["Đủ điều kiện phân tích"].tolist()
        self.assertEqual(values, ["Có", "Không", "Không", "Có", "Chưa xác định"])

    def test_unknown_columns_receive_unique_readable_headings(self):
        frame = pd.DataFrame({"new_internal_flag": [3], "another_flag": [4]})
        display = display_review_table(frame)
        self.assertEqual(list(display.columns), ["Thông tin bổ sung", "Thông tin bổ sung (2)"])

    def test_download_uses_same_display_values_and_utf8_bom(self):
        frame = pd.DataFrame({
            "created_at": ["2026-12-06"], "rating": [4.5],
            "filter_status": ["SPAM: EMPTY_TEXT"], "comment_text_raw": ["giữ nguyên, nội dung"],
        })
        content = review_csv_bytes(frame)
        self.assertTrue(content.startswith(b"\xef\xbb\xbf"))
        parsed = pd.read_csv(io.BytesIO(content), dtype=str, encoding="utf-8-sig")
        pd.testing.assert_frame_equal(parsed, display_review_table(frame))

    def test_empty_frame_preserves_readable_schema(self):
        display = display_review_table(pd.DataFrame(columns=["review_id", "created_at", "rating"]))
        self.assertTrue(display.empty)
        self.assertEqual(list(display.columns), ["Mã đánh giá", "Ngày đánh giá", "Số sao"])

    def test_charts_preserve_values_while_using_vietnamese_numbers(self):
        frame = pd.DataFrame({"Số lượng đánh giá": [1234, 0, 56]}, index=["Tiêu cực", "Trung tính", "Tích cực"])
        figure = chart_sentiment_distribution(frame, rating_groups=True)
        self.assertEqual(figure.layout.separators, ",.")
        self.assertEqual(list(figure.data[0].y), [1234, 0, 56])
        self.assertEqual(figure.data[0].text[0], "1.234 (95,7%)")


class SortableReviewTableTests(unittest.TestCase):
    def test_native_table_keeps_numbers_numeric_and_identifiers_exact(self):
        frame = pd.DataFrame({
            "review_id": ["0002", "0010", "0100"],
            "like_count": [2, 10, 100],
            "rating": [5, 1, 3],
            "comment_text_raw": ["two", "ten", "hundred"],
        })
        original = frame.copy(deep=True)
        table = review_table_data(frame)
        self.assertTrue(pd.api.types.is_numeric_dtype(table["Lượt thích"]))
        self.assertEqual(table.sort_values("Lượt thích")["Mã đánh giá"].tolist(), ["0002", "0010", "0100"])
        self.assertEqual(table.sort_values("Số sao")["Mã đánh giá"].tolist(), ["0010", "0100", "0002"])
        self.assertEqual(table["Nội dung nhận xét"].tolist(), ["two", "ten", "hundred"])
        pd.testing.assert_frame_equal(frame, original)

    def test_date_sorting_uses_local_datetimes_instead_of_day_strings(self):
        frame = pd.DataFrame({
            "review_id": ["late", "early", "offset", "missing", "invalid"],
            "created_at": ["2026-02-01", "02/01/2026", "2026-01-31T18:00:00Z", None, "invalid"],
        })
        table = review_table_data(frame)
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(table["Ngày đánh giá"]))
        self.assertEqual(table.sort_values("Ngày đánh giá")["Mã đánh giá"].tolist(),
                         ["early", "late", "offset", "missing", "invalid"])
        self.assertEqual(table.loc[2, "Ngày đánh giá"], pd.Timestamp("2026-02-01 01:00:00"))
        self.assertTrue(pd.isna(table.loc[3, "Ngày đánh giá"]))
        self.assertTrue(pd.isna(table.loc[4, "Ngày đánh giá"]))

    def test_numeric_text_is_typed_but_status_flags_keep_vietnamese_labels(self):
        frame = pd.DataFrame({
            "like_count": ["10", "2", None, "invalid"],
            "filter_status": ["VALID"] * 4,
            "aspect_quality": [1, 0, None, "False"],
        })
        table = review_table_data(frame)
        self.assertEqual(table["Lượt thích"].dropna().sort_values().tolist(), [2, 10])
        self.assertEqual(table["Trạng thái dữ liệu"].tolist(), ["Đủ điều kiện phân tích"] * 4)
        self.assertEqual(table["Nhắc đến Chất lượng"].tolist(), ["Có", "Không", "Chưa xác định", "Không"])

    def test_table_style_keeps_underlying_sort_values_and_export_unchanged(self):
        frame = pd.DataFrame({"like_count": [1234, 2], "rating": [4.5, 3.0], "created_at": ["2026-12-06", None]})
        before_export = review_csv_bytes(frame)
        table = review_table_data(frame)
        styled = review_table_style(table)
        pd.testing.assert_frame_equal(styled.data, table)
        self.assertTrue(pd.api.types.is_numeric_dtype(styled.data["Lượt thích"]))
        self.assertEqual(styled.data.sort_values("Lượt thích").index.tolist(), [1, 0])
        html = styled.to_html()
        self.assertIn(">1.234<", html)
        self.assertIn(">4,50<", html)
        self.assertEqual(before_export, review_csv_bytes(frame))
        self.assertEqual(display_review_table(frame).loc[0, "Lượt thích"], "1.234")

    def test_native_column_config_formats_dates_and_leaves_number_display_to_style(self):
        table = review_table_data(pd.DataFrame({"created_at": ["2026-12-06"], "like_count": [1234]}))
        config = review_table_columns(table)
        self.assertEqual(config["Ngày đánh giá"]["type_config"]["format"], "DD/MM/YYYY")
        self.assertNotIn("format", config["Lượt thích"].get("type_config", {}) or {})

    def test_streamlit_table_accepts_style_without_losing_sort_types(self):
        from streamlit.testing.v1 import AppTest

        app_test = AppTest.from_string('''
import pandas as pd
import streamlit as st
from ui.presentation import review_table_data, review_table_style, review_table_columns
raw = pd.DataFrame({
    "like_count": [1234, 2], "rating": [4.5, 3.0],
    "created_at": ["2026-02-01", "2026-01-02"],
})
data = review_table_data(raw)
st.dataframe(review_table_style(data), column_config=review_table_columns(data), hide_index=True)
''').run()
        self.assertFalse(app_test.exception)
        displayed = app_test.dataframe[0].value
        self.assertTrue(pd.api.types.is_numeric_dtype(displayed["Lượt thích"]))
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(displayed["Ngày đánh giá"]))
        self.assertEqual(displayed.sort_values("Lượt thích").index.tolist(), [1, 0])


if __name__ == "__main__":
    unittest.main()
