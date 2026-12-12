"""Shopee pagination must preserve unique source reviews and source failures."""
import unittest
from unittest.mock import MagicMock, patch

import requests

from src.crawler.shopee_crawler import ShopeeCrawler


def review(review_id, **overrides):
    return {"cmtid": review_id, "rating_star": 4, "comment": "Sản phẩm dùng tốt", **overrides}


def page(*reviews, **overrides):
    return {"error": 0, "error_msg": None, "data": {"ratings": list(reviews)}, **overrides}


class ShopeeCrawlerTests(unittest.TestCase):
    def response(self, payload, status=200):
        response = MagicMock(status_code=status)
        response.json.return_value = payload
        return response

    def crawl(self, responses, max_reviews=10):
        crawler = ShopeeCrawler()
        crawler.session.get = MagicMock(side_effect=responses)
        with patch("src.crawler.shopee_crawler.time.sleep") as sleep:
            crawler.fetch_product_reviews(shop_id="1", product_id="2", max_reviews=max_reviews)
        return crawler, sleep

    def test_nonpositive_limit_crawls_all_pages_until_empty(self):
        for maximum in (0, -1):
            with self.subTest(max_reviews=maximum):
                crawler, _ = self.crawl([
                    self.response(page(review(1))),
                    self.response(page(review(2))),
                    self.response(page()),
                ], max_reviews=maximum)
                self.assertEqual([row["review_id"] for row in crawler.reviews], ["1", "2"])
                self.assertIsNone(crawler.last_error)
                self.assertEqual([call.kwargs["params"]["offset"] for call in crawler.session.get.call_args_list], [0, 20, 40])

    def test_requested_cap_counts_unique_reviews_and_avoids_final_sleep(self):
        crawler, sleep = self.crawl([
            self.response(page(review(1), review(1))),
            self.response(page(review(1), review(2), review(3))),
        ], max_reviews=2)
        self.assertEqual([row["review_id"] for row in crawler.reviews], ["1", "2"])
        self.assertIsNone(crawler.last_error)
        self.assertEqual(crawler.session.get.call_count, 2)
        sleep.assert_called_once()

    def test_first_page_meeting_cap_does_not_sleep(self):
        crawler, sleep = self.crawl([self.response(page(review(1), review(2)))], max_reviews=1)
        self.assertEqual(len(crawler.reviews), 1)
        self.assertIsNone(crawler.last_error)
        sleep.assert_not_called()

    def test_repeated_page_stops_all_mode_and_retains_unique_partial_reviews(self):
        crawler, sleep = self.crawl([
            self.response(page(review(1), review(2))),
            self.response(page(review(2), review(1))),
        ], max_reviews=0)
        self.assertEqual([row["review_id"] for row in crawler.reviews], ["1", "2"])
        self.assertEqual(crawler.session.get.call_count, 2)
        self.assertIn("trang bị lặp", crawler.last_error)
        sleep.assert_called_once()

    def test_application_error_over_http_200_is_not_an_empty_product(self):
        payloads = [
            {"error": 90309999, "error_msg": "blocked"},
            page(error=90309999),
            page(error_msg="temporarily unavailable"),
        ]
        for payload in payloads:
            with self.subTest(payload=payload):
                crawler, sleep = self.crawl([self.response(payload)])
                self.assertEqual(crawler.reviews, [])
                self.assertIn("lỗi ứng dụng", crawler.last_error)
                sleep.assert_not_called()

    def test_malformed_payload_is_not_an_empty_product(self):
        payloads = [
            None, [], {}, {"data": None}, {"data": {}},
            {"data": {"ratings": None}}, {"data": {"ratings": {}}},
            {"data": {"ratings": [None]}}, {"data": {"ratings": ["review"]}},
        ]
        for payload in payloads:
            with self.subTest(payload=payload):
                crawler, sleep = self.crawl([self.response(payload)])
                self.assertEqual(crawler.reviews, [])
                self.assertIn("không hợp lệ", crawler.last_error)
                sleep.assert_not_called()

    def test_genuine_empty_product_has_no_source_error(self):
        crawler, sleep = self.crawl([self.response(page())])
        self.assertEqual(crawler.reviews, [])
        self.assertIsNone(crawler.last_error)
        sleep.assert_not_called()

    def test_missing_ids_are_skipped_and_missing_rating_is_not_five_stars(self):
        crawler, _ = self.crawl([
            self.response(page(
                {"rating_star": 5, "orderid": 42},
                review(None), review(" "), {"cmtid": 1, "comment": "No rating"},
                review(2),
            )),
            self.response(page()),
        ])
        self.assertEqual([row["review_id"] for row in crawler.reviews], ["2"])
        self.assertEqual(crawler.reviews[0]["rating"], 4)
        self.assertIsNone(crawler.last_error)

    def test_page_without_usable_ids_stops_without_invented_reviews(self):
        crawler, sleep = self.crawl([self.response(page(review(None), {"rating_star": 5}))], max_reviews=0)
        self.assertEqual(crawler.reviews, [])
        self.assertIsNotNone(crawler.last_error)
        self.assertEqual(crawler.session.get.call_count, 1)
        sleep.assert_not_called()

    def test_later_source_failure_retains_first_page(self):
        for failure in (
            self.response({}, status=403), requests.Timeout("timed out"),
            self.response(page(error=90309999)), self.response({"data": None}),
        ):
            with self.subTest(failure=type(failure).__name__):
                crawler, _ = self.crawl([self.response(page(review(1))), failure], max_reviews=0)
                self.assertEqual([row["review_id"] for row in crawler.reviews], ["1"])
                self.assertIsNotNone(crawler.last_error)

    def test_reused_crawler_does_not_keep_previous_error_or_ids(self):
        crawler, _ = self.crawl([self.response({}, status=403)])
        crawler.session.get = MagicMock(side_effect=[self.response(page(review(1)))])
        with patch("src.crawler.shopee_crawler.time.sleep"):
            crawler.fetch_product_reviews(shop_id="1", product_id="2", max_reviews=1)
        self.assertEqual([row["review_id"] for row in crawler.reviews], ["1"])
        self.assertIsNone(crawler.last_error)


if __name__ == "__main__":
    unittest.main()
