from __future__ import annotations

from datetime import date
import unittest

import pandas as pd

from scripts.build_priority1_acceptance_test import (
    MIN_CREATED_AT,
    audit_pilot_reference,
    build_acceptance_test,
    reviews_on_or_after,
)


class PriorityOneAcceptanceTestTests(unittest.TestCase):
    def test_adjudication_pilot_ids_and_text_are_blocked(self):
        master = pd.DataFrame({"case_uid": ["case-a"], "text": ["pilot text"]})
        crosswalk = pd.DataFrame({
            "case_uid": ["case-a"],
            "source_review_ids": ["r-1 | r-2"],
            "source_platform": ["TIKI"],
        })
        reference = audit_pilot_reference(master, crosswalk)
        self.assertEqual(reference["review_id"].tolist(), ["r-1", "r-2"])
        self.assertTrue(reference["platform"].eq("tiki").all())
        self.assertTrue(reference["text"].eq("pilot text").all())

    def test_cutoff_is_inclusive_and_excludes_older_reviews(self):
        reviews = pd.DataFrame({
            "review_id": ["before", "cutoff", "after"],
            "created_at": ["2026-12-13 23:59:59", "2026-12-14 00:00:00", "2026-12-15 00:00:00"],
        })
        eligible = reviews_on_or_after(reviews)
        self.assertEqual(eligible["review_id"].tolist(), ["cutoff", "after"])

    def test_missing_creation_date_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "created_at"):
            reviews_on_or_after(pd.DataFrame({"review_id": ["x"]}))

    def test_no_post_audit_review_cannot_become_acceptance_data(self):
        reviews = pd.DataFrame({"created_at": ["2026-11-25 11:03:36"]})
        with self.assertRaisesRegex(ValueError, "Không có review created_at"):
            build_acceptance_test(
                reviews,
                pd.DataFrame(),
                pd.DataFrame(),
                count=3,
                seed=20261214,
                cutoff=MIN_CREATED_AT,
            )

    def test_builder_returns_blinded_samples_after_cutoff_and_avoids_exposure(self):
        reviews = pd.DataFrame({
            "platform": ["tiki"] * 5,
            "product_id": ["p-a", "p-b", "p-c", "p-d", "p-e"],
            "product_name": ["A", "B", "C", "D", "E"],
            "review_id": ["r-a", "r-b", "r-c", "r-d", "r-e"],
            "rating": [1, 3, 4, 5, 2],
            "comment_text_raw": ["review a", "review b", "review c", "review d", "review e"],
            "comment_text_segmented": ["review a", "review b", "review c", "review d", "review e"],
            "is_valid_for_text_analysis": [True] * 5,
            "created_at": ["2026-12-14 00:00:00"] * 5,
        })
        exposed = pd.DataFrame({
            "platform": ["tiki"],
            "product_id": ["p-a"],
            "product_name": ["A"],
            "review_id": ["old-a"],
            "text": ["already exposed"],
        })
        selected, dates = build_acceptance_test(
            reviews, exposed, exposed, count=3, seed=20261214,
        )
        self.assertEqual(len(selected), 3)
        self.assertNotIn("p-a", set(selected["product_id"]))
        self.assertTrue(selected["annotation_status"].eq("pending").all())
        self.assertTrue(selected[["sentiment_manual", "sentiment_source", "labelled_at"]].eq("").all().all())
        self.assertTrue(all(pd.Timestamp(row["created_at"]).date() >= MIN_CREATED_AT for row in dates))


if __name__ == "__main__":
    unittest.main()
