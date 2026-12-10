"""Meaningful ABSA checks: partial labels, leakage, missing classes and grouping."""
from __future__ import annotations

from dataclasses import dataclass
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd

from src.modeling.absa_baseline import (
    ASPECTS, POLARITIES, ConstantHead, _evaluate_arrays,
    evaluate_baseline, fit_baseline, make_features, train_select_baseline,
)


@dataclass
class ExampleDataset:
    frame: pd.DataFrame
    texts: np.ndarray
    keys: list
    products: np.ndarray
    presence_y: np.ndarray
    presence_mask: np.ndarray
    sentiment_y: np.ndarray
    sentiment_mask: np.ndarray
    complete: np.ndarray
    summary: dict

    def subset(self, indices):
        indices = np.asarray(indices, dtype=int)
        return ExampleDataset(
            self.frame.iloc[indices].reset_index(drop=True), self.texts[indices],
            [self.keys[i] for i in indices], self.products[indices],
            self.presence_y[indices], self.presence_mask[indices],
            self.sentiment_y[indices], self.sentiment_mask[indices],
            self.complete[indices], {},
        )


def example(texts=None, sentiments=None, groups=None):
    texts = texts or ["great smooth machine", "awful broken machine", "great smooth device", "awful broken device", "great smooth tool", "awful broken tool"]
    n = len(texts)
    sentiments = sentiments or ["positive" if i % 2 == 0 else "negative" for i in range(n)]
    py = np.zeros((n, 7), dtype=int)
    py[:, 0] = 1
    pm = np.ones((n, 7), dtype=bool)
    sy = np.full((n, 7), "", dtype=object)
    sy[:, 0] = sentiments
    sm = np.zeros((n, 7), dtype=bool)
    sm[:, 0] = True
    return ExampleDataset(
        pd.DataFrame({"rating": [5] * n, "evidence": ["leakinganswer"] * n}),
        np.asarray(texts), [("tiki", f"p{i // 2}", str(i)) for i in range(n)],
        np.asarray(groups or [f"p{i // 2}" for i in range(n)]), py, pm, sy, sm,
        np.ones(n, dtype=bool), {},
    )


def predictions(sentiments):
    sentiments = np.asarray(sentiments, dtype=object)
    return {
        "presence": sentiments != "", "sentiment": sentiments,
        "conditional_sentiment": sentiments,
        "covered": np.ones(len(sentiments), dtype=bool),
    }


class AbsaBaselineTests(unittest.TestCase):
    def test_unknown_targets_never_become_negative_or_false_positive(self):
        data = example(["known", "pending"], ["positive", "negative"])
        data.complete[1] = False
        data.presence_mask[1, 0] = False
        data.sentiment_mask[1, 0] = False
        data.sentiment_y[1, 0] = ""
        guesses = np.full((2, 7), "", dtype=object)
        guesses[0, 0], guesses[1, 0] = "positive", "mixed"
        report = _evaluate_arrays(data, predictions(guesses))
        self.assertEqual(report["joint_pair_micro"]["true_positive"], 1)
        self.assertEqual(report["joint_pair_micro"]["false_positive"], 0)
        self.assertEqual(report["joint_pair_micro"]["false_negative"], 0)
        self.assertEqual(report["per_aspect"]["quality"]["presence"]["known_rows"], 1)
        self.assertEqual(report["complete_rows_for_exact_match"], 1)
        self.assertEqual(report["exact_match_accuracy_complete_rows"], 1.0)

    def test_wrong_polarity_costs_one_false_positive_and_one_false_negative(self):
        data = example(["only review"], ["positive"], ["product"])
        guesses = np.full((1, 7), "", dtype=object)
        guesses[0, 0] = "negative"
        report = _evaluate_arrays(data, predictions(guesses))
        self.assertEqual(report["joint_pair_micro"]["true_positive"], 0)
        self.assertEqual(report["joint_pair_micro"]["false_positive"], 1)
        self.assertEqual(report["joint_pair_micro"]["false_negative"], 1)
        self.assertEqual(report["joint_pair_micro"]["f1"], 0.0)
        self.assertIsNone(report["joint_pair_per_class"]["durability=mixed"]["f1"])

    def test_text_only_fit_excludes_answers_and_future_vocabulary(self):
        data = example()
        model = fit_baseline(data)
        vocab = model.features.transformer_list[0][1].vocabulary_
        self.assertNotIn("leakinganswer", vocab)
        self.assertNotIn("futureholdouttoken", vocab)
        original = model.predict_texts(data.texts)
        data.frame["rating"] = 1
        data.frame["evidence"] = "differentanswer"
        changed = fit_baseline(data).predict_texts(data.texts)
        pd.testing.assert_frame_equal(original, changed)
        model.predict_texts(["futureholdouttoken"])
        self.assertNotIn("futureholdouttoken", vocab)

    def test_unresolved_whole_row_does_not_enter_vocabulary(self):
        data = example()
        data.texts[0] = "onlypending"
        data.complete[0] = False
        data.presence_mask[0] = False
        data.sentiment_mask[0] = False
        model = fit_baseline(data)
        vocab = model.features.transformer_list[0][1].vocabulary_
        self.assertNotIn("onlypending", vocab)

    def test_missing_classes_never_get_fabricated_and_constants_are_reported(self):
        data = example(["useful feature", "really useful"], ["positive", "positive"], ["a", "b"])
        model = fit_baseline(data, class_weight="balanced")
        self.assertIsInstance(model.sentiment_heads[0], ConstantHead)
        self.assertEqual(model.training_support["quality"]["sentiment_estimator"], "constant")
        self.assertEqual(model.training_support["quality"]["unobserved_sentiment_classes"], ["negative", "mixed"])
        pred = model.predict_texts(["useful feature"])
        self.assertEqual(pred.iloc[0]["pred_quality_mixed_conditional_probability"], 0.0)
        self.assertEqual(pred.iloc[0]["pred_durability_mixed_conditional_probability"], 0.0)
        self.assertEqual(pred.iloc[0]["pred_quality_sentiment"], "positive")
        self.assertEqual(pred.iloc[0]["pred_durability_sentiment"], "")

    def test_model_selection_groups_products_and_refits_vocabulary_inside_fold(self):
        data = example()
        fits = []

        def tracked_features():
            union = make_features()
            original_fit = union.fit

            def tracked_fit(texts, *args, **kwargs):
                fits.append(list(texts))
                return original_fit(texts, *args, **kwargs)

            union.fit = tracked_fit
            return union

        with patch("src.modeling.absa_baseline.make_features", side_effect=tracked_features):
            _, report = train_select_baseline(data, n_splits=3)
        self.assertFalse(report["test_used_for_selection"])
        self.assertEqual(len(fits), 4)  # Three train folds, then final train-only fit.
        self.assertEqual([len(x) for x in fits], [4, 4, 4, 6])
        for fold in report["splits"]:
            self.assertFalse(set(fold["train_products"]) & set(fold["validation_products"]))
        self.assertEqual(set(report["candidate_results"]), {"unweighted", "balanced"})

    def test_joblib_roundtrip_preserves_inference_and_empty_batch(self):
        data = example()
        model = fit_baseline(data)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "absa.joblib"
            joblib.dump(model, path)
            loaded = joblib.load(path)
            pd.testing.assert_frame_equal(model.predict_texts(data.texts), loaded.predict_texts(data.texts))
            self.assertTrue(loaded.predict_texts([]).empty)
        report, frame = evaluate_baseline(model, data)
        self.assertEqual(len(frame), len(data.texts))
        self.assertEqual(frame.review_id.tolist(), [str(i) for i in range(6)])
        self.assertEqual(report["model_training_support"]["durability"]["sentiment"]["mixed"], 0)

    def test_invalid_confirmed_sentiment_and_false_complete_raise(self):
        data = example()
        data.sentiment_y[0, 0] = "no_opinion"
        with self.assertRaisesRegex(ValueError, "three polarities"):
            fit_baseline(data)
        data = example()
        data.presence_mask[0, 0] = False
        data.sentiment_mask[0, 0] = False
        with self.assertRaisesRegex(ValueError, "Complete"):
            _evaluate_arrays(data, predictions(np.full((6, 7), "", dtype=object)))


if __name__ == "__main__":
    unittest.main()
