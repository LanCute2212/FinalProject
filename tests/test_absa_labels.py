"""Aspect choices made while labelling must become valid aspect training data."""

import unittest

import pandas as pd

from src.modeling.absa_data import ASPECTS, dataset_from_frame
from src.modeling.absa_labels import (
    NOT_MENTIONED, UNRESOLVED, aspect_choices, aspect_label_fields, has_aspect_labels,
)


TEXT = "Giao hàng nhanh nhưng hộp bị móp"


def choices(**values):
    return {**dict.fromkeys(ASPECTS, NOT_MENTIONED), **values}


def stored(text=TEXT, **values):
    return {"platform": "tiki", "product_id": "p1", "review_id": "r1", "text": text,
            **aspect_label_fields(text, choices(**values), annotator="an", labelled_at="2026-12-22 09:00:00")}


class AspectLabelTests(unittest.TestCase):
    def test_choices_become_training_targets(self):
        row = stored(delivery="positive", packaging="negative")
        self.assertEqual(row["aspect_sentiment"], "packaging=negative; delivery=positive")
        self.assertEqual(row["absa_annotator_id"], "an")
        data = dataset_from_frame(pd.DataFrame([row]))
        self.assertTrue(data.complete[0])
        self.assertEqual(dict(zip(ASPECTS, data.sentiment_y[0]))["packaging"], "negative")
        self.assertEqual(aspect_choices(row), choices(delivery="positive", packaging="negative"))

    def test_untouched_aspects_are_not_stored_as_not_mentioned(self):
        self.assertEqual(aspect_label_fields(TEXT, choices()), {})
        self.assertFalse(has_aspect_labels({"review_id": "r1"}))
        self.assertFalse(has_aspect_labels({"absa_guideline_version": float("nan")}))

    def test_mixed_and_separator_inside_review_stay_valid(self):
        for text in (TEXT, " || đẹp nhưng yếu || ", "a || b"):
            with self.subTest(text=text):
                dataset_from_frame(pd.DataFrame([stored(text, design="mixed")]))

    def test_edit_keeps_evidence_of_unchanged_aspects(self):
        old = stored(delivery="positive", packaging="negative")
        old["absa_delivery_evidence_positive"] = "Giao hàng nhanh"
        self.assertEqual(aspect_label_fields(TEXT, aspect_choices(old), old), {})
        fields = aspect_label_fields(TEXT, choices(delivery="positive", quality="negative"), old)
        self.assertEqual(fields["absa_delivery_evidence_positive"], "Giao hàng nhanh")
        self.assertEqual(fields["absa_packaging_status"], "not_present")
        self.assertEqual(fields["aspect_sentiment"], "quality=negative; delivery=positive")
        dataset_from_frame(pd.DataFrame([{**old, **fields}]))

    def test_unresolved_aspect_stays_open_until_someone_decides(self):
        old = {**stored(delivery="positive"), "absa_price_status": "ambiguous", "absa_complete": "false",
               "absa_annotation_status": "needs_review"}
        self.assertEqual(aspect_choices(old)["price"], UNRESOLVED)
        fields = aspect_label_fields(TEXT, {**aspect_choices(old), "quality": "negative"}, old)
        self.assertEqual((fields["absa_price_status"], fields["absa_complete"]), ("ambiguous", "false"))
        fields = aspect_label_fields(TEXT, {**aspect_choices(old), "price": NOT_MENTIONED}, old)
        self.assertEqual((fields["absa_price_status"], fields["absa_complete"]), ("not_present", "true"))

    def test_changed_review_text_never_keeps_evidence_from_the_old_text(self):
        old = stored(delivery="positive")
        fields = aspect_label_fields("Nội dung mới", aspect_choices(old), old)
        self.assertEqual(fields["absa_delivery_evidence_positive"], "Nội dung mới")


if __name__ == "__main__":
    unittest.main()
