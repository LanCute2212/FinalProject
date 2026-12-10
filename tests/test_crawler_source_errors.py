"""An unavailable marketplace must be distinct from a genuinely empty product."""
import queue
import unittest
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest
from src.crawler.tiki_crawler import TikiCrawler
from src.crawler.shopee_crawler import ShopeeCrawler


class SourceErrorTests(unittest.TestCase):
    def response(self, status, data):
        response = MagicMock(status_code=status)
        response.json.return_value = data
        return response

    def run_source(self, cls, responses):
        crawler = cls()
        crawler.session.get = MagicMock(side_effect=responses)
        with patch.object(TikiCrawler, "get_product_info", return_value={"product_name":"Test", "category":"Test", "seller_id":"1"}), \
             patch("time.sleep"):
            crawler.fetch_product_reviews(shop_id="1", product_id="1", max_reviews=2)
        return crawler

    def test_http_403_is_preserved_for_both_marketplaces(self):
        for cls in (TikiCrawler, ShopeeCrawler):
            with self.subTest(source=cls.__name__):
                crawler = self.run_source(cls, [self.response(403, {})])
                self.assertEqual(crawler.reviews, [])
                self.assertIn("HTTP 403", crawler.last_error)

    def test_real_empty_response_has_no_source_error(self):
        for cls, data in ((TikiCrawler, {"data": []}), (ShopeeCrawler, {"data": {"ratings": []}})):
            crawler = self.run_source(cls, [self.response(200, data)])
            self.assertEqual(crawler.reviews, [])
            self.assertIsNone(crawler.last_error)

    def test_partial_reviews_are_retained_when_next_page_is_blocked(self):
        for cls, data in ((TikiCrawler, {"data":[{"id":1, "rating":5, "content":"Very good"}]}),
                          (ShopeeCrawler, {"data":{"ratings":[{"cmtid":1, "rating_star":5, "comment":"Very good"}]}})):
            crawler = self.run_source(cls, [self.response(200, data), self.response(403, {})])
            self.assertEqual(len(crawler.reviews), 1)
            self.assertIn("HTTP 403", crawler.last_error)

    def test_worker_records_blocked_source_as_failed_and_does_not_write_empty_rows(self):
        import app
        crawler = MagicMock(reviews=[], last_error="Tiki từ chối dữ liệu (HTTP 403).")
        store = MagicMock()
        events = queue.Queue()
        with patch("src.crawler.tiki_crawler.TikiCrawler", return_value=crawler), patch.object(app, "SQLServerStore", return_value=store):
            app._crawl_worker(platform="tiki", product_id="1", shop_id="auto", product_name="Test", category="Test",
                              max_reviews=10, output_dir="unused", run_preprocess=True, log_queue=events,
                              sql_server="localhost", database_name="isolated")
        result = next(item for item in events.queue if isinstance(item, dict) and item.get("type") == "result")
        self.assertEqual(result["status"], "failed")
        self.assertIn("403", result["source_warning"])
        store.upsert_reviews_with_stats.assert_not_called()
        self.assertEqual(store.finish_crawl_run.call_args.kwargs["status"], "failed")

    def test_user_sees_source_error_on_failed_collection(self):
        app = AppTest.from_string('''
from ui.collection import _render_result
_render_result({"status":"failed", "source_warning":"Tiki từ chối dữ liệu (HTTP 403)."}, lambda *args:None)
''').run()
        self.assertFalse(app.exception)
        self.assertTrue(any("HTTP 403" in item.value for item in app.warning))


if __name__ == "__main__":
    unittest.main()
