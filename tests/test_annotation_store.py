"""Shared labels never use whole-file overwrite or accept stale editor versions."""

import tempfile
import unittest
import json
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from src.modeling.shared_annotations import SharedAnnotations
from src.storage.annotation_store import AnnotationConflictError, AnnotationStore, _key
from src.storage.sql_server_store import SQLServerStore
from src.sentiment_schema import SCHEMA_ID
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

    def test_editing_the_overall_label_keeps_the_aspect_labels(self):
        old = {**record(), "absa_guideline_version": "v3", "aspect_sentiment": "quality=negative",
               "absa_quality_status": "confirmed", "absa_quality_sentiment": "negative", "sentiment": "positive"}
        store, _ = instance(bundle(train=pd.DataFrame([old, record("r2")])))
        saved = store.save_annotation("train", {**record(), "sentiment_manual": "Tiêu cực"}, expected_version=1)
        self.assertEqual(saved["aspect_sentiment"], "quality=negative")
        self.assertEqual(saved["absa_quality_sentiment"], "negative")
        self.assertEqual(saved["label_history"][-1]["aspect_sentiment"], "quality=negative")
        # A label derived from the old choice must not survive next to the new one.
        self.assertNotIn("sentiment", saved)

    def test_new_aspect_labels_replace_the_stored_ones(self):
        old = {**record(), "absa_guideline_version": "v3", "aspect_sentiment": "quality=negative"}
        store, _ = instance(bundle(train=pd.DataFrame([old])))
        saved = store.save_annotation("train", {**record(), "aspect_sentiment": "", "absa_guideline_version": "v3"}, expected_version=1)
        self.assertEqual(saved["aspect_sentiment"], "")

    def test_review_without_aspect_labels_gains_none(self):
        labelled = {**record("r2"), "absa_guideline_version": "v3", "aspect_sentiment": "price=positive"}
        store, _ = instance(bundle(train=pd.DataFrame([record(), labelled])))
        saved = store.save_annotation("train", record(), expected_version=1)
        self.assertFalse([name for name in saved if name.startswith("absa_")])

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


class ConfirmedTrainingReplacementTests(unittest.TestCase):
    note = "Người dùng xác nhận đã rà soát thủ công bộ train ngày 10/12/2026."

    def versions(self, rows):
        return {r["_annotation_key"]: r["_annotation_version"] for r in rows}

    def confirmed(self, review="r1", product="p1", **extra):
        return {**record(review, product), "label_schema": SCHEMA_ID,
                "original_sentiment_source": "ai", "human_review_status": "approved", **extra}

    def test_replacement_archives_old_rows_and_preserves_history_without_writing_test(self):
        old = record(version=4)
        old["label_history"] = [{"sentiment_manual": "Hỗn hợp", "annotation_version": 3}]
        removed = record("old-only", product="p3")
        test = record("test-only", product="reserved")
        reference = record("reference-only", product="legacy")
        current = [old, removed]
        store, connection = instance(bundle(train=pd.DataFrame(current), test=pd.DataFrame([test]),
                                            reference=pd.DataFrame([reference])))
        rows = [self.confirmed(sentiment_manual="Tiêu cực"), self.confirmed("new", "p2")]
        actual = store.replace_confirmed_training(pd.DataFrame(rows), confirmation_note=self.note,
                                                  expected_versions=self.versions(current))
        self.assertEqual(actual, {"training_samples": 2, "inserted": 1, "updated": 1,
                                  "removed": 1, "archived_snapshot": True})
        self.assertEqual(connection.commits, 1)
        self.assertEqual(connection.rollbacks, 0)
        writes = [(q, p) for q, p in connection.calls if q.lstrip().startswith(("INSERT", "UPDATE", "DELETE"))]
        archive_query, archive_parameters = writes[0]
        self.assertIn("annotation_dataset_revisions", archive_query)
        self.assertIn("FOR JSON PATH", archive_query)
        self.assertEqual(archive_parameters, (self.note,))
        update_query, update_parameters = next((q, p) for q, p in writes if q.startswith("UPDATE"))
        payload = json.loads(update_parameters[1])
        self.assertEqual(payload["original_sentiment_source"], "ai")
        self.assertEqual(payload["sentiment_manual"], "Tiêu cực")
        self.assertEqual(payload["label_history"][0], old["label_history"][0])
        self.assertEqual(payload["label_history"][-1]["annotation_version"], 4)
        self.assertEqual(payload["label_history"][-1]["sentiment_manual"], "Tích cực")
        self.assertIn("annotation_version = ?", update_query)
        self.assertEqual(update_parameters[-2:], (old["_annotation_key"], 4))
        self.assertTrue(all("N'train'" in q for q, _ in writes))
        self.assertFalse(any("N'test'" in q or "N'reference'" in q for q, _ in writes))
        self.assertEqual(store._load_annotations.return_value["test"].iloc[0].to_dict(), test)
        self.assertEqual(rows[0]["sentiment_manual"], "Tiêu cực")
        self.assertNotIn("confirmation_note", rows[0])

    def test_stale_complete_mapping_cannot_drop_teammates_new_training_row(self):
        current = [record(), record("new-from-teammate", product="p2")]
        store, connection = instance(bundle(train=pd.DataFrame(current)))
        with self.assertRaises(AnnotationConflictError):
            store.replace_confirmed_training(pd.DataFrame([self.confirmed()]), confirmation_note=self.note,
                                              expected_versions=self.versions(current[:1]))
        self.assertEqual(connection.rollbacks, 1)
        self.assertEqual(connection.commits, 0)
        self.assertFalse(any(q.lstrip().startswith(("INSERT", "UPDATE", "DELETE")) for q, _ in connection.calls))

    def test_replacement_rejects_reserved_product_and_text_before_archiving(self):
        test = record("reserved-review", product="reserved-product")
        for row in (self.confirmed(product="reserved-product"),
                    self.confirmed(text_model=test["text_model"])):
            with self.subTest(row=row):
                store, connection = instance(bundle(test=pd.DataFrame([test])))
                with self.assertRaisesRegex(ValueError, "test"):
                    store.replace_confirmed_training(pd.DataFrame([row]), confirmation_note=self.note,
                                                      expected_versions={})
                self.assertEqual(connection.rollbacks, 1)
                self.assertFalse(any("annotation_dataset_revisions" in q for q, _ in connection.calls))

    def test_commit_or_write_failure_rolls_back_whole_replacement(self):
        for connection in (ScriptedConnection(fail_commit=True),
                           ScriptedConnection(fail_query="INSERT INTO dbo.annotation_samples")):
            with self.subTest(connection=connection):
                store, _ = instance(bundle(), connection=connection)
                with self.assertRaises(RuntimeError):
                    store.replace_confirmed_training(pd.DataFrame([self.confirmed()]), confirmation_note=self.note,
                                                      expected_versions={})
                self.assertEqual(connection.rollbacks, 1)
                self.assertEqual(connection.commits, 0)

    def test_identical_confirmed_import_does_not_create_history_or_increment_version(self):
        current = self.confirmed(confirmation_note=self.note)
        current["label_history"] = [{"sentiment_manual": "Tiêu cực", "annotation_version": 1}]
        current["_annotation_version"] = 2
        incoming = self.confirmed()
        store, connection = instance(bundle(train=pd.DataFrame([current])))
        actual = store.replace_confirmed_training(pd.DataFrame([incoming]), confirmation_note=self.note,
                                                  expected_versions=self.versions([current]))
        self.assertFalse(actual["archived_snapshot"])
        self.assertEqual(actual["updated"], 0)
        self.assertEqual(connection.commits, 1)
        self.assertFalse(any(q.lstrip().startswith(("INSERT", "UPDATE", "DELETE")) for q, _ in connection.calls))

    def test_replacement_does_not_infer_manual_confirmation_or_accept_duplicate_ids(self):
        invalid = (self.confirmed(sentiment_source="ai"), self.confirmed(annotation_status="draft_labeled"),
                   self.confirmed(sentiment_manual="Trung tính"), self.confirmed(platform="mock_example"))
        for row in invalid:
            with self.subTest(row=row):
                store, connection = instance(bundle())
                with self.assertRaises(ValueError):
                    store.replace_confirmed_training(pd.DataFrame([row]), confirmation_note=self.note,
                                                      expected_versions={})
                self.assertFalse(connection.calls)
        store, connection = instance(bundle())
        with self.assertRaisesRegex(ValueError, "trùng"):
            store.replace_confirmed_training(pd.DataFrame([self.confirmed(), self.confirmed()]),
                                              confirmation_note=self.note, expected_versions={})
        self.assertFalse(connection.calls)

    def test_schema_adds_queryable_train_test_views_and_revision_store(self):
        connection = ScriptedConnection()
        store = AnnotationStore(connection=connection, initialize=False)
        with patch.object(SQLServerStore, "ensure_schema"):
            store.ensure_schema()
        queries = [q for q, _ in connection.calls]
        self.assertTrue(any("CREATE TABLE dbo.annotation_dataset_revisions" in q for q in queries))
        for view, dataset in (("training_data", "train"), ("test_data", "test")):
            query = next(q for q in queries if f"CREATE VIEW dbo.{view}" in q)
            self.assertIn("OPENJSON", query)
            self.assertIn("NVARCHAR(MAX)", query)
            self.assertIn(f"a.dataset_name = N''{dataset}''", query)
        self.assertEqual(connection.commits, 1)


if __name__ == "__main__":
    unittest.main()
