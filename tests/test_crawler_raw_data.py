"""Raw snapshots must retain source text and identity across repeated crawls."""

import json
from pathlib import Path
import tempfile
import unittest

import pandas as pd

from src.crawler.base_crawler import BaseCrawler


class StubCrawler(BaseCrawler):
    def __init__(self):
        super().__init__(platform_name="tiki")

    def fetch_product_reviews(self, shop_id, product_id, max_reviews=100, category=None):
        return self.reviews

    def add(self, review_id="456", product_id="123", text="Good", rating=5):
        self.validate_and_add_review(
            review_id=review_id, shop_id="789", product_id=product_id,
            product_name="Product", rating=rating, comment_text=text,
            created_at="2026-12-11 12:00:00",
        )


class RawSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.crawler = StubCrawler()

    def save(self):
        paths = self.crawler.save_raw_data(self.directory.name)
        return json.loads(Path(paths["json"]).read_text(encoding="utf-8"))

    def test_repeat_crawl_updates_same_numeric_identity(self):
        self.crawler.add(text="Old")
        self.save()
        self.crawler.reset()
        self.crawler.add(text="Updated", rating=4)
        records = self.save()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["product_id"], "123")
        self.assertEqual(records[0]["review_id"], "456")
        self.assertEqual(records[0]["comment_text"], "Updated")
        self.assertEqual(records[0]["rating"], 4)

    def test_new_batch_keeps_old_literal_text_and_identifiers(self):
        for index, text in enumerate(("NA", "NULL", "", "001234", " Tiếng Việt\n原文 ")):
            self.crawler.add(review_id=f"00{index}", product_id="00123", text=text)
        before = self.save()
        self.crawler.reset()
        self.crawler.add(review_id="999", text="Another review")
        after = self.save()
        self.assertEqual(after[:len(before)], before)

    def test_duplicates_are_removed_from_first_batch_using_full_identity(self):
        self.crawler.add(text="Old")
        self.crawler.add(text="Updated")
        self.crawler.add(product_id="321", text="Other product")
        records = self.save()
        self.assertEqual(len(records), 2)
        self.assertEqual([row["comment_text"] for row in records], ["Updated", "Other product"])

    def test_legacy_snapshot_without_platform_still_updates_same_review(self):
        self.crawler.add(text="Old")
        legacy = pd.DataFrame(self.crawler.reviews).drop(columns=["platform"])
        legacy.to_csv(Path(self.directory.name) / "tiki_raw.csv", index=False)
        self.crawler.reset()
        self.crawler.add(text="Updated")
        records = self.save()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["platform"], "tiki")
        self.assertEqual(records[0]["comment_text"], "Updated")

    def test_unreadable_prior_snapshot_is_preserved(self):
        csv_path = Path(self.directory.name) / "tiki_raw.csv"
        json_path = Path(self.directory.name) / "tiki_raw.json"
        csv_path.write_text('"unterminated\n', encoding="utf-8")
        json_path.write_text('[{"preserved": true}]', encoding="utf-8")
        self.crawler.add()
        with self.assertRaises(RuntimeError):
            self.save()
        self.assertEqual(csv_path.read_text(encoding="utf-8"), '"unterminated\n')
        self.assertEqual(json.loads(json_path.read_text(encoding="utf-8")), [{"preserved": True}])


if __name__ == "__main__":
    unittest.main()
