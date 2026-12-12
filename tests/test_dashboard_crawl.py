import queue
import unittest
import json
from unittest.mock import MagicMock, patch

import pandas as pd
from streamlit.testing.v1 import AppTest
import app
from src.preprocessing.spam_detector import SpamDetector


class DashboardCrawlerPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.crawler = MagicMock()
        self.crawler.reviews = [{"platform": "tiki", "product_id": "p1", "review_id": "r1", "comment_text": "good"}]
        self.crawler.product_info = {"platform": "tiki", "product_id": "p1", "shop_id": "s1",
                                     "product_name": "Product", "category": "Electronics"}
        self.crawler.save_raw_data.return_value = {"csv": "raw.csv"}
        self.store = MagicMock()
        self.store.start_crawl_run.return_value = "run-1"
        self.store.upsert_reviews_with_stats.return_value = {"received": 1, "unique": 1, "inserted": 1,
                                                            "updated": 0, "duplicates_in_batch": 0, "processed": 1}
        self.store.upsert_reviews.return_value = 1
        self.store.load_reviews_dataframe.return_value = pd.DataFrame()
        self.events = queue.Queue()

    def run_worker(self, preprocess=False, platform="tiki"):
        with patch("src.crawler.tiki_crawler.TikiCrawler", return_value=self.crawler), \
             patch("app.SQLServerStore", return_value=self.store), \
             patch("app._classify_collected_reviews", side_effect=lambda frame, **kwargs: frame.assign(sentiment_predicted="positive", sentiment_display="Tích cực")):
            app._crawl_worker(platform=platform, product_id="p1", shop_id="auto", product_name="Product",
                              category="Electronics", max_reviews=10, output_dir="data/raw",
                              run_preprocess=preprocess, log_queue=self.events,
                              sql_server="localhost", database_name="customer_voice_analytics")
        return next(event for event in list(self.events.queue)
                    if isinstance(event, dict) and event.get("type") == "result")

    def test_sql_server_crawl_records_actual_new_and_existing_counts(self):
        result = self.run_worker()
        self.store.upsert_reviews_with_stats.assert_called_once()
        raw_records = self.store.upsert_reviews_with_stats.call_args.args[0]
        self.assertEqual(self.store.upsert_reviews_with_stats.call_args.kwargs, {"crawl_run_id": "run-1"})
        self.assertEqual(raw_records[0]["comment_text"], "good")
        self.assertFalse(raw_records[0]["is_valid_for_analysis"])
        self.assertIsNone(raw_records[0]["comment_text_clean"])
        self.assertNotIn("filter_status", self.crawler.reviews[0])
        self.store.upsert_reviews.assert_not_called()
        self.store.finish_crawl_run.assert_called_once_with(run_id="run-1", status="completed", reviews_collected=1,
                                                          reviews_upserted=1, product=self.crawler.product_info)
        self.assertEqual((result["inserted"], result["updated"], result["not_received"]), (1, 0, 9))
        self.assertFalse(result["analysis_ready"])
        self.assertEqual(list(self.events.queue)[-1], "__DONE__")
        self.store.close.assert_called_once()

    def test_crawler_exception_marks_run_failed_and_no_false_success(self):
        self.crawler.product_info = {}
        self.crawler.fetch_product_reviews.side_effect = RuntimeError("crawl failed")
        result = self.run_worker()
        self.assertEqual(result["status"], "failed")
        self.assertFalse(result["analysis_ready"])
        self.store.finish_crawl_run.assert_called_once_with(run_id="run-1", status="failed", reviews_collected=0,
                                                          reviews_upserted=0, error="crawl failed", product={})

    def test_preparation_uses_product_history_but_only_upserts_current_batch(self):
        self.store.load_reviews_dataframe.return_value = pd.DataFrame([
            {"platform": "tiki", "product_id": "p1", "review_id": "old", "comment_text": "same text", "old_only_extra": "keep"},
            {"platform": "tiki", "product_id": "p1", "review_id": "r1", "comment_text": "stale text"},
            {"platform": "shopee", "product_id": "p1", "review_id": "other", "comment_text": "different shop"},
            {"platform": "tiki", "product_id": "p2", "review_id": "other2", "comment_text": "different product"},
        ])
        pipeline = MagicMock()
        pipeline.process_dataframe.side_effect = lambda frame: frame.assign(is_valid_for_analysis=True)
        with patch("app.PreprocessingPipeline", return_value=pipeline), \
             patch("scripts.run_preprocess.run_full_preprocessing") as global_preprocessing:
            result = self.run_worker(preprocess=True)
        context = pipeline.process_dataframe.call_args.args[0]
        self.assertEqual(context.review_id.tolist(), ["old", "r1"])
        self.assertEqual(context.comment_text.tolist(), ["same text", "good"])
        prepared = self.store.upsert_reviews.call_args.args[0]
        self.assertEqual([record["review_id"] for record in prepared], ["r1"])
        self.assertNotIn("old_only_extra", prepared[0])
        global_preprocessing.assert_not_called()
        self.assertTrue(result["analysis_ready"])
        self.assertTrue(result["preprocessing_ok"])

    def test_preparation_failure_preserves_raw_and_reports_partial(self):
        self.crawler.reviews[0]["raw_payload"] = None
        pipeline = MagicMock()
        pipeline.process_dataframe.side_effect = RuntimeError("prepare failed")
        with patch("app.PreprocessingPipeline", return_value=pipeline):
            result = self.run_worker(preprocess=True)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["sql_saved"])
        self.assertFalse(result["analysis_ready"])
        self.assertEqual(self.store.finish_crawl_run.call_args.kwargs["status"], "failed")
        self.assertEqual(self.store.finish_crawl_run.call_args.kwargs["reviews_upserted"], 1)
        raw = self.store.upsert_reviews_with_stats.call_args.args[0][0]
        self.assertEqual(raw["filter_status"], "PENDING_PREPARATION")
        self.assertFalse(raw["is_valid_for_analysis"])
        self.assertFalse(raw["is_valid_for_text_analysis"])
        self.assertIsNone(raw["comment_text_clean"])
        self.assertIsNone(raw["comment_text_segmented"])
        self.assertIn("raw_payload", raw)
        self.assertIsNone(raw["raw_payload"])

    def test_history_read_failure_does_not_silently_prepare_without_context(self):
        self.store.load_reviews_dataframe.side_effect = RuntimeError("context unavailable")
        with patch("app.PreprocessingPipeline") as pipeline:
            result = self.run_worker(preprocess=True)
        pipeline.assert_not_called()
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["analysis_ready"])

    def test_empty_source_does_not_mean_analysis_is_ready(self):
        self.crawler.reviews = []
        self.store.upsert_reviews_with_stats.return_value = {"received": 0, "unique": 0, "inserted": 0,
                                                            "updated": 0, "duplicates_in_batch": 0, "processed": 0}
        result = self.run_worker(preprocess=True)
        self.assertEqual(result["status"], "no_reviews")
        self.assertFalse(result["analysis_ready"])
        self.crawler.save_raw_data.assert_not_called()

    def test_unconfirmed_prepared_write_stays_partial(self):
        self.store.upsert_reviews.return_value = 0
        pipeline = MagicMock()
        pipeline.process_dataframe.side_effect = lambda frame: frame.assign(is_valid_for_analysis=True)
        with patch("app.PreprocessingPipeline", return_value=pipeline):
            result = self.run_worker(preprocess=True)
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["analysis_ready"])

    def test_history_failure_after_prepared_write_keeps_ready_result_and_open_action(self):
        pipeline = MagicMock()
        pipeline.process_dataframe.side_effect = lambda frame: frame.assign(is_valid_for_analysis=True)
        self.store.finish_crawl_run.side_effect = RuntimeError("history update failed")
        with patch("app.PreprocessingPipeline", return_value=pipeline):
            result = self.run_worker(preprocess=True)
        self.store.upsert_reviews.assert_called_once()
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["analysis_ready"])
        self.assertTrue(result["preprocessing_ok"])
        self.assertTrue(result["sql_saved"])
        script = (
            "import json\nimport streamlit as st\nfrom ui.collection import _render_result\n"
            "def open_product(platform, product_id):\n    st.session_state.opened = [platform,product_id]\n"
            f"result=json.loads({json.dumps(result, ensure_ascii=False)!r})\n"
            "_render_result(result,open_product)\n"
        )
        app_test = AppTest.from_string(script, default_timeout=20).run()
        self.assertFalse(app_test.exception)
        self.assertTrue(any("lịch sử" in item.value for item in app_test.warning))
        self.assertFalse(any("chưa hoàn tất việc chuẩn bị" in item.value for item in app_test.warning))
        self.assertFalse(app_test.button(key="collection_open_product").disabled)
        app_test.button(key="collection_open_product").click().run()
        self.assertEqual(app_test.session_state["opened"], ["tiki", "p1"])

    def test_recrawling_unchanged_canonical_subset_is_idempotent(self):
        text = "Chất lượng sản phẩm tốt, dùng ổn định"
        canonical = {"platform": "tiki", "product_id": "p1", "review_id": "r1", "comment_text": text,
                     "is_duplicate": False, "is_valid_for_analysis": True, "comment_text_clean": text}
        duplicate = {"platform": "tiki", "product_id": "p1", "review_id": "r2", "comment_text": text,
                     "is_duplicate": True, "is_valid_for_analysis": False, "comment_text_clean": text}
        # Deliberately return the duplicate first: SQL row order is not a
        # substitute for the stored canonical ownership of identical content.
        database = {"r2": duplicate.copy(), "r1": canonical.copy()}
        untouched_duplicate = duplicate.copy()
        operations = []

        def history():
            operations.append("read")
            return pd.DataFrame(list(database.values())).copy(deep=True)

        def write_rows(records):
            for record in records:
                database[record["review_id"]].update(record)
            return len(records)

        def write_pending(records, crawl_run_id):
            operations.append("raw")
            write_rows(records)
            return {"received": 1, "unique": 1, "inserted": 0, "updated": 1,
                    "duplicates_in_batch": 0, "processed": 1}

        def prepare(frame):
            prepared = frame.copy()
            prepared["comment_text_clean"] = prepared["comment_text"]
            prepared = SpamDetector.mark_duplicates(prepared, duplicate_key_columns=["platform", "product_id"])
            prepared["is_valid_for_analysis"] = ~prepared["is_duplicate"]
            return prepared

        self.crawler.reviews = [{key: canonical[key] for key in ("platform", "product_id", "review_id", "comment_text")}]
        self.store.load_reviews_dataframe.side_effect = history
        self.store.upsert_reviews_with_stats.side_effect = write_pending
        self.store.upsert_reviews.side_effect = write_rows
        pipeline = MagicMock()
        pipeline.process_dataframe.side_effect = prepare
        with patch("app.PreprocessingPipeline", return_value=pipeline):
            for _ in range(2):
                self.events = queue.Queue()
                result = self.run_worker(preprocess=True)
                self.assertTrue(result["analysis_ready"])
                self.assertFalse(database["r1"]["is_duplicate"])
                self.assertTrue(database["r1"]["is_valid_for_analysis"])
                self.assertEqual(database["r2"], untouched_duplicate)
                self.assertEqual(pipeline.process_dataframe.call_args.args[0].review_id.tolist(), ["r1", "r2"])
                self.assertNotIn("__priority", database["r1"])
        self.assertEqual(operations, ["read", "raw", "read", "raw"])
        self.assertEqual(self.store.load_reviews_dataframe.call_count, 2)
        for call in self.store.upsert_reviews.call_args_list:
            self.assertEqual([row["review_id"] for row in call.args[0]], ["r1"])

    def test_editing_canonical_review_restores_historical_duplicate_without_overwriting_metadata(self):
        text = "Chất lượng sản phẩm tốt, dùng ổn định"
        source = [
            {"platform": "tiki", "product_id": "p1", "review_id": review_id,
             "shop_id": "s1", "product_name": "Product", "category": "Electronics",
             "rating": 5, "comment_text": content, "raw_payload": '{"source":"original"}'}
            for review_id, content in (("r1", text), ("r2", text),
                                       ("r3", "Đóng gói cẩn thận, giao hàng đúng hẹn"))
        ]
        pipeline = app.PreprocessingPipeline()
        database = {row["review_id"]: row for row in pipeline.process_dataframe(pd.DataFrame(source)).to_dict("records")}
        database["r2"].update(sentiment_manual="positive", sentiment_source="manual",
                              sentiment_predicted="positive", sentiment_model_sha256="historical-model",
                              followup_note="Đã đối chiếu", last_seen_run_id="old-run")
        historical_before = database["r2"].copy()
        unrelated_before = database["r3"].copy()

        def write_rows(records):
            for record in records:
                database[record["review_id"]].update(record)
            return len(records)

        def write_pending(records, crawl_run_id):
            write_rows(records)
            return {"received": 1, "unique": 1, "inserted": 0, "updated": 1,
                    "duplicates_in_batch": 0, "processed": 1}

        self.store.load_reviews_dataframe.side_effect = lambda: pd.DataFrame(list(database.values())).copy(deep=True)
        self.store.upsert_reviews_with_stats.side_effect = write_pending
        self.store.upsert_reviews.side_effect = write_rows
        self.crawler.reviews = [{**source[0], "comment_text": "Sản phẩm bị hỏng sau một tuần sử dụng"}]
        with patch("app.PreprocessingPipeline", return_value=pipeline):
            result = self.run_worker(preprocess=True)

        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["analysis_ready"])
        self.assertFalse(database["r2"]["is_duplicate"])
        self.assertTrue(database["r2"]["is_valid_for_analysis"])
        self.assertTrue(database["r2"]["is_valid_for_text_analysis"])
        self.assertEqual(database["r2"]["filter_status"], "VALID")
        self.assertEqual(database["r3"], unrelated_before)
        prepared = self.store.upsert_reviews.call_args.args[0]
        self.assertEqual([row["review_id"] for row in prepared], ["r1", "r2"])
        historical_patch = prepared[1]
        for column in ("comment_text", "comment_text_raw", "raw_payload", "sentiment_manual", "sentiment_source",
                       "sentiment_predicted", "sentiment_model_sha256", "followup_note", "last_seen_run_id"):
            self.assertNotIn(column, historical_patch)
            self.assertEqual(database["r2"][column], historical_before[column])
        self.assertEqual((result["collected"], result["updated"], result["inserted"]), (1, 1, 0))
        self.assertEqual(result["predicted_reviews"], 1)
        self.assertEqual(len(result["preview"]), 1)
        self.assertEqual(self.store.finish_crawl_run.call_args.kwargs["reviews_upserted"], 1)


if __name__ == "__main__":
    unittest.main()
