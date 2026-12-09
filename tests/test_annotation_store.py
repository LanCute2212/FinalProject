"""Shared labels never use whole-file overwrite or accept stale editor versions."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import pandas as pd

from src.modeling.shared_annotations import SharedAnnotations
from src.storage.annotation_store import AnnotationConflictError, AnnotationStore, _key
from test_review_followup_store import ScriptedConnection


def record(review="r1", product="p1", version=1):
    row = {"platform": "tiki", "product_id": product, "review_id": review, "text": f"Nội dung {review}",
           "text_model": f"nội dung {review}", "sentiment_manual": "Tích cực", "sentiment_source": "manual",
           "annotation_status": "labelled"}
    return {**row, "_annotation_key": _key(row), "_annotation_version": version}


def instance(bundle, *, connection=None):
    connection = connection or ScriptedConnection()
    store = AnnotationStore(connection=connection, initialize=False)
    store._load_annotations = Mock(return_value=bundle)
    return store, connection


def bundle(**frames):
    return {name: frames.get(name, pd.DataFrame()) for name in ("train", "test", "reference")}


class AnnotationStoreTests(unittest.TestCase):
    def test_save_updates_only_selected_record_and_increments_version(self):
        old = record(version=4)
        store, connection = instance(bundle(train=pd.DataFrame([old, record("r2")])))
        result = store.save_annotation("train", {**old, "sentiment_manual": "Tiêu cực"}, expected_version=4)
        self.assertEqual(result["_annotation_version"], 5)
        self.assertEqual(connection.commits, 1)
        query, parameters = connection.calls[-1]
        self.assertIn("AND annotation_version = ?", query)
        self.assertEqual(parameters[-3:], ("train", old["_annotation_key"], 4))
        self.assertFalse(any("DELETE" in query for query, _ in connection.calls))

    def test_stale_save_preserves_teammates_label_and_rolls_back(self):
        store, connection = instance(bundle(train=pd.DataFrame([record(version=2)])))
        with self.assertRaises(AnnotationConflictError):
            store.save_annotation("train", record(), expected_version=1)
        self.assertEqual(connection.rollbacks, 1)
        self.assertEqual(connection.commits, 0)
        self.assertFalse(any("UPDATE" in query or "INSERT" in query for query, _ in connection.calls))

    def test_concurrent_first_insert_is_a_conflict(self):
        store, _ = instance(bundle(train=pd.DataFrame([record()])))
        with self.assertRaises(AnnotationConflictError):
            store.save_annotation("train", record(), expected_version=0)

    def test_training_cannot_consume_reserved_product(self):
        store, _ = instance(bundle(test=pd.DataFrame([record("test-row")])))
        with self.assertRaisesRegex(ValueError, "giữ riêng"):
            store.save_annotation("train", record("different-review"), expected_version=0)

    def test_test_annotation_does_not_change_reserved_text(self):
        old = record()
        store, connection = instance(bundle(test=pd.DataFrame([old])))
        result = store.save_annotation("test", {**old, "text": "Changed", "text_model": "Changed", "sentiment_manual": "Tiêu cực"}, expected_version=1)
        self.assertEqual(result["text"], old["text"])
        self.assertEqual(result["text_model"], old["text_model"])
        self.assertEqual(result["sentiment_manual"], "Tiêu cực")
        self.assertEqual(connection.commits, 1)

    def test_unknown_test_review_and_reference_updates_are_rejected(self):
        store, _ = instance(bundle())
        with self.assertRaisesRegex(ValueError, "giữ riêng"):
            store.save_annotation("test", record(), expected_version=0)
        with self.assertRaisesRegex(ValueError, "tham chiếu"):
            store.save_annotation("reference", record(), expected_version=0)

    def test_commit_failure_rolls_back_without_success(self):
        connection = ScriptedConnection(fail_commit=True)
        store, _ = instance(bundle(), connection=connection)
        with self.assertRaisesRegex(RuntimeError, "commit failed"):
            store.save_annotation("train", record(), expected_version=0)
        self.assertEqual(connection.rollbacks, 1)

    def test_legacy_label_without_product_id_can_be_enriched_on_save(self):
        legacy = record()
        del legacy["product_id"]
        store, _ = instance(bundle(train=pd.DataFrame([legacy, record("r2", product="p2")])))
        result = store.save_annotation("train", record(), expected_version=1)
        self.assertEqual(result["product_id"], "p1")

    def test_existing_dataset_markers_skip_stale_csv_rows(self):
        connection = ScriptedConnection(responses=[("reference",), ("test",), ("train",)])
        store, _ = instance(bundle(train=pd.DataFrame([record()])), connection=connection)
        store.initialize_annotations({"train": pd.DataFrame([{**record(), "sentiment_manual": "Tiêu cực"}])})
        self.assertFalse(any("INSERT" in query or "UPDATE" in query for query, _ in connection.calls))


class SharedSnapshotTests(unittest.TestCase):
    def test_snapshot_reads_sql_and_never_reimports_or_overwrites_local_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            local = root / "data/processed/manual_labels.csv"
            local.parent.mkdir(parents=True)
            local.write_text('"invalid stale csv', encoding="utf-8")
            store = Mock()
            store.missing_annotation_datasets.return_value = set()
            store.load_annotation_bundle.return_value = {**bundle(train=pd.DataFrame([record()])), "processed": pd.DataFrame([record()])}
            store.__enter__ = Mock(return_value=store)
            store.__exit__ = Mock(return_value=False)
            repository = SharedAnnotations(root, store_factory=lambda: store)
            with repository.snapshot() as paths:
                actual = pd.read_csv(paths["train"])
                self.assertEqual(actual.sentiment_manual.tolist(), ["Tích cực"])
                self.assertNotIn("_annotation_version", actual)
                exported = paths["train"]
            self.assertFalse(exported.exists())
            self.assertEqual(local.read_text(encoding="utf-8"), '"invalid stale csv')
            store.initialize_annotations.assert_not_called()


if __name__ == "__main__":
    unittest.main()
