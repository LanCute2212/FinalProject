"""The counted evidence must be the same sample that the chart describes."""

import unittest

import pandas as pd

from app import build_aspect_sentiment_rows, cached_build_report
from ui.evidence import aspect_evidence_reviews, criterion_label, evidence_rows


class ReviewEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.frame = pd.DataFrame({
            "platform": ["tiki"] * 5 + ["shopee", "mock_test"],
            "product_id": ["1", "1", "2", "2", "2", "1", "1"],
            "review_id": ["a", "b", "c", "d", "bad", "a", "sample"],
            "rating": [1, 5, 3, 2, 1, 4, 1],
            "comment_text_raw": ["giao hàng tốt", "giao hàng chậm", "đánh giá tốt", "vỏ móp", "giao hàng chậm", "giá hợp lý", "giao hàng chậm"],
            "category": ["A", "A", "B", "B", "B", "A", "A"],
            "created_at": pd.to_datetime(["2026-01-01", "2026-02-01", "2026-02-02", None, "2026-01-01", "2026-02-03", "2026-01-01"]),
            "like_count": [7, 0, 0, 6, 0, 0, 0],
            "is_valid_for_analysis": ["True", "True", "True", "True", "False", "True", "True"],
            "filter_status": ["VALID"] * 4 + ["SPAM: EMPTY_TEXT", "VALID", "VALID"],
        })
        self.aspects = {"delivery": ["giao hàng"], "price": ["giá"], "packaging": ["móp"]}

    def ids(self, criterion):
        result = evidence_rows(self.frame, criterion, self.aspects, aspect_matcher=build_aspect_sentiment_rows)
        return list(zip(result.platform, result.product_id, result.review_id))

    def test_rating_groups_exclude_samples_and_false_validity_strings(self):
        self.assertEqual(self.ids({"kind": "rating", "value": "low"}), [("tiki", "1", "a"), ("tiki", "2", "d")])
        self.assertEqual(self.ids({"kind": "rating", "value": "neutral"}), [("tiki", "2", "c")])
        self.assertEqual(self.ids({"kind": "rating", "value": "high"}), [("tiki", "1", "b"), ("shopee", "1", "a")])

    def test_aspect_evidence_keeps_each_charts_actual_matching_method(self):
        report = self.ids({"kind": "aspect", "value": "price", "aspect_method": "report"})
        local = self.ids({"kind": "aspect", "value": "price", "aspect_method": "local"})
        self.assertEqual(report, [("tiki", "2", "c"), ("shopee", "1", "a")])
        self.assertEqual(local, [("shopee", "1", "a")])
        with self.assertRaises(ValueError):
            evidence_rows(self.frame, {"kind": "aspect", "value": "price", "aspect_method": "local"}, self.aspects)

    def test_report_summary_and_drilldown_count_agree_for_boolean_strings(self):
        _, summary = cached_build_report(self.frame.iloc[:-1], self.aspects)
        self.assertEqual(summary["valid_reviews"], 5)
        for aspect, count in summary["aspect_coverage"].items():
            self.assertEqual(len(self.ids({"kind": "aspect", "value": aspect})), count["reviews"])

    def test_attention_overlap_is_not_double_counted(self):
        self.assertEqual(self.ids({"kind": "attention"}), [("tiki", "1", "a"), ("tiki", "1", "b"), ("tiki", "2", "d")])
        self.assertEqual(self.ids({"kind": "mismatch"}), [("tiki", "1", "a"), ("tiki", "1", "b")])

    def test_category_platform_and_liked_low_match_their_insights(self):
        self.assertEqual(self.ids({"kind": "category_low", "value": "A"}), [("tiki", "1", "a")])
        self.assertEqual(self.ids({"kind": "platform", "value": "shopee"}), [("shopee", "1", "a")])
        self.assertEqual(self.ids({"kind": "liked_low"}), [("tiki", "1", "a"), ("tiki", "2", "d")])

    def test_month_omits_undated_and_status_can_include_invalid_text(self):
        self.assertEqual(self.ids({"kind": "month", "value": "2026-02"}), [("tiki", "1", "b"), ("tiki", "2", "c"), ("shopee", "1", "a")])
        status = self.frame.loc[4, "filter_status"]
        from ui.presentation import status_label_vn
        self.assertEqual(self.ids({"kind": "status", "value": status_label_vn(status)}), [("tiki", "2", "bad")])

    def test_unknown_stale_criterion_cannot_broaden_scope(self):
        self.assertFalse(self.ids({"kind": "invented"}))
        self.assertFalse(self.ids({"kind": "aspect", "value": "removed_aspect"}))
        self.assertFalse(self.ids({"kind": "rating", "value": "removed"}))

    def test_matching_preserves_original_values_and_intersects_existing_scope(self):
        original = self.frame.copy(deep=True)
        scoped = self.frame.loc[self.frame.product_id.eq("1") & self.frame.platform.eq("tiki")]
        result = evidence_rows(scoped, {"kind": "aspect", "value": "delivery"}, self.aspects)
        self.assertEqual(result.review_id.tolist(), ["a", "b"])
        pd.testing.assert_frame_equal(self.frame, original)

    def test_aspect_rows_merge_labels_without_merging_other_products(self):
        rows = pd.DataFrame([
            {"platform": "tiki", "product_id": "1", "review_id": "r", "Khía cạnh": "Chất lượng", "sentiment": "Tích cực", "matched_keywords": "tốt", "comment_text_raw": "tốt nhưng giao chậm"},
            {"platform": "tiki", "product_id": "1", "review_id": "r", "Khía cạnh": "Giao hàng", "sentiment": "Tiêu cực", "matched_keywords": "giao", "comment_text_raw": "tốt nhưng giao chậm"},
            {"platform": "tiki", "product_id": "2", "review_id": "r", "Khía cạnh": "Giá cả", "sentiment": "Trung tính", "matched_keywords": "giá", "comment_text_raw": "giá"},
        ])
        result = aspect_evidence_reviews(rows)
        self.assertEqual(len(result), 2)
        self.assertEqual(result.loc[0, "Khía cạnh"], "Chất lượng; Giao hàng")
        self.assertEqual(result.loc[0, "sentiment"], "Chất lượng: Tích cực; Giao hàng: Tiêu cực")
        self.assertEqual(result.loc[0, "comment_text_raw"], rows.loc[0, "comment_text_raw"])

    def test_labels_describe_source_without_claiming_text_sentiment(self):
        self.assertEqual(criterion_label("rating", "low"), "Đánh giá 1–2 sao")
        self.assertEqual(criterion_label("aspect", "delivery"), "Nội dung: Giao hàng")
        self.assertEqual(criterion_label("month", "2026-02"), "Tháng 02/2026")


if __name__ == "__main__":
    unittest.main()
