"""Content-safe caches accelerate deterministic analysis without stale reviews."""

import unittest
from unittest.mock import Mock

import pandas as pd

from app import build_aspect_sentiment_rows, cached_build_report
from scripts.run_eda import build_report
from ui.analysis_cache import (
    aspect_cache_info, cached_aspect_rows, cached_report, clear_aspect_cache,
    clear_report_cache, report_cache_info,
)
from ui.filters import valid_review_mask


ASPECTS = {"quality": ["tốt", "hỏng"], "delivery": ["giao hàng", "ship"]}


def sample_frame(size=5):
    texts = [
        "Chất lượng tốt, giao hàng nhanh",
        "hàng tốt và giao hàng chậm",
        "đánh giá ổn",
        "sản phẩm hỏng",
        "giao hàng nhanh nhưng chất lượng tệ",
    ]
    return pd.DataFrame({
        "platform": ["tiki"] * size,
        "product_id": ["p1"] * size,
        "review_id": [str(index) for index in range(size)],
        "comment_text_clean": [texts[index % len(texts)] for index in range(size)],
        "comment_text_raw": [f"Raw {index}" for index in range(size)],
        "rating": [1 + index % 5 for index in range(size)],
        "is_valid_for_analysis": [True if index % 4 else False for index in range(size)],
        "reviewer_name": [f"Buyer {index}" for index in range(size)],
    })


def equivalent_report(frame, aspects):
    source = frame.copy(deep=True)
    if "is_valid_for_analysis" in source:
        source["is_valid_for_analysis"] = valid_review_mask(source)
    return build_report(source, aspects)


class CachedReportTests(unittest.TestCase):
    def setUp(self):
        clear_report_cache()

    def test_report_values_and_order_match_existing_builder(self):
        frame = sample_frame()
        actual_details, actual_summary = cached_build_report(frame, ASPECTS)
        expected_details, expected_summary = equivalent_report(frame, ASPECTS)
        pd.testing.assert_frame_equal(actual_details, expected_details)
        self.assertEqual(actual_summary, expected_summary)

    def test_repeated_report_is_reused_but_returns_isolated_copies(self):
        frame = sample_frame()
        builder = Mock(side_effect=build_report)
        details_a, summary_a = cached_report(frame, ASPECTS, builder)
        self.assertEqual(builder.call_count, 1)
        details_a.loc[0, "rating_text_contradiction"] = "CORRUPTED"
        summary_a["aspect_coverage"]["quality"]["reviews"] = -999
        details_b, summary_b = cached_report(frame, ASPECTS, builder)
        self.assertEqual(builder.call_count, 1)
        self.assertNotEqual(details_b.loc[0, "rating_text_contradiction"], "CORRUPTED")
        self.assertGreaterEqual(summary_b["aspect_coverage"]["quality"]["reviews"], 0)

    def test_metadata_stays_fresh_when_analysis_content_is_unchanged(self):
        frame = sample_frame()
        builder = Mock(side_effect=build_report)
        details_a, _ = cached_report(frame, ASPECTS, builder)
        renamed = frame.copy()
        renamed["reviewer_name"] = [f"Updated {index}" for index in range(len(frame))]
        renamed["created_at"] = pd.date_range("2026-01-01", periods=len(frame))
        details_b, _ = cached_report(renamed, ASPECTS, builder)
        self.assertEqual(builder.call_count, 1)
        self.assertEqual(details_a["reviewer_name"].tolist(), frame["reviewer_name"].tolist())
        self.assertEqual(details_b["reviewer_name"].tolist(), renamed["reviewer_name"].tolist())
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(details_b["created_at"]))

    def test_every_source_row_content_invalidates_even_after_ten_thousand_rows(self):
        frame = sample_frame(10001)
        builder = Mock(side_effect=build_report)
        cached_report(frame, ASPECTS, builder)
        cached_report(frame, ASPECTS, builder)
        self.assertEqual(builder.call_count, 1)
        frame.loc[10000, "comment_text_clean"] = "đã cập nhật nội dung giao hàng"
        changed_details, _ = cached_report(frame, ASPECTS, builder)
        self.assertEqual(builder.call_count, 2)
        self.assertEqual(changed_details.loc[10000, "text_length_words"], 7)

    def test_aspect_dictionary_and_validity_change_invalidate(self):
        frame = sample_frame()
        builder = Mock(side_effect=build_report)
        cached_report(frame, ASPECTS, builder)
        cached_report(frame, {"quality": ["hỏng", "tốt"], "delivery": ["ship", "giao hàng"]}, builder)
        changed_validity = frame.copy()
        changed_validity.loc[1, "is_valid_for_analysis"] = False
        cached_report(changed_validity, ASPECTS, builder)
        self.assertEqual(builder.call_count, 3)

    def test_cache_is_bounded(self):
        builder = Mock(side_effect=build_report)
        for index in range(8):
            frame = sample_frame()
            frame.loc[0, "comment_text_clean"] = f"unique text {index}"
            cached_report(frame, ASPECTS, builder)
        self.assertEqual(report_cache_info(), {"size": 4, "maxsize": 4})


class CachedAspectTests(unittest.TestCase):
    def setUp(self):
        clear_aspect_cache()

    def test_unique_texts_are_matched_once_across_product_and_matrix_paths(self):
        matcher = Mock(side_effect=build_aspect_sentiment_rows)
        texts = ["ship tốt", "ship tốt", "hàng giao chậm", None]
        first = cached_aspect_rows(texts, ASPECTS, matcher)
        self.assertEqual(first[0], first[1])
        self.assertEqual(matcher.call_count, 3)
        second = cached_aspect_rows(texts, ASPECTS, matcher)
        self.assertEqual(first, second)
        self.assertEqual(matcher.call_count, 3)
        self.assertGreaterEqual(aspect_cache_info()["hits"], 4)

    def test_dictionary_and_matcher_identity_invalidate_cached_matches(self):
        matcher_a = Mock(side_effect=build_aspect_sentiment_rows)
        matcher_b = Mock(side_effect=build_aspect_sentiment_rows)
        text = ["giao hàng tốt"]
        original = cached_aspect_rows(text, ASPECTS, matcher_a)
        changed_vocab = {"quality": ["tốt"], "delivery": ["ship"]}
        revised = cached_aspect_rows(text, changed_vocab, matcher_a)
        different_matcher = cached_aspect_rows(text, changed_vocab, matcher_b)
        self.assertEqual(matcher_a.call_count, 2)
        self.assertEqual(matcher_b.call_count, 1)
        self.assertIn("delivery", [row[0] for row in original[0]])
        self.assertNotEqual(original, revised)
        self.assertEqual(revised, different_matcher)

    def test_cached_rows_are_immutable_and_preserve_review_order(self):
        texts = ["ship tốt", "giao hàng chậm", "không có từ khóa"]
        results = cached_aspect_rows(texts, ASPECTS, build_aspect_sentiment_rows)
        self.assertEqual(len(results), len(texts))
        self.assertIn(("delivery", "Tích cực", "ship"), results[0])
        self.assertIn(("delivery", "Tiêu cực", "giao hàng"), results[1])
        self.assertEqual(results[2], ())
        with self.assertRaises(TypeError):
            results[0][0][0] = "corrupted"


if __name__ == "__main__":
    unittest.main()
