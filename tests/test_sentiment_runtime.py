"""The dashboard must infer from the approved learned model, including failures."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from src.modeling.sentiment_runtime import apply_sentiment_model, model_inputs
from src.sentiment_schema import LABELS, SCHEMA_ID
from scripts.run_eda import build_report
from ui.analysis_cache import cached_report, clear_report_cache
from ui.evidence import evidence_rows
from ui.reporting import attention_summary, review_attention_rows


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.paths = {name: root / name for name in ("model", "metadata", "approval")}
        model = Pipeline([("features", TfidfVectorizer()), ("classifier", LogisticRegression(C=10))])
        model.fit(["awful broken", "terrible broken", "great excellent", "excellent wonderful", "excellent broken", "great terrible"],
                  ["negative", "negative", "positive", "positive", "mixed", "mixed"])
        joblib.dump(model, self.paths["model"])
        digest = hashlib.sha256(self.paths["model"].read_bytes()).hexdigest()
        self.paths["metadata"].write_text(json.dumps({"label_schema": SCHEMA_ID, "classes": list(LABELS), "model_sha256": digest}), encoding="utf-8")
        self.paths["approval"].write_text(json.dumps({"runtime_enabled": True, "runtime_scope": "project_dashboard", "model_sha256": digest}), encoding="utf-8")

    def frame(self):
        return pd.DataFrame({"comment_text_raw": ["awful broken", "great excellent", "excellent broken", "zzzzunseen", "", "spam", "mock"],
                             "text_model": ["awful broken", "great excellent", "excellent broken", "zzzzunseen", "great excellent", "great excellent", "great excellent"],
                             "rating": [5, 1, 5, 1, 5, 5, 5], "is_valid_for_text_analysis": [True] * 7,
                             "is_spam": [False] * 5 + [True, False], "platform": ["tiki"] * 6 + ["mock_test"]})

    def test_prediction_ignores_stars_and_never_classifies_spam_blank_or_mock(self):
        frame = self.frame()
        result = apply_sentiment_model(frame, self.paths)
        self.assertEqual(result.sentiment_predicted.tolist(), ["negative", "positive", "mixed", "", "", "", ""])
        self.assertEqual(result.loc[3, "sentiment_status"], "no_vocabulary")
        self.assertEqual(result.loc[3, "sentiment_display"], "Chưa có dự đoán")
        self.assertEqual(result.loc[4:, "sentiment_status"].tolist(), ["not_eligible"] * 3)
        self.assertNotIn("sentiment_predicted", frame)
        changed = apply_sentiment_model(frame.assign(rating=3), self.paths)
        self.assertEqual(result.sentiment_predicted.tolist(), changed.sentiment_predicted.tolist())

    def test_unapproved_model_and_changed_artifact_raise_without_guessing(self):
        approval = json.loads(self.paths["approval"].read_text())
        approval["runtime_enabled"] = False
        self.paths["approval"].write_text(json.dumps(approval))
        with self.assertRaisesRegex(ValueError, "Mô hình"):
            apply_sentiment_model(self.frame(), self.paths)
        approval["runtime_enabled"] = True
        self.paths["approval"].write_text(json.dumps(approval))
        with self.paths["model"].open("ab") as f:
            f.write(b"changed")
        with self.assertRaisesRegex(ValueError, "Mô hình"):
            apply_sentiment_model(self.frame(), self.paths)

    def test_raw_inputs_use_the_same_preprocessor_once_per_unique_text(self):
        with patch("src.preprocessing.pipeline.PreprocessingPipeline") as pipeline:
            pipeline.return_value.process_single_text.return_value = {"comment_text_segmented": "giao_hàng tốt"}
            result = model_inputs(pd.DataFrame({"comment_text_raw": ["Giao hàng tốt", "Giao hàng tốt"]}))
        self.assertEqual(result.tolist(), ["giao_hàng tốt", "giao_hàng tốt"])
        pipeline.return_value.process_single_text.assert_called_once_with("Giao hàng tốt")

    def test_duplicate_indexes_keep_predictions_on_their_own_rows(self):
        frame = self.frame()
        frame.index = pd.Index([7, 7, 9, 9, 9, 7, 7], name='source_row')
        original = frame.copy(deep=True)
        result = apply_sentiment_model(frame, self.paths)
        self.assertEqual(result.sentiment_predicted.tolist(), ['negative', 'positive', 'mixed', '', '', '', ''])
        self.assertEqual(result.sentiment_status.tolist(), ['predicted'] * 3 + ['no_vocabulary'] + ['not_eligible'] * 3)
        pd.testing.assert_index_equal(result.index, frame.index)
        pd.testing.assert_frame_equal(result[frame.columns], original)
        pd.testing.assert_frame_equal(frame, original)

    def test_raw_preprocessing_with_duplicate_indexes_preserves_other_rows(self):
        frame = pd.DataFrame({'text_model': ['great excellent', '', ''],
                              'comment_text_raw': ['ignored raw', 'Broken', 'Great']}, index=[4, 4, 4])
        with patch('src.preprocessing.pipeline.PreprocessingPipeline') as factory:
            factory.return_value.process_single_text.side_effect = lambda text: {'comment_text_segmented': text.lower()}
            result = model_inputs(frame)
        self.assertEqual(result.tolist(), ['great excellent', 'broken', 'great'])
        self.assertEqual(result.index.tolist(), [4, 4, 4])
        self.assertEqual(factory.return_value.process_single_text.call_count, 2)

    def test_mock_platform_whitespace_and_case_do_not_enable_prediction(self):
        frame = pd.DataFrame({'comment_text_raw': ['great excellent'] * 3,
                              'text_model': ['great excellent'] * 3,
                              'platform': ['MOCK_TIKI', ' mock_tiki ', 'TiKi']})
        result = apply_sentiment_model(frame, self.paths)
        self.assertEqual(result.sentiment_predicted.tolist(), ['', '', 'positive'])
        self.assertEqual(result.sentiment_status.tolist(), ['not_eligible', 'not_eligible', 'predicted'])

    def test_report_cache_invalidates_when_only_model_prediction_changes(self):
        clear_report_cache()
        frame = pd.DataFrame({"rating": [5], "comment_text_clean": ["sản phẩm tốt"], "is_valid_for_analysis": [True], "sentiment_predicted": ["negative"]})
        a, _ = cached_report(frame, {}, build_report)
        b, _ = cached_report(frame.assign(sentiment_predicted="positive"), {}, build_report)
        self.assertEqual(a.iloc[0].rating_text_contradiction, "HIGH_RATING_WITH_NEGATIVE_SIGNAL")
        self.assertEqual(b.iloc[0].rating_text_contradiction, "NONE")

    def test_attention_and_evidence_include_high_star_negative_review(self):
        frame = pd.DataFrame({"review_id": ["a", "b", "c"], "rating": [5, 1, 5],
                              "sentiment_predicted": ["negative", "positive", "mixed"],
                              "category": ["Sách > Book A", "Sách > Book B", "Điện tử > Cable"],
                              "like_count": [8, 10, 1], "is_valid_for_analysis": [True] * 3})
        self.assertEqual(review_attention_rows(frame).review_id.tolist(), ["a", "c"])
        self.assertEqual(attention_summary(frame)["count"], 2)
        for criterion, expected in (({"kind": "category_group", "value": "Sách"}, ["a", "b"]),
                                    ({"kind": "liked_unfavorable"}, ["a"]),
                                    ({"kind": "category_unfavorable", "value": "Điện tử > Cable"}, ["c"]),
                                    ({"kind": "sentiment", "value": "mixed"}, ["c"])):
            self.assertEqual(evidence_rows(frame, criterion, {}).review_id.tolist(), expected)

    def test_month_evidence_matches_only_reviews_counted_in_sentiment_trend(self):
        frame = pd.DataFrame({"review_id": ["known", "unknown"], "rating": [5, 5],
                              "created_at": pd.to_datetime(["2026-12-01", "2026-12-02"]),
                              "sentiment_predicted": ["positive", ""]})
        rows = evidence_rows(frame, {"kind": "month", "value": "2026-12"}, {})
        self.assertEqual(rows.review_id.tolist(), ["known"])


if __name__ == "__main__":
    unittest.main()
