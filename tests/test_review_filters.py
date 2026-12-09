"""Regression coverage for the shared seller-page review scope."""

from datetime import date
import unittest

import pandas as pd

from ui.filters import (
    default_filters,
    filter_reviews,
    product_catalog,
    product_keys,
    review_dates,
    valid_review_mask,
    validate_dates,
)


class SharedReviewFilterTests(unittest.TestCase):
    def test_default_scope_excludes_mock_and_invalid_content_without_mutation(self):
        frame = pd.DataFrame({
            "review_id": ["real", "mock", "mock-spaced", "invalid"],
            "platform": ["tiki", "mock_shopee_crawler", " MOCK_OTHER ", "shopee"],
            "rating": [5, 1, 2, 4],
            "is_valid_for_analysis": [True, True, True, "False"],
        })
        original = frame.copy(deep=True)

        result = filter_reviews(frame, default_filters())

        self.assertEqual(result.review_id.tolist(), ["real"])
        pd.testing.assert_frame_equal(frame, original)
        result.loc[result.index[0], "rating"] = 1
        pd.testing.assert_frame_equal(frame, original)

    def test_validity_supports_sql_and_csv_values_without_truthy_false_strings(self):
        frame = pd.DataFrame({
            "rating": [5] * 12,
            "is_valid_for_analysis": [True, False, "true", "False", 1, 0,
                                      " 1 ", "0", "1.0", None, pd.NA, "unknown"],
        })
        self.assertEqual(valid_review_mask(frame).tolist(), [
            True, False, True, False, True, False,
            True, False, True, False, False, False,
        ])
        self.assertEqual(filter_reviews(frame, default_filters()).index.tolist(), [0, 2, 4, 6, 8])

        selection = {**default_filters(), "valid_only": False}
        self.assertEqual(len(filter_reviews(frame, selection)), len(frame))
        self.assertEqual(valid_review_mask(frame.drop(columns="is_valid_for_analysis")).tolist(), [True] * 12)

    def test_product_identity_isolated_by_platform_and_id_despite_same_name(self):
        frame = pd.DataFrame({
            "review_id": ["tiki-a1", "tiki-a2", "tiki-b", "shopee-a"],
            "platform": ["tiki", " TIKI ", "tiki", "shopee"],
            "product_id": ["a", " a ", "b", "a"],
            "product_name": ["Sản phẩm cùng tên"] * 4,
            "rating": [5, 4, 3, 2],
        })
        keys = product_keys(frame)
        self.assertEqual(keys.iloc[0], keys.iloc[1])
        self.assertNotEqual(keys.iloc[0], keys.iloc[2])
        self.assertNotEqual(keys.iloc[0], keys.iloc[3])

        selection = {**default_filters(), "product": keys.iloc[0]}
        self.assertEqual(filter_reviews(frame, selection).review_id.tolist(), ["tiki-a1", "tiki-a2"])

    def test_catalog_disambiguates_same_platform_names_and_keeps_each_identity(self):
        frame = pd.DataFrame({
            "platform": ["tiki", "tiki", "shopee", "tiki"],
            "product_id": ["a", "b", "a", "a"],
            "product_name": ["Bình nước"] * 4,
            "rating": [5] * 4,
        })
        original = frame.copy(deep=True)
        catalog = product_catalog(frame)

        self.assertEqual(len(catalog), 3)
        self.assertEqual(len(set(catalog.values())), 3)
        self.assertTrue(any("mã a" in label for label in catalog.values()))
        self.assertTrue(any("mã b" in label for label in catalog.values()))
        pd.testing.assert_frame_equal(frame, original)

    def test_missing_product_id_falls_back_to_name_within_platform(self):
        frame = pd.DataFrame({
            "platform": ["tiki", "tiki", "shopee", "tiki"],
            "product_id": [None, "", pd.NA, "known"],
            "product_name": ["Bình nước", "Ấm đun", "Bình nước", "Bình nước"],
            "rating": [5, 4, 3, 2],
        })
        keys = product_keys(frame)
        self.assertEqual(len(set(keys)), 4)
        for index, key in keys.items():
            with self.subTest(index=index):
                selected = filter_reviews(frame, {**default_filters(), "product": key})
                self.assertEqual(selected.index.tolist(), [index])

        no_ids = frame.iloc[:3].drop(columns="product_id")
        self.assertEqual(product_keys(no_ids).tolist(), keys.iloc[:3].tolist())

    def test_dates_are_local_inclusive_and_undated_only_excluded_for_range(self):
        frame = pd.DataFrame({
            "review_id": ["before", "start", "end", "after", "naive", "undated", "invalid"],
            "rating": [5] * 7,
            "created_at": [
                "2026-12-06T16:59:59Z",  # 06/12 in Vietnam
                "2026-12-06T17:00:00Z",  # first second of 07/12 in Vietnam
                "2026-12-08T16:59:59Z",  # final second of 08/12 in Vietnam
                "2026-12-08T17:00:00Z",  # 09/12 in Vietnam
                "2026-12-07 12:30:00", None, "invalid timestamp",
            ],
        })
        original = frame.copy(deep=True)
        self.assertEqual(len(filter_reviews(frame, default_filters())), 7)
        local_dates = review_dates(frame)
        self.assertEqual(local_dates.iloc[:5].tolist(), [
            date(2026, 12, 6), date(2026, 12, 7), date(2026, 12, 8),
            date(2026, 12, 9), date(2026, 12, 7),
        ])
        self.assertTrue(local_dates.iloc[5:].isna().all())

        selection = {**default_filters(), "dates": (date(2026, 12, 7), date(2026, 12, 8))}
        self.assertEqual(filter_reviews(frame, selection).review_id.tolist(), ["start", "end", "naive"])
        pd.testing.assert_frame_equal(frame, original)

    def test_missing_date_column_kept_without_range_and_excluded_with_range(self):
        frame = pd.DataFrame({"rating": [3, 5]})
        self.assertTrue(review_dates(frame).isna().all())
        self.assertEqual(len(filter_reviews(frame, default_filters())), 2)
        selection = {**default_filters(), "dates": (date(2026, 1, 1), date(2026, 12, 31))}
        self.assertTrue(filter_reviews(frame, selection).empty)

    def test_incomplete_reversed_or_wrong_length_ranges_rejected(self):
        frame = pd.DataFrame({"rating": [5], "created_at": ["2026-12-06"]})
        for dates in (
            (date(2026, 12, 6),),
            (date(2026, 12, 7), date(2026, 12, 6)),
            (date(2026, 12, 5), date(2026, 12, 6), date(2026, 12, 7)),
        ):
            with self.subTest(dates=dates):
                self.assertIsNotNone(validate_dates(dates))
                with self.assertRaises(ValueError):
                    filter_reviews(frame, {**default_filters(), "dates": dates})
        self.assertIsNone(validate_dates(()))
        self.assertIsNone(validate_dates((date(2026, 12, 6), date(2026, 12, 6))))

    def test_combined_filters_use_inclusive_numeric_rating_range(self):
        frame = pd.DataFrame({
            "platform": ["tiki", "tiki", "tiki", "shopee", "tiki", "tiki", "tiki"],
            "category": ["Nhà cửa", "Nhà cửa", "Điện tử", "Nhà cửa", "Nhà cửa", "Nhà cửa", "Nhà cửa"],
            "rating": ["2", "4", 3, 2, "invalid", None, "5"],
        })
        selection = {**default_filters(), "platform": "tiki", "category": "Nhà cửa", "ratings": (2, 4)}
        self.assertEqual(filter_reviews(frame, selection).index.tolist(), [0, 1])
        self.assertTrue(filter_reviews(frame, {**selection, "category": "Không tồn tại"}).empty)

    def test_empty_scope_results_preserve_source_schema(self):
        frame = pd.DataFrame(columns=["platform", "rating", "created_at", "is_valid_for_analysis"])
        self.assertEqual(product_catalog(frame), {})
        result = filter_reviews(frame, default_filters())
        self.assertTrue(result.empty)
        self.assertEqual(list(result.columns), list(frame.columns))


if __name__ == "__main__":
    unittest.main()
