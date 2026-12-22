"""Approved-model isolation, raw-text inference and positional alignment."""
from __future__ import annotations

import hashlib
import io
import unittest
from unittest.mock import Mock, patch

import joblib
import numpy as np
import pandas as pd

from src.modeling.absa_baseline import ASPECTS, SCHEMA_ID, AbsaBaselineModel, ConstantHead, make_features
from src.modeling.absa_runtime import (
    TASK, absa_prediction_rows, apply_absa_model, clear_absa_runtime_cache, load_active_absa,
)


def trained_model():
    features = make_features()
    features.fit(["excellent useful", "broken awful"])
    return AbsaBaselineModel(
        features, [ConstantHead(1)] + [ConstantHead(0) for _ in ASPECTS[1:]],
        [ConstantHead("positive")] + [None for _ in ASPECTS[1:]], {}, None,
    )


def artifact(model=None):
    model = model if model is not None else trained_model()
    output = io.BytesIO()
    joblib.dump(model, output)
    payload = output.getvalue()
    digest = hashlib.sha256(payload).hexdigest()
    return {
        "model": model, "model_bytes": payload, "model_sha256": digest,
        "run_id": digest, "runtime_enabled": True,
        "metadata": {"task": TASK, "guideline_version": SCHEMA_ID, "model_sha256": digest, "runtime_enabled": False},
        "report": {"test": "stored report"},
    }


class AbsaRuntimeTests(unittest.TestCase):
    def setUp(self):
        clear_absa_runtime_cache()

    def test_only_explicit_sql_selection_and_warm_cache_avoids_model_blob(self):
        saved = artifact()
        metadata = {k: v for k, v in saved.items() if k not in {"model", "model_bytes"}}
        store = Mock()
        store.active_model_run.return_value = metadata
        store.get_model_run.return_value = {k: v for k, v in saved.items() if k != "model"}
        with patch("src.modeling.absa_runtime.AbsaAnnotationStore") as factory:
            factory.return_value.__enter__.return_value = store
            first = load_active_absa(server="server", database="db")
            second = load_active_absa(server="server", database="db")
            self.assertIs(first["model"], second["model"])
            self.assertEqual(first["model_sha256"], saved["model_sha256"])
            self.assertEqual(store.get_model_run.call_count, 1)
            self.assertEqual(store.active_model_run.call_count, 2)
            store.active_model_run.assert_called_with(include_model=False)
            store.active_model_run.return_value = None
            self.assertIsNone(load_active_absa())  # No latest/local/cache fallback.

    def test_rejects_inactive_or_wrong_task_before_loading_bytes(self):
        saved = artifact()
        store = Mock()
        saved["runtime_enabled"] = False
        store.active_model_run.return_value = saved
        with patch("src.modeling.absa_runtime.AbsaAnnotationStore") as factory, patch("src.modeling.absa_runtime.joblib.load") as loader:
            factory.return_value.__enter__.return_value = store
            with self.assertRaisesRegex(ValueError, "chưa được chọn"):
                load_active_absa()
            saved["runtime_enabled"] = True
            saved["metadata"]["task"] = "overall_sentiment"
            with self.assertRaisesRegex(ValueError, "Metadata"):
                load_active_absa()
            loader.assert_not_called()
            store.get_model_run.assert_not_called()

    def test_hash_and_model_type_are_checked(self):
        saved = artifact()
        selected = {k: v for k, v in saved.items() if k not in {"model", "model_bytes"}}
        saved["model_bytes"] += b"changed"
        store = Mock()
        store.active_model_run.return_value = selected
        store.get_model_run.return_value = saved
        with patch("src.modeling.absa_runtime.AbsaAnnotationStore") as factory, patch("src.modeling.absa_runtime.joblib.load") as loader:
            factory.return_value.__enter__.return_value = store
            with self.assertRaisesRegex(ValueError, "Bytes"):
                load_active_absa()
            loader.assert_not_called()
        wrong = artifact({"overall_model": True})
        store.active_model_run.return_value = {k: v for k, v in wrong.items() if k not in {"model", "model_bytes"}}
        store.get_model_run.return_value = wrong
        with patch("src.modeling.absa_runtime.AbsaAnnotationStore") as factory:
            factory.return_value.__enter__.return_value = store
            with self.assertRaisesRegex(ValueError, "Artifact"):
                load_active_absa()

    def test_cached_artifact_does_not_bypass_changed_current_approval(self):
        saved = artifact()
        store = Mock()
        store.active_model_run.return_value = saved
        store.get_model_run.return_value = saved
        with patch("src.modeling.absa_runtime.AbsaAnnotationStore") as factory:
            factory.return_value.__enter__.return_value = store
            load_active_absa()
            saved["runtime_enabled"] = False
            with self.assertRaisesRegex(ValueError, "chưa được chọn"):
                load_active_absa()
            self.assertEqual(store.get_model_run.call_count, 1)

    def test_selection_change_loads_new_digest_and_new_model(self):
        first = artifact()
        updated_model = trained_model()
        updated_model.sentiment_heads[0] = ConstantHead("negative")
        updated = artifact(updated_model)
        store = Mock()
        store.active_model_run.side_effect = [first, updated]
        store.get_model_run.side_effect = [first, updated]
        with patch("src.modeling.absa_runtime.AbsaAnnotationStore") as factory:
            factory.return_value.__enter__.return_value = store
            old = load_active_absa()
            new = load_active_absa()
        self.assertNotEqual(old["model_sha256"], new["model_sha256"])
        self.assertEqual(store.get_model_run.call_count, 2)
        review = pd.DataFrame({"text": ["excellent useful"]})
        self.assertEqual(apply_absa_model(review, new).pred_quality_sentiment.iloc[0], "negative")

    def test_uses_raw_only_and_keeps_duplicate_indexes_and_gold_unchanged(self):
        frame = pd.DataFrame({
            "review_id": ["raw", "oov", "empty", "spam", "mock", "invalid", "fallback"],
            "platform": ["tiki"] * 4 + ["mock_test", "tiki", "tiki"],
            "comment_text_raw": ["excellent useful", "zzzzzz", "", "excellent", "excellent", "excellent", ""],
            "comment_text": [""] * 6 + ["broken awful"],
            "comment_text_clean": ["excellent useful"] * 7,
            "text_model": ["excellent useful"] * 7,
            "absa_quality_sentiment": ["negative"] * 7,
            "aspect_sentiment": ["quality=negative"] * 7,
            "rating": [1] * 7,
            "is_spam": [False] * 3 + [True] + [False] * 3,
            "is_valid_for_text_analysis": [True] * 5 + [False, True],
        }, index=[7, 7, 9, 9, 9, 7, 7])
        original = frame.copy(deep=True)
        out = apply_absa_model(frame, artifact())
        self.assertEqual(out.index.tolist(), frame.index.tolist())
        self.assertEqual(out.absa_prediction_status.tolist(), ["predicted", "no_vocabulary", "not_eligible", "not_eligible", "not_eligible", "not_eligible", "predicted"])
        self.assertEqual(out.pred_quality_sentiment.tolist(), ["positive", "", "", "", "", "", "positive"])
        pd.testing.assert_frame_equal(frame, original)
        pd.testing.assert_frame_equal(out[original.columns], original)
        changed = apply_absa_model(frame.assign(rating=5, aspect_sentiment="service=positive", absa_quality_sentiment="mixed"), artifact())
        self.assertEqual(out.aspect_sentiment_predicted.tolist(), changed.aspect_sentiment_predicted.tolist())
        rows = absa_prediction_rows(out)
        self.assertEqual(rows.source_position.tolist(), [0, 6])
        self.assertEqual(rows.review_id.tolist(), ["raw", "fallback"])
        self.assertEqual(rows.text.tolist(), ["excellent useful", "broken awful"])
        self.assertEqual(rows.sentiment_label_VN.tolist(), ["Tích cực", "Tích cực"])
        self.assertNotIn("evidence", rows)

    def test_pairs_keep_review_then_aspect_order_and_their_own_scores(self):
        first, second = ASPECTS[0], ASPECTS[1]
        frame = pd.DataFrame({
            "text": ["a", "b", "c"], "review_id": ["1", "2", "3"], "product_id": [7, 8, 9],
            "absa_prediction_status": ["predicted", "needs_review", "predicted"],
            f"pred_{second}_sentiment": ["negative", "negative", "mixed"],
            f"pred_{first}_sentiment": ["positive", "positive", None],
            f"pred_{first}_presence_probability": [0.9, 0.8, 0.7],
            f"pred_{second}_negative_conditional_probability": [0.6, 0.5, 0.4],
        }, index=[5, 5, 5])
        rows = absa_prediction_rows(frame)
        self.assertEqual(list(zip(rows.source_position, rows.aspect, rows.sentiment)),
                         [(0, first, "positive"), (0, second, "negative"), (2, second, "mixed")])
        self.assertEqual(rows.source_index.tolist(), [5, 5, 5])
        self.assertEqual(rows.product_id.tolist(), [7, 7, 9])
        self.assertEqual(rows.platform.tolist(), ["", "", ""])
        self.assertEqual(rows.presence_probability.fillna(-1).tolist(), [0.9, -1, -1])
        self.assertEqual(rows.sentiment_probability.fillna(-1).tolist(), [-1, 0.6, -1])

    def test_unavailable_empty_and_predicted_no_pairs_are_distinct(self):
        frame = pd.DataFrame({"text": ["excellent useful", ""]}, index=[1, 1])
        missing = apply_absa_model(frame, None)
        self.assertEqual(missing.absa_prediction_status.tolist(), ["unavailable", "not_eligible"])
        self.assertTrue(absa_prediction_rows(missing).empty)
        model = trained_model()
        model.presence_heads[0] = ConstantHead(0)
        none_predicted = apply_absa_model(frame, artifact(model))
        self.assertEqual(none_predicted.absa_prediction_status.tolist(), ["predicted", "not_eligible"])
        self.assertEqual(none_predicted.aspect_sentiment_predicted.tolist(), ["", ""])
        self.assertTrue(absa_prediction_rows(none_predicted).empty)
        self.assertTrue(apply_absa_model(frame.iloc[:0], None).empty)

    def test_stale_source_predictions_are_cleared_when_model_is_unavailable(self):
        frame = pd.DataFrame({"text": ["excellent"], "pred_quality_sentiment": ["negative"], "aspect_sentiment_predicted": ["quality=negative"], "absa_prediction_status": ["predicted"]})
        out = apply_absa_model(frame, None)
        self.assertEqual(out.pred_quality_sentiment.tolist(), [""])
        self.assertEqual(out.aspect_sentiment_predicted.tolist(), [""])
        self.assertEqual(out.absa_prediction_status.tolist(), ["unavailable"])
        self.assertTrue(absa_prediction_rows(pd.DataFrame({"text": ["excellent"], "absa_prediction_status": [pd.NA]})).empty)


if __name__ == "__main__":
    unittest.main()
