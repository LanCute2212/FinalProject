import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from src.storage.manual_labels import (
    MANUAL_LABEL_COLUMNS,
    export_shared_labels,
    load_shared_labels,
    normalize_labels,
    save_shared_label,
    sync_labels_from_csv,
    sync_labels_from_frame,
)
from src.storage.sql_server_store import ManualLabelConflictError


def label(review_id="0001", platform="tiki", sentiment="Tích cực", **overrides):
    return {
        "review_id": review_id, "platform": platform,
        "product_name": "Sản phẩm", "category": "Gia dụng", "rating": 5,
        "text": "Đóng gói cẩn thận, dùng tốt.",
        "text_model": "đóng_gói cẩn_thận dùng tốt",
        "sentiment_manual": sentiment, "aspects_manual": "quality, packaging",
        "sentiment_source": "manual", "labelled_at": "2026-12-06 08:00:00",
        "annotated_at": "2026-12-06 08:00:00", **overrides,
    }


class FakeDatabase:
    def __init__(self, rows=(), reviews=()):
        self.rows = {(row["platform"], row["review_id"]): {**copy.deepcopy(row), "revision": 1} for row in rows}
        self.reviews = pd.DataFrame(reviews, columns=["platform", "review_id"])
        self.saved = []
        self.race_record = None
        self.raise_on_read = False

    def factory(self):
        return FakeStore(self)


class FakeStore:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def load_manual_labels_dataframe(self):
        if self.db.raise_on_read:
            raise ConnectionError("SQL không kết nối")
        return pd.DataFrame(copy.deepcopy(list(self.db.rows.values())), columns=MANUAL_LABEL_COLUMNS + ["revision"])

    def load_reviews_dataframe(self):
        return self.db.reviews.copy()

    def save_manual_label(self, record, expected_revision=None):
        key = (record["platform"], record["review_id"])
        if self.db.race_record is not None:
            concurrent = self.db.race_record
            self.db.race_record = None
            self.db.rows[key] = {**copy.deepcopy(concurrent), "revision": 1}
        current = self.db.rows.get(key)
        revision = current["revision"] if current else None
        if revision != (expected_revision or None):
            raise ManualLabelConflictError(*key, revision)
        revision = (revision or 0) + 1
        self.db.rows[key] = {**copy.deepcopy(record), "revision": revision}
        self.db.saved.append(key)
        return revision


class ManualLabelSyncTests(unittest.TestCase):
    def test_two_workstations_merge_new_ids_without_replacing_other_labels(self):
        db = FakeDatabase([label("A")])
        first = sync_labels_from_frame(pd.DataFrame([label("B")]), store_factory=db.factory)
        second = sync_labels_from_frame(pd.DataFrame([label("C")]), store_factory=db.factory)
        self.assertEqual((first["inserted"], second["inserted"]), (1, 1))
        self.assertEqual(set(db.rows), {("tiki", "A"), ("tiki", "B"), ("tiki", "C")})
        self.assertEqual(db.rows[("tiki", "A")]["revision"], 1)

    def test_repeat_import_ignores_dates_aspect_order_and_english_alias(self):
        db = FakeDatabase([label()])
        incoming = label(sentiment="positive", aspects_manual="packaging, quality", labelled_at="2025-01-01", annotated_at="2025-01-01")
        report = sync_labels_from_frame(pd.DataFrame([incoming]), store_factory=db.factory)
        self.assertEqual(report["unchanged"], 1)
        self.assertEqual(report["conflicts"], [])
        self.assertEqual(db.saved, [])

    def test_conflicting_sentiment_never_overwrites_existing_annotation(self):
        db = FakeDatabase([label()])
        report = sync_labels_from_frame(pd.DataFrame([label(sentiment="Tiêu cực")]), store_factory=db.factory)
        self.assertEqual(len(report["conflicts"]), 1)
        self.assertEqual(report["inserted"], 0)
        self.assertEqual(db.rows[("tiki", "0001")]["sentiment_manual"], "Tích cực")

    def test_same_sentiment_different_original_or_model_text_is_conflict(self):
        for field in ("text", "text_model"):
            with self.subTest(field=field):
                db = FakeDatabase([label()])
                report = sync_labels_from_frame(pd.DataFrame([label(**{field: "Nội dung thay đổi"})]), store_factory=db.factory)
                self.assertEqual(len(report["conflicts"]), 1)
                self.assertEqual(db.saved, [])

    def test_conflicting_duplicate_csv_rows_are_not_picked_by_order(self):
        db = FakeDatabase()
        report = sync_labels_from_frame(pd.DataFrame([label(), label(sentiment="Tiêu cực")]), store_factory=db.factory)
        self.assertEqual(report["inserted"], 0)
        self.assertEqual(len(report["conflicts"]), 1)
        self.assertEqual(report["conflicts"][0]["rows"], [2, 3])
        self.assertFalse(db.rows)

    def test_invalid_duplicate_cannot_be_hidden_by_valid_row(self):
        db = FakeDatabase()
        report = sync_labels_from_frame(pd.DataFrame([label(), label(sentiment="invalid")]), store_factory=db.factory)
        self.assertEqual((report["inserted"], len(report["invalid"]), len(report["conflicts"])), (0, 1, 1))

    def test_repeated_identical_csv_row_inserts_once(self):
        db = FakeDatabase()
        report = sync_labels_from_frame(pd.DataFrame([label(), label()]), store_factory=db.factory)
        self.assertEqual((report["inserted"], report["duplicates"]), (1, 1))
        self.assertEqual(len(db.saved), 1)

    def test_platform_is_part_of_identity_and_leading_zero_id_survives_csv(self):
        db = FakeDatabase([label()])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "labels.csv"
            pd.DataFrame([label(platform="Shopee")]).to_csv(path, index=False, encoding="utf-8-sig")
            before = path.read_bytes()
            report = sync_labels_from_csv(path, store_factory=db.factory)
            self.assertEqual(path.read_bytes(), before)
        self.assertEqual(report["inserted"], 1)
        self.assertIn(("shopee", "0001"), db.rows)
        self.assertIn(("tiki", "0001"), db.rows)

    def test_legacy_platform_only_inferred_when_unique_across_sources(self):
        db = FakeDatabase(reviews=[("tiki", "unique"), ("tiki", "ambiguous"), ("shopee", "ambiguous")])
        rows = [label("unique", platform=""), label("ambiguous", platform=""), label("missing", platform="")]
        report = sync_labels_from_frame(pd.DataFrame(rows), store_factory=db.factory, processed_path=None)
        self.assertEqual((report["inserted"], len(report["invalid"])), (1, 2))
        self.assertEqual(set(db.rows), {("tiki", "unique")})

    def test_processed_and_sql_disagreement_does_not_guess_platform(self):
        db = FakeDatabase(reviews=[("tiki", "0001")])
        with tempfile.TemporaryDirectory() as directory:
            processed = Path(directory) / "processed.csv"
            pd.DataFrame([{"review_id": "0001", "platform": "shopee"}]).to_csv(processed, index=False)
            report = sync_labels_from_frame(pd.DataFrame([label(platform="")]), store_factory=db.factory, processed_path=processed)
        self.assertEqual((report["inserted"], len(report["invalid"])), (0, 1))

    def test_ai_rating_and_empty_text_are_rejected_without_inventing_labels(self):
        db = FakeDatabase()
        rows = [label("ai", sentiment_source="ai"), label("rating", sentiment_source="rating"), label("blank", text="   ")]
        report = sync_labels_from_frame(pd.DataFrame(rows), store_factory=db.factory)
        self.assertEqual(len(report["invalid"]), 3)
        self.assertFalse(db.saved)

    def test_missing_blank_and_null_provenance_are_not_promoted_to_manual(self):
        for source in (None, "", "   "):
            with self.subTest(source=source):
                db = FakeDatabase()
                report = sync_labels_from_frame(pd.DataFrame([label(sentiment_source=source)]), store_factory=db.factory)
                self.assertEqual((report["inserted"], len(report["invalid"])), (0, 1))
                self.assertIn("sentiment_source=manual", report["invalid"][0]["reason"])
                self.assertFalse(db.saved)
        missing = label()
        del missing["sentiment_source"]
        db = FakeDatabase()
        report = sync_labels_from_frame(pd.DataFrame([missing]), store_factory=db.factory)
        self.assertEqual((report["inserted"], len(report["invalid"])), (0, 1))
        with self.assertRaisesRegex(ValueError, "sentiment_source=manual"):
            save_shared_label(missing, store_factory=db.factory)

    def test_dry_run_does_not_save_or_modify_input(self):
        db = FakeDatabase([label("existing")])
        frame = pd.DataFrame([label("new"), label("existing")])
        before = frame.copy(deep=True)
        report = sync_labels_from_frame(frame, store_factory=db.factory, dry_run=True)
        self.assertEqual((report["inserted"], report["would_insert"], report["unchanged"]), (0, 1, 1))
        self.assertFalse(db.saved)
        pd.testing.assert_frame_equal(frame, before)

    def test_concurrent_import_rechecks_identical_or_conflicting_insert(self):
        for same in (True, False):
            with self.subTest(same=same):
                db = FakeDatabase()
                db.race_record = label(sentiment="Tích cực" if same else "Tiêu cực")
                report = sync_labels_from_frame(pd.DataFrame([label()]), store_factory=db.factory)
                self.assertEqual(report["inserted"], 0)
                self.assertEqual(report["unchanged"], int(same))
                self.assertEqual(len(report["conflicts"]), int(not same))

    def test_stale_edit_is_rejected_and_current_revision_updates_one_review(self):
        db = FakeDatabase([label("A"), label("B")])
        result = save_shared_label(label("A", sentiment="Tiêu cực"), expected_revision=1, store_factory=db.factory)
        self.assertEqual(result, {"revision": 2, "mirror_warning": None})
        with self.assertRaises(ManualLabelConflictError):
            save_shared_label(label("A"), expected_revision=1, store_factory=db.factory)
        self.assertEqual(db.rows[("tiki", "B")]["revision"], 1)
        self.assertEqual(db.rows[("tiki", "A")]["sentiment_manual"], "Tiêu cực")

    def test_csv_mirror_failure_does_not_report_committed_sql_as_failure(self):
        db = FakeDatabase()
        with patch("src.storage.manual_labels._write_csv_atomic", side_effect=PermissionError("locked")):
            result = save_shared_label(label(), store_factory=db.factory, mirror_path="mirror.csv")
        self.assertEqual(result["revision"], 1)
        self.assertIn("SQL", result["mirror_warning"])
        self.assertIn(("tiki", "0001"), db.rows)

    def test_export_preserves_legacy_12_columns_and_sql_read_is_always_fresh(self):
        db = FakeDatabase([label()])
        first = load_shared_labels(store_factory=db.factory)
        self.assertEqual(first["revision"].tolist(), [1])
        save_shared_label(label(sentiment="Tiêu cực"), expected_revision=1, store_factory=db.factory)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "labels.csv"
            frame = export_shared_labels(path, store_factory=db.factory)
            output = pd.read_csv(path, encoding="utf-8-sig", dtype={"review_id": str})
            self.assertEqual(list(output), MANUAL_LABEL_COLUMNS)
            self.assertEqual(frame["revision"].tolist(), [2])
            self.assertEqual(output.iloc[0]["sentiment_manual"], "Tiêu cực")
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def test_sql_failure_never_uses_csv_fallback_or_overwrites_export(self):
        db = FakeDatabase()
        db.raise_on_read = True
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "local.csv"
            pd.DataFrame([label()]).to_csv(path, index=False)
            before = path.read_bytes()
            with self.assertRaises(ConnectionError):
                load_shared_labels(csv_path=path, store_factory=db.factory)
            with self.assertRaises(ConnectionError):
                export_shared_labels(path, store_factory=db.factory)
            self.assertEqual(path.read_bytes(), before)

    def test_empty_snapshot_keeps_schema_and_revision_column(self):
        db = FakeDatabase()
        frame = load_shared_labels(store_factory=db.factory)
        self.assertTrue(frame.empty)
        self.assertEqual(list(frame), MANUAL_LABEL_COLUMNS + ["revision"])
        self.assertTrue(normalize_labels([]).empty)


if __name__ == "__main__":
    unittest.main()
