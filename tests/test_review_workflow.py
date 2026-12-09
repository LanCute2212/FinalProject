import unittest

import pandas as pd

from ui.review_workflow import (
    attach_followups, distinct_review_rows, page_bounds, review_choice_key, review_identity,
    review_reasons, review_scope_fingerprint, review_text,
)


class ReviewWorkflowTests(unittest.TestCase):
    def test_review_identity_scopes_case_sensitive_ids_to_product_and_platform(self):
        first = {"platform": " TIKI ", "product_id": "001", "review_id": "AbC"}
        self.assertEqual(review_identity(first), ("tiki", "001", "AbC"))
        keys = [review_choice_key({**first, **change}, 0) for change in (
            {}, {"product_id": "002"}, {"platform": "shopee"}, {"review_id": "abc"},
        )]
        self.assertEqual(len(set(keys)), 4)
        self.assertEqual(review_choice_key(first, 0), review_choice_key(first, 999))

    def test_incomplete_identities_remain_separately_readable_but_not_saveable(self):
        row = {"platform": "tiki", "review_id": "r1", "product_id": pd.NA}
        self.assertIsNone(review_identity(row))
        self.assertNotEqual(review_choice_key(row, 0), review_choice_key(row, 1))

    def test_page_bounds_are_bounded_and_never_drop_last_page(self):
        self.assertEqual(page_bounds(51, 999, 25), (3, 3, 50, 51))
        self.assertEqual(page_bounds(51, -10, 25), (1, 3, 0, 25))
        self.assertEqual(page_bounds(0, 8, 25), (1, 1, 0, 0))
        self.assertEqual(page_bounds(200, 2, 100), (2, 2, 100, 200))
        with self.assertRaises(ValueError):
            page_bounds(50, 1, 5000)

    def test_fingerprint_changes_for_population_order_or_text_but_not_dataframe_index(self):
        rows = pd.DataFrame({"review_id": ["r1", "r2"], "comment_text_raw": ["a", "b"]})
        fingerprint = review_scope_fingerprint(rows)
        self.assertEqual(fingerprint, review_scope_fingerprint(rows.set_axis([7, 8])))
        self.assertNotEqual(fingerprint, review_scope_fingerprint(rows.iloc[::-1]))
        self.assertNotEqual(fingerprint, review_scope_fingerprint(rows.iloc[:1]))
        self.assertNotEqual(fingerprint, review_scope_fingerprint(rows.assign(comment_text_raw=["a", "new"])))

    def test_attach_does_not_fan_out_source_rows_or_cross_identity_boundaries(self):
        rows = pd.DataFrame({
            "platform": ["tiki", "tiki", "shopee", "tiki"],
            "product_id": ["p1", "p2", "p1", "p1"],
            "review_id": ["r1"] * 4,
            "comment_text_raw": ["a", "b", "c", "a duplicate source row"],
        }, index=[3, 4, 4, 6])
        before = rows.copy(deep=True)
        states = pd.DataFrame([
            {"platform": "TIKI", "product_id": "p1", "review_id": "r1", "followup_status": "reviewed", "followup_version": 2},
            {"platform": "tiki", "product_id": "p1", "review_id": "r1", "followup_status": "following", "followup_version": 3},
        ])
        result = attach_followups(rows, states)
        self.assertEqual(result["followup_status"].tolist(), ["following", "unseen", "unseen", "following"])
        self.assertEqual(result["followup_version"].tolist(), [3, 0, 0, 3])
        self.assertEqual(result.index.tolist(), rows.index.tolist())
        self.assertEqual(len(result), len(rows))
        pd.testing.assert_frame_equal(rows, before)

    def test_original_review_is_not_stripped_and_rule_reasons_are_not_model_claims(self):
        raw = "  <script>alert('hi')</script>\n nguyên văn  "
        self.assertEqual(review_text({"comment_text_raw": raw, "comment_text": "clean"}), raw)
        self.assertEqual(review_text({"comment_text_raw": None, "comment_text": "fallback"}), "fallback")
        reasons = review_reasons({"rating": "1", "rating_text_contradiction": "LOW_RATING_WITH_POSITIVE_SIGNAL"})
        self.assertEqual(len(reasons), 2)
        self.assertIn("chưa phải kết luận", reasons[1])
        self.assertEqual(review_reasons({"rating": 5, "rating_text_contradiction": "VALID"}), [])

    def test_aspect_expansion_is_deduplicated_only_with_full_identity(self):
        frame = pd.DataFrame({
            "platform": ["tiki", "TIKI", "shopee", "tiki", "tiki"],
            "product_id": ["p1", "p1", "p1", None, None],
            "review_id": ["r1"] * 5,
            "aspect": ["quality", "delivery", "quality", "quality", "delivery"],
        })
        result = distinct_review_rows(frame)
        self.assertEqual(result.index.tolist(), [0, 2, 3, 4])
        self.assertEqual(len(frame), 5)


if __name__ == "__main__":
    unittest.main()
