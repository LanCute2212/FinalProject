"""Review responses must preserve text and report incomplete collection honestly."""
import unittest
from unittest.mock import MagicMock, patch

import requests

from src.crawler.tiki_crawler import TikiCrawler


class TikiCrawlerResponseTests(unittest.TestCase):
    def crawl(self, payloads, maximum=10):
        crawler = TikiCrawler()
        crawler.session.get = MagicMock(side_effect=[
            MagicMock(status_code=200, json=MagicMock(return_value=payload))
            for payload in payloads
        ])
        with patch.object(crawler, "get_product_info", return_value={
            "product_name": "Product", "category": "Category", "seller_id": "1",
        }), patch("src.crawler.tiki_crawler.time.sleep") as delay:
            crawler.fetch_product_reviews("auto", "123", max_reviews=maximum)
        return crawler, delay

    def test_http_200_error_or_missing_reviews_is_not_an_empty_product(self):
        for payload in (None, [], {"error": "access denied"}, {}, {"data": None},
                        {"data": {}}, {"data": [None]},
                        {"data": [], "error": "access denied"}):
            with self.subTest(payload=payload):
                crawler, _ = self.crawl([payload])
                self.assertEqual(crawler.reviews, [])
                self.assertTrue(crawler.last_error)

    def test_null_text_does_not_abort_remaining_reviews_or_change_raw_text(self):
        raw_text = "  Giao hàng nhanh\n  "
        crawler, delay = self.crawl([{"data": [
            {"id": 1, "rating": 5, "content": None},
            {"id": 2, "rating": 4, "content": raw_text},
        ], "paging": {"last_page": 1}}])
        self.assertEqual([r["comment_text"] for r in crawler.reviews], ["", raw_text])
        self.assertIsNone(crawler.last_error)
        self.assertEqual(crawler.session.get.call_count, 1)
        delay.assert_not_called()

    def test_missing_review_id_or_rating_is_not_invented(self):
        crawler, _ = self.crawl([{"data": [
            {"rating": 5, "content": "Missing ID"},
            {"id": 2, "content": "Missing rating"},
            {"id": 3, "rating": 4, "content": "Valid"},
        ], "paging": {"last_page": 1}}])
        self.assertEqual([r["review_id"] for r in crawler.reviews], ["3"])
        self.assertIsNone(crawler.last_error)

    def test_repeated_page_stops_unlimited_crawl_and_preserves_partial_data(self):
        page = {"data": [{"id": 1, "rating": 5, "content": "Review"}]}
        crawler, _ = self.crawl([page, page], maximum=0)
        self.assertEqual([r["review_id"] for r in crawler.reviews], ["1"])
        self.assertTrue(crawler.last_error)
        self.assertEqual(crawler.session.get.call_count, 2)

    def test_overlapping_pages_do_not_use_up_requested_limit_with_duplicates(self):
        first = {"id": 1, "rating": 5, "content": "One"}
        second = {"id": 2, "rating": 4, "content": "Two"}
        crawler, _ = self.crawl([
            {"data": [first]}, {"data": [first, second]},
        ], maximum=2)
        self.assertEqual([r["review_id"] for r in crawler.reviews], ["1", "2"])
        self.assertIsNone(crawler.last_error)

    def test_reaching_limit_does_not_delay_or_request_another_page(self):
        crawler, delay = self.crawl([
            {"data": [{"id": 1, "rating": 5, "content": "Review"}]},
        ], maximum=1)
        self.assertEqual(len(crawler.reviews), 1)
        self.assertIsNone(crawler.last_error)
        delay.assert_not_called()

    def test_invalid_later_page_preserves_collected_reviews_and_reports_error(self):
        for invalid in ({"error": "blocked"}, {"data": None}):
            with self.subTest(payload=invalid):
                crawler, _ = self.crawl([
                    {"data": [{"id": 1, "rating": 5, "content": "Review"}]}, invalid,
                ])
                self.assertEqual([row["review_id"] for row in crawler.reviews], ["1"])
                self.assertTrue(crawler.last_error)

    def test_retry_after_timeout_resets_error_and_reviews(self):
        crawler = TikiCrawler()
        crawler.session.get = MagicMock(side_effect=[
            requests.Timeout("timeout"),
            MagicMock(status_code=200, json=MagicMock(return_value={
                "data": [{"id": 1, "rating": 5, "content": "Review"}],
            })),
        ])
        with patch.object(crawler, "get_product_info", return_value={
            "product_name": "Product", "seller_id": "1",
        }):
            crawler.fetch_product_reviews("auto", "123", max_reviews=1)
            self.assertTrue(crawler.last_error)
            crawler.fetch_product_reviews("auto", "123", max_reviews=1)
        self.assertIsNone(crawler.last_error)
        self.assertEqual([row["review_id"] for row in crawler.reviews], ["1"])


if __name__ == "__main__":
    unittest.main()
