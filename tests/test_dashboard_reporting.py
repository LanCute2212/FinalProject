import unittest

import pandas as pd

from ui.reporting import (
    aspect_label_vn,
    attention_summary,
    public_review_rows,
    review_attention_rows,
)


class DashboardReportingTests(unittest.TestCase):
    def test_review_with_both_attention_reasons_is_counted_once(self):
        details = pd.DataFrame([
            {"review_id": "low", "rating": 1, "rating_text_contradiction": "NONE"},
            {"review_id": "mismatch", "rating": 5,
             "rating_text_contradiction": "HIGH_RATING_WITH_NEGATIVE_SIGNAL"},
            {"review_id": "both", "rating": 2,
             "rating_text_contradiction": "LOW_RATING_WITH_POSITIVE_SIGNAL"},
            {"review_id": "ordinary", "rating": 4, "rating_text_contradiction": "NONE"},
        ])

        summary = attention_summary(details)

        self.assertEqual(summary, {
            "count": 3, "low_rating_count": 2,
            "mismatch_count": 2, "overlap_count": 1,
        })
        self.assertEqual(
            set(review_attention_rows(details)["review_id"]), {"low", "mismatch", "both"}
        )

    def test_mock_platforms_never_enter_public_reports_or_attention_counts(self):
        details = pd.DataFrame({
            "platform": ["tiki", "mock_shopee_crawler", " MOCK_TIKI ", None, pd.NA, ""],
            "rating": [1] * 6,
        })
        original = details.copy(deep=True)

        self.assertEqual(list(public_review_rows(details).index), [0, 3, 4, 5])
        self.assertEqual(attention_summary(details)["count"], 4)
        pd.testing.assert_frame_equal(details, original)

    def test_missing_platform_is_not_treated_as_mock(self):
        frame = pd.DataFrame({"rating": [1, 5]})
        pd.testing.assert_frame_equal(public_review_rows(frame), frame)

    def test_only_real_mismatch_codes_are_attention_reasons(self):
        frame = pd.DataFrame({
            "rating": [5] * 8,
            "rating_text_contradiction": [
                None, pd.NA, "", "NONE", "INVALID_RATING", "unknown",
                "HIGH_RATING_WITH_NEGATIVE_SIGNAL",
                " high_rating_with_negative_signal ",
            ],
        })
        self.assertEqual(list(review_attention_rows(frame).index), [6, 7])
        self.assertEqual(attention_summary(frame)["mismatch_count"], 2)

    def test_invalid_stars_cannot_become_attention_reviews(self):
        frame = pd.DataFrame({
            "rating": [None, "bad", 0, -1, 6, 1.5, "1", 2, 5],
            "rating_text_contradiction": ["HIGH_RATING_WITH_NEGATIVE_SIGNAL"] * 9,
        })
        self.assertEqual(list(review_attention_rows(frame).index), [6, 7, 8])

    def test_false_or_null_validity_is_excluded_for_csv_and_sql_values(self):
        frame = pd.DataFrame({
            "rating": [1] * 10,
            "is_valid_for_analysis": [True, False, None, pd.NA, "true", "False", 1, 0, "1", "0"],
        })
        self.assertEqual(list(review_attention_rows(frame).index), [0, 4, 6, 8])

    def test_all_null_validity_yields_an_empty_report(self):
        frame = pd.DataFrame({"rating": [1, 2], "is_valid_for_analysis": [None, pd.NA]})
        self.assertTrue(review_attention_rows(frame).empty)
        self.assertEqual(attention_summary(frame)["count"], 0)

    def test_complete_identity_is_scoped_to_platform_and_product(self):
        frame = pd.DataFrame([
            {"platform": "tiki", "product_id": "p1", "review_id": "r1", "rating": 1},
            {"platform": " TIKI ", "product_id": " p1 ", "review_id": " r1 ", "rating": 1},
            {"platform": "tiki", "product_id": "p2", "review_id": "r1", "rating": 1},
            {"platform": "shopee", "product_id": "p1", "review_id": "r1", "rating": 1},
            {"platform": "tiki", "product_id": "p1", "review_id": "", "rating": 1},
            {"platform": "tiki", "product_id": "p1", "review_id": None, "rating": 1},
        ])
        self.assertEqual(list(review_attention_rows(frame).index), [0, 2, 3, 4, 5])
        self.assertEqual(attention_summary(frame)["count"], 5)

    def test_filtered_scope_has_matching_card_and_list_totals(self):
        frame = pd.DataFrame({
            "platform": ["tiki", "tiki", "shopee", "mock_tiki"],
            "product_id": ["p1", "p2", "p1", "p1"],
            "review_id": ["r1", "r2", "r3", "r4"],
            "rating": [1, 1, 2, 1],
            "is_valid_for_analysis": [True, False, True, True],
        })
        scope = frame.loc[frame["product_id"].eq("p1")]
        self.assertEqual(attention_summary(scope)["count"], len(review_attention_rows(scope)))
        self.assertEqual(attention_summary(scope)["count"], 2)

    def test_empty_or_missing_rating_has_zero_counts_and_preserves_schema(self):
        for frame in [pd.DataFrame(), pd.DataFrame({"review_id": ["r1"]})]:
            with self.subTest(columns=list(frame)):
                rows = review_attention_rows(frame)
                self.assertTrue(rows.empty)
                self.assertEqual(list(rows.columns), list(frame.columns))
                self.assertEqual(attention_summary(frame), {
                    "count": 0, "low_rating_count": 0,
                    "mismatch_count": 0, "overlap_count": 0,
                })

    def test_all_builtin_aspects_have_vietnamese_labels(self):
        self.assertEqual(
            [aspect_label_vn(key) for key in [
                "quality", "price", "design", "durability", "packaging", "delivery", "service"
            ]],
            ["Chất lượng", "Giá cả", "Thiết kế", "Độ bền", "Đóng gói", "Giao hàng", "Chăm sóc khách hàng"],
        )
        self.assertEqual(aspect_label_vn(" DELIVERY "), "Giao hàng")
        self.assertEqual(aspect_label_vn("bảo hành"), "Bảo hành")
        self.assertEqual(aspect_label_vn(None), "Chưa phân loại")


if __name__ == "__main__":
    unittest.main()
