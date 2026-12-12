"""CLI must distinguish unavailable sources from empty or completed crawls."""
import unittest
from contextlib import ExitStack
from unittest.mock import MagicMock, patch

from scripts import run_crawl


class RunCrawlSourceStatusTests(unittest.TestCase):
    def setUp(self):
        self.crawler = MagicMock()
        self.crawler.reviews = []
        self.crawler.last_error = None
        self.crawler.product_info = {
            "platform": "tiki", "product_id": "123", "shop_id": "shop-1",
            "product_name": "Product", "category": "Electronics",
        }
        self.crawler.save_raw_data.return_value = {"csv": "unused/tiki_raw.csv"}
        self.store = MagicMock()
        self.store.start_crawl_run.return_value = "run-1"
        self.store.upsert_reviews.return_value = 1

    def run_cli(self, platform="tiki", *, csv_only=False, preprocess=False):
        arguments = ["run_crawl.py", "--platform", platform, "--product_id", "123"]
        if platform == "shopee":
            arguments += ["--shop_id", "shop-1"]
        if csv_only:
            arguments.append("--csv_only")
        if not preprocess:
            arguments.append("--no_preprocess")
        with ExitStack() as stack:
            stack.enter_context(patch.object(run_crawl.sys, "argv", arguments))
            stack.enter_context(patch.object(run_crawl, "sqlserver_is_configured", return_value=True))
            self.store_factory = stack.enter_context(patch.object(run_crawl, "SQLServerStore", return_value=self.store))
            stack.enter_context(patch.object(run_crawl, "TikiCrawler", return_value=self.crawler))
            stack.enter_context(patch.object(run_crawl, "ShopeeCrawler", return_value=self.crawler))
            self.logger = stack.enter_context(patch.object(run_crawl, "logger"))
            self.preprocess = stack.enter_context(patch("scripts.run_preprocess.run_full_preprocessing"))
            return run_crawl.main()

    def test_blocked_source_fails_without_empty_writes_for_both_marketplaces(self):
        for platform in ("tiki", "shopee"):
            with self.subTest(platform=platform):
                self.setUp()
                self.crawler.last_error = "Source refused request (HTTP 403)."
                self.assertEqual(self.run_cli(platform, preprocess=True), 1)
                self.store.finish_crawl_run.assert_called_once_with(
                    run_id="run-1", status="failed", reviews_collected=0,
                    reviews_upserted=0, product=self.crawler.product_info,
                    error=self.crawler.last_error,
                )
                self.crawler.save_raw_data.assert_not_called()
                self.store.upsert_product.assert_not_called()
                self.store.upsert_reviews.assert_not_called()
                self.preprocess.assert_not_called()
                self.store.close.assert_called_once()
                self.assertFalse(any("HOÀN TẤT CÀO" in str(call) for call in self.logger.info.call_args_list))

    def test_partial_source_failure_preserves_reviews_and_error(self):
        self.crawler.reviews = [{"review_id": "r1", "product_id": "123"}]
        self.crawler.last_error = "Source refused next page (HTTP 403)."
        self.assertEqual(self.run_cli(preprocess=True), 1)
        self.crawler.save_raw_data.assert_called_once()
        self.store.upsert_reviews.assert_called_once_with(self.crawler.reviews, crawl_run_id="run-1")
        self.store.finish_crawl_run.assert_called_once_with(
            run_id="run-1", status="failed", reviews_collected=1,
            reviews_upserted=1, product=self.crawler.product_info,
            error=self.crawler.last_error,
        )
        self.preprocess.assert_called_once_with(raw_dir="data/raw", sync_sql_server=True)
        self.assertFalse(any("HOÀN TẤT CÀO" in str(call) for call in self.logger.info.call_args_list))

    def test_csv_only_source_failure_returns_failure_without_sql(self):
        self.crawler.last_error = "Source timed out."
        self.assertEqual(self.run_cli(csv_only=True), 1)
        self.store_factory.assert_not_called()
        self.assertTrue(any("Source timed out." in str(call) for call in self.logger.error.call_args_list))

    def test_genuinely_empty_source_finishes_as_no_reviews(self):
        self.assertEqual(self.run_cli(preprocess=True), 0)
        self.store.finish_crawl_run.assert_called_once_with(
            run_id="run-1", status="no_reviews", reviews_collected=0,
            reviews_upserted=0, product=self.crawler.product_info,
        )
        self.crawler.save_raw_data.assert_not_called()
        self.store.upsert_reviews.assert_not_called()
        self.preprocess.assert_not_called()

    def test_successful_source_keeps_completed_status(self):
        self.crawler.reviews = [{"review_id": "r1", "product_id": "123"}]
        self.assertEqual(self.run_cli(preprocess=True), 0)
        self.store.finish_crawl_run.assert_called_once_with(
            run_id="run-1", status="completed", reviews_collected=1,
            reviews_upserted=1, product=self.crawler.product_info,
        )
        self.preprocess.assert_called_once()
        self.store.close.assert_called_once()

    def test_unexpected_exception_still_records_failure_and_closes_store(self):
        self.crawler.fetch_product_reviews.side_effect = RuntimeError("Unexpected crawl failure")
        with self.assertRaisesRegex(RuntimeError, "Unexpected crawl failure"):
            self.run_cli()
        self.store.finish_crawl_run.assert_called_once_with(
            run_id="run-1", status="failed", reviews_collected=0,
            reviews_upserted=0, error="Unexpected crawl failure",
        )
        self.store.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
