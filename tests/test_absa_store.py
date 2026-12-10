"""ABSA imports are field-restricted, atomic and protected by export versions."""
from copy import deepcopy
import hashlib
import json
from datetime import datetime
import unittest
from unittest.mock import Mock

import pandas as pd

from src.storage.absa_store import (
    ABSA_COLUMNS, ASPECTS, AbsaAnnotationStore, absa_patch, plan_absa_updates,
)
from src.storage.annotation_store import AnnotationConflictError, _key


def source(review, product, version=2, order=0):
    payload = {
        "platform": "tiki", "product_id": product, "review_id": review,
        "text": f"Giao nhanh, nguyên văn {review}.", "text_model": f"giao nhanh nguyên văn {review}",
        "sentiment_manual": "Hỗn hợp", "sentiment_source": "manual",
        "annotation_status": "labelled", "label_history": [{"version": 1, "sentiment": "Tiêu cực"}],
        "rating": 3, "is_spam": False,
    }
    return {**payload, "_annotation_key": _key(payload), "_annotation_version": version, "_sample_order": order}


def annotated(row):
    row = {k: v for k, v in deepcopy(row).items() if k != "_sample_order"}
    row.update({name: "" for name in ABSA_COLUMNS})
    for a in ASPECTS:
        row[f"absa_{a}_status"] = "not_present"
    row.update({
        "aspect_sentiment": "delivery=positive", "absa_complete": "true",
        "absa_annotation_status": "completed", "absa_guideline_version": "absa_v3_20261211",
        "absa_delivery_sentiment": "positive", "absa_delivery_evidence_positive": "Giao nhanh",
        "absa_delivery_status": "confirmed", "absa_annotated_at": "2026-12-11T06:00:00+07:00",
    })
    return row


def fixtures():
    current = {"train": [source("train-1", "p1")], "test": [source("test-1", "p2")]}
    incoming = {name: pd.DataFrame([annotated(rows[0])]) for name, rows in current.items()}
    return current, incoming


class Connection:
    def __init__(self, *, fail_update=0, fail_commit=False, update_rowcount=1, existing_model=None):
        self.calls = []
        self.commits = self.rollbacks = self.updates = 0
        self.fail_update = fail_update
        self.fail_commit = fail_commit
        self.update_rowcount = update_rowcount
        self.existing_model = existing_model

    def cursor(self):
        return Cursor(self)

    def commit(self):
        if self.fail_commit:
            raise RuntimeError("commit failed")
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class Cursor:
    def __init__(self, conn):
        self.conn = conn
        self.rowcount = -1

    def execute(self, query, *parameters):
        self.conn.calls.append((query, parameters))
        if query.lstrip().startswith("UPDATE dbo.annotation_samples"):
            self.conn.updates += 1
            if self.conn.fail_update == self.conn.updates:
                raise RuntimeError("write failed")
            self.rowcount = self.conn.update_rowcount
        return self

    def fetchall(self):
        return []

    def fetchone(self):
        return self.conn.existing_model


def model_run(payload, *, active=False, created_at=None):
    digest = hashlib.sha256(payload).hexdigest()
    return {"run_id": digest, "model_sha256": digest, "model_bytes": payload,
            "metadata": {"task": "absa_v3", "created_at": "2026-12-11T06:00:00+07:00"},
            "report": {"joint_f1": 0.5}, "runtime_enabled": active,
            "created_at": created_at or datetime(2026, 12, 11, 6)}


class ModelConnection:
    """Small transactional model store to check selection state and rollback."""
    def __init__(self, models=(), *, table_exists=True, fail_selection_insert=False, lock_result=0):
        self.models = {r["run_id"]: deepcopy(r) for r in models}
        self.table_exists = table_exists
        self.fail_selection_insert = fail_selection_insert
        self.lock_result = lock_result
        self.history = []
        self.calls = []
        self.commits = self.rollbacks = 0
        self.before = None

    def cursor(self):
        return ModelCursor(self)

    def commit(self):
        self.commits += 1
        self.before = None

    def rollback(self):
        self.rollbacks += 1
        if self.before is not None:
            self.models, self.history = self.before
        self.before = None


class ModelCursor:
    def __init__(self, conn):
        self.conn = conn
        self.rows = []
        self.rowcount = -1

    @staticmethod
    def model_row(r, include_model):
        cells = (r["run_id"], r["model_sha256"], json.dumps(r["metadata"]), json.dumps(r["report"]),
                 r["runtime_enabled"], r["created_at"])
        return cells + (r["model_bytes"],) if include_model else cells

    def execute(self, query, *params):
        self.conn.calls.append((query, params))
        sql = " ".join(query.split())
        self.rows = []
        if sql.startswith("SELECT OBJECT_ID"):
            self.rows = [(42 if self.conn.table_exists else None,)]
        elif "sp_getapplock" in sql:
            self.rows = [(self.conn.lock_result,)]
        elif sql.startswith("SELECT") and "FROM dbo.absa_model_runs" in sql:
            models = list(self.conn.models.values())
            if "WHERE run_id = ? OR runtime_enabled = 1" in sql:
                models = [r for r in models if r["run_id"] == params[0] or r["runtime_enabled"]]
            elif "WHERE run_id = ?" in sql:
                models = [r for r in models if r["run_id"] == params[0]]
            elif "WHERE runtime_enabled = 1" in sql:
                models = [r for r in models if r["runtime_enabled"]]
            if "ORDER BY created_at DESC" in sql:
                models.sort(key=lambda r: (r["created_at"], r["run_id"]), reverse=True)
            if "TOP (?)" in sql:
                models = models[:params[0]]
            if "TOP (2)" in sql:
                models = models[:2]
            self.rows = [self.model_row(r, "model_bytes" in sql) for r in models]
        elif sql.startswith("UPDATE dbo.absa_model_runs"):
            if self.conn.before is None:
                self.conn.before = (deepcopy(self.conn.models), deepcopy(self.conn.history))
            if "runtime_enabled = 0" in sql:
                changed = [r for r in self.conn.models.values() if r["runtime_enabled"]]
                for r in changed:
                    r["runtime_enabled"] = False
            else:
                changed = [r for r in self.conn.models.values() if r["run_id"] == params[0]]
                for r in changed:
                    r["runtime_enabled"] = True
            self.rowcount = len(changed)
        elif sql.startswith("INSERT INTO dbo.absa_model_selections"):
            if self.conn.fail_selection_insert:
                raise RuntimeError("history write failed")
            self.conn.history.append(params)
            self.rowcount = 1
        return self

    def fetchone(self):
        return self.rows[0] if self.rows else None

    def fetchall(self):
        return self.rows


class AbsaPlanningTests(unittest.TestCase):
    def test_patch_preserves_every_non_absa_field_and_input_object(self):
        current, incoming = fixtures()
        before = deepcopy(current)
        # Neither user-supplied overall fields nor arbitrary extras are merged.
        incoming["train"].loc[0, "sentiment_manual"] = "Tiêu cực"
        incoming["train"].loc[0, "rating"] = 1
        incoming["train"]["new_non_absa_field"] = "not stored"
        source_copy = incoming["train"].copy(deep=True)
        updates, stats = plan_absa_updates(current, incoming)
        self.assertEqual(len(updates), 2)
        self.assertEqual(stats["train"]["confirmed_pairs"], 1)
        merged = updates[0].merged_payload
        self.assertEqual(merged["sentiment_manual"], "Hỗn hợp")
        self.assertEqual(merged["rating"], 3)
        self.assertIs(merged["is_spam"], False)
        self.assertNotIn("new_non_absa_field", merged)
        self.assertEqual(merged["label_history"], before["train"][0]["label_history"])
        self.assertEqual(merged["absa_annotator_id"], "")
        self.assertEqual(merged["absa_label_source"], "")
        self.assertEqual(current, before)
        pd.testing.assert_frame_equal(incoming["train"], source_copy)
        self.assertEqual(updates[0].sample_order, 0)

    def test_stale_changed_import_is_rejected(self):
        current, incoming = fixtures()
        incoming["test"].loc[0, "_annotation_version"] = 1
        with self.assertRaises(AnnotationConflictError):
            plan_absa_updates(current, incoming)

    def test_identical_repeat_is_noop_even_after_version_increment(self):
        current, incoming = fixtures()
        updates, _ = plan_absa_updates(current, incoming)
        for u in updates:
            current[u.dataset][0] = {**u.merged_payload, "_annotation_key": u.annotation_key,
                                     "_annotation_version": u.expected_version + 1, "_sample_order": u.sample_order}
        # A separate overall edit is retained; an identical ABSA patch is a no-op.
        current["train"][0]["sentiment_manual"] = "Tiêu cực"
        again, stats = plan_absa_updates(current, incoming)
        self.assertEqual(again, [])
        self.assertEqual(stats["train"]["unchanged"], 1)

    def test_identity_membership_text_or_product_change_rejected(self):
        for column, value in (("text", "Changed source"), ("text_model", "changed"),
                              ("product_id", "other"), ("_annotation_key", "bad")):
            with self.subTest(column=column):
                current, incoming = fixtures()
                incoming["test"].loc[0, column] = value
                with self.assertRaises(ValueError):
                    plan_absa_updates(current, incoming)
        current, incoming = fixtures()
        incoming["test"] = pd.concat([incoming["test"], incoming["test"]], ignore_index=True)
        with self.assertRaises(ValueError):
            plan_absa_updates(current, incoming)

    def test_wrong_identity_cannot_be_added_or_remove_sql_row(self):
        current, incoming = fixtures()
        replacement = annotated(source("unknown", "p2"))
        incoming["test"] = pd.DataFrame([replacement])
        with self.assertRaises(AnnotationConflictError):
            plan_absa_updates(current, incoming)

    def test_split_overlap_blocked(self):
        current, incoming = fixtures()
        # Same product despite different review identity is still leakage.
        current["test"][0]["product_id"] = "p1"
        incoming["test"].loc[0, "product_id"] = "p1"
        with self.assertRaisesRegex(ValueError, "giao mã/sản phẩm"):
            plan_absa_updates(current, incoming)

    def test_expected_row_counts_checked(self):
        current, incoming = fixtures()
        with self.assertRaisesRegex(ValueError, "số mẫu"):
            plan_absa_updates(current, incoming, expected_counts={"train": 4237, "test": 300})

    def test_summary_evidence_states_validated(self):
        changes = (
            {"aspect_sentiment": "quality=positive"},
            {"absa_delivery_evidence_positive": "Giao nhanh but invented"},
            {"absa_delivery_sentiment": "mixed"},
            {"absa_quality_status": "ambiguous"},
            {"absa_complete": "false"},
            {"absa_delivery_status": "no_opinion"},
            {"absa_delivery_evidence_negative": "nguyên văn"},
        )
        for values in changes:
            with self.subTest(values=values):
                row = annotated(source("r", "p"))
                row.update(values)
                with self.assertRaises(ValueError):
                    absa_patch(row)

    def test_pending_keeps_only_confirmed_pairs_and_blank_provenance(self):
        row = annotated(source("r", "p"))
        row.update(absa_complete=False, absa_annotation_status="needs_review", absa_quality_status="ambiguous")
        patch = absa_patch(row)
        self.assertEqual(patch["absa_complete"], "false")
        self.assertEqual(patch["aspect_sentiment"], "delivery=positive")
        self.assertEqual(patch["absa_quality_sentiment"], "")
        self.assertEqual(patch["absa_label_source"], "")


class AbsaTransactionTests(unittest.TestCase):
    def instance(self, connection=None):
        current, incoming = fixtures()
        connection = connection or Connection()
        store = AbsaAnnotationStore(connection=connection, initialize=False)
        store._load_import_rows = Mock(return_value=current)
        return store, connection, incoming

    def test_train_and_test_backup_then_patch_in_single_commit(self):
        store, conn, incoming = self.instance()
        result = store.import_absa(incoming["train"], incoming["test"], reason="Authorized ABSA import")
        self.assertEqual(result["updated"], 2)
        self.assertEqual(result["archived_datasets"], ["test", "train"])
        self.assertEqual(conn.commits, 1)
        self.assertEqual(conn.rollbacks, 0)
        writes = [(q, p) for q, p in conn.calls if q.lstrip().startswith(("INSERT", "UPDATE", "DELETE"))]
        self.assertEqual(len(writes), 4)
        self.assertTrue(all("annotation_dataset_revisions" in q for q, _ in writes[:2]))
        self.assertTrue(all("FOR JSON PATH" in q for q, _ in writes[:2]))
        for query, parameters in writes[2:]:
            self.assertIn("AND annotation_version = ?", query)
            self.assertNotIn("sample_order =", query)
            payload = json.loads(parameters[0])
            self.assertEqual(payload["sentiment_manual"], "Hỗn hợp")
            self.assertEqual(payload["absa_label_source"], "")
        queries = [q for q, _ in conn.calls]
        self.assertTrue(any("CREATE OR ALTER VIEW dbo.absa_training_data" in q for q in queries))
        self.assertTrue(any("CREATE OR ALTER VIEW dbo.absa_test_data" in q for q in queries))
        self.assertTrue(any("CREATE OR ALTER VIEW dbo.absa_aspect_labels" in q for q in queries))
        self.assertFalse(any(q.lstrip().startswith("DELETE") for q in queries))

    def test_second_write_failure_or_conflict_rolls_back_both_datasets(self):
        for connection in (Connection(fail_update=2), Connection(update_rowcount=0), Connection(fail_commit=True)):
            with self.subTest(connection=connection):
                store, conn, incoming = self.instance(connection)
                with self.assertRaises((RuntimeError, AnnotationConflictError)):
                    store.import_absa(incoming["train"], incoming["test"], reason="import")
                self.assertEqual(conn.commits, 0)
                self.assertEqual(conn.rollbacks, 1)

    def test_stale_test_is_rejected_before_archives_or_updates(self):
        store, conn, incoming = self.instance()
        incoming["test"].loc[0, "_annotation_version"] = 1
        with self.assertRaises(AnnotationConflictError):
            store.import_absa(incoming["train"], incoming["test"], reason="import")
        self.assertFalse(any(q.lstrip().startswith(("INSERT", "UPDATE", "DELETE")) for q, _ in conn.calls))
        self.assertEqual(conn.rollbacks, 1)

    def test_idempotent_import_does_not_snapshot_or_bump_versions(self):
        store, conn, incoming = self.instance()
        current = store._load_import_rows.return_value
        updates, _ = plan_absa_updates(current, incoming)
        for u in updates:
            current[u.dataset][0] = {**u.merged_payload, "_annotation_key": u.annotation_key,
                                     "_annotation_version": u.expected_version + 1, "_sample_order": u.sample_order}
        result = store.import_absa(incoming["train"], incoming["test"], reason="repeat")
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["archived_datasets"], [])
        self.assertFalse(any(q.lstrip().startswith(("INSERT", "UPDATE", "DELETE")) for q, _ in conn.calls))


class AbsaModelArchiveTests(unittest.TestCase):
    def test_new_artifact_is_archived_without_activation(self):
        conn = Connection()
        store = AbsaAnnotationStore(connection=conn, initialize=False)
        payload = b"trusted trained model bytes"
        run_id = hashlib.sha256(payload).hexdigest()
        result = store.archive_model_run(run_id, payload, {"train_sha256": "train"}, {"joint_f1": 0.5})
        self.assertTrue(result["inserted"])
        self.assertFalse(result["runtime_enabled"])
        writes = [(q, p) for q, p in conn.calls if q.lstrip().startswith("INSERT")]
        self.assertEqual(len(writes), 1)
        self.assertIn("VALUES (?, ?, ?, ?, ?, 0)", writes[0][0])
        self.assertEqual(writes[0][1][:3], (run_id, run_id, payload))
        self.assertFalse(any("sentiment_model_bundles" in q or "UPDATE" in q for q, _ in conn.calls))
        self.assertEqual(conn.commits, 1)

    def test_model_repeat_is_idempotent_but_report_change_conflicts(self):
        payload = b"model bytes"
        run_id = hashlib.sha256(payload).hexdigest()
        existing = (run_id, '{"dataset":"v3"}', '{"f1":0.5}', False)
        conn = Connection(existing_model=existing)
        store = AbsaAnnotationStore(connection=conn, initialize=False)
        result = store.archive_model_run(run_id, payload, {"dataset": "v3"}, {"f1": 0.5})
        self.assertFalse(result["inserted"])
        self.assertFalse(any(q.lstrip().startswith("INSERT") for q, _ in conn.calls))
        with self.assertRaises(AnnotationConflictError):
            store.archive_model_run(run_id, payload, {"dataset": "v3"}, {"f1": 0.9})
        self.assertEqual(conn.rollbacks, 1)

    def test_rerun_creation_time_is_incidental_but_fingerprint_change_conflicts(self):
        payload = b"deterministic model bytes"
        run_id = hashlib.sha256(payload).hexdigest()
        original = {"created_at": "2026-12-11T05:00:00+07:00", "train_sha256": "same train", "dataset": {"version": "v3"}}
        existing = (run_id, json.dumps(original), '{"joint_f1":0.5}', False)
        conn = Connection(existing_model=existing)
        store = AbsaAnnotationStore(connection=conn, initialize=False)
        rerun = {**original, "created_at": "2026-12-11T06:00:00+07:00"}
        result = store.archive_model_run(run_id, payload, rerun, {"joint_f1": 0.5})
        self.assertTrue(result["reused_existing"])
        self.assertFalse(result["inserted"])
        self.assertFalse(result["runtime_enabled"])
        self.assertEqual(result["original_created_at"], original["created_at"])
        self.assertEqual(json.loads(conn.existing_model[1]), original)
        self.assertFalse(any(q.lstrip().startswith(("INSERT", "UPDATE", "DELETE")) for q, _ in conn.calls))
        # Timestamp tolerance must not erase source identity or nested fields.
        for changed in ({**rerun, "train_sha256": "changed train"},
                        {**rerun, "dataset": {"version": "other"}}):
            with self.subTest(changed=changed):
                with self.assertRaises(AnnotationConflictError):
                    store.archive_model_run(run_id, payload, changed, {"joint_f1": 0.5})
        self.assertEqual(conn.rollbacks, 2)

    def test_wrong_model_hash_or_failed_commit_never_reports_success(self):
        payload = b"model bytes"
        conn = Connection(fail_commit=True)
        store = AbsaAnnotationStore(connection=conn, initialize=False)
        with self.assertRaises(ValueError):
            store.archive_model_run("0" * 64, payload, {}, {})
        self.assertFalse(conn.calls)
        with self.assertRaises(RuntimeError):
            store.archive_model_run(hashlib.sha256(payload).hexdigest(), payload, {}, {})
        self.assertEqual(conn.commits, 0)
        self.assertEqual(conn.rollbacks, 1)


class AbsaModelReadAndSelectionTests(unittest.TestCase):
    def store(self, *models, **kwargs):
        conn = ModelConnection(models, **kwargs)
        return AbsaAnnotationStore(connection=conn, initialize=False), conn

    def test_model_reads_return_metadata_without_creating_missing_tables(self):
        store, conn = self.store(table_exists=False)
        self.assertEqual(store.list_model_runs(), [])
        self.assertIsNone(store.latest_model_run())
        self.assertIsNone(store.get_model_run("1" * 64))
        self.assertIsNone(store.active_model_run())
        self.assertTrue(all(q.lstrip().startswith("SELECT") for q, _ in conn.calls))
        self.assertEqual(conn.commits, 4)

    def test_list_and_latest_return_metadata_without_blobs_or_activation(self):
        older = model_run(b"old", active=True)
        newer = model_run(b"new", created_at=datetime(2026, 12, 12))
        store, conn = self.store(older, newer)
        listed = store.list_model_runs(limit=1)
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["run_id"], newer["run_id"])
        self.assertEqual(listed[0]["metadata"], newer["metadata"])
        self.assertEqual(listed[0]["report"], newer["report"])
        self.assertNotIn("model_bytes", listed[0])
        self.assertEqual(store.latest_model_run()["run_id"], newer["run_id"])
        self.assertEqual(store.active_model_run(include_model=False)["run_id"], older["run_id"])
        self.assertTrue(conn.models[older["run_id"]]["runtime_enabled"])
        self.assertFalse(conn.models[newer["run_id"]]["runtime_enabled"])
        self.assertTrue(all("model_bytes" not in q for q, _ in conn.calls))
        for bad_limit in (0, 201, True, "20"):
            with self.assertRaises(ValueError):
                store.list_model_runs(bad_limit)

    def test_get_loads_exact_bytes_and_active_never_falls_back_to_latest(self):
        model = model_run(b"exact bytes")
        store, _ = self.store(model)
        self.assertIsNone(store.active_model_run())
        self.assertIsNone(store.get_model_run("0" * 64))
        actual = store.get_model_run(model["run_id"])
        self.assertEqual(actual["model_bytes"], b"exact bytes")
        self.assertEqual(actual["model_sha256"], hashlib.sha256(actual["model_bytes"]).hexdigest())
        self.assertEqual(actual["created_at"], "2026-12-11T06:00:00")

    def test_corrupt_bytes_or_multiple_active_models_fail_closed(self):
        model = model_run(b"stored")
        model["model_bytes"] = b"corrupted"
        store, conn = self.store(model)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            store.get_model_run(model["run_id"])
        self.assertEqual(conn.rollbacks, 1)
        store, conn = self.store(model_run(b"a", active=True), model_run(b"b", active=True))
        with self.assertRaises(AnnotationConflictError):
            store.active_model_run(include_model=False)
        self.assertEqual(conn.rollbacks, 1)

    def test_switch_and_reverse_keep_exactly_one_active_and_selection_history(self):
        old, new = model_run(b"old model", active=True), model_run(b"new model")
        store, conn = self.store(old, new)
        selected = store.select_active_model_run(new["run_id"], reason="Select trained baseline")
        self.assertEqual(selected, {"run_id": new["run_id"], "previous_run_id": old["run_id"],
                                    "changed": True, "runtime_enabled": True})
        self.assertEqual([r["run_id"] for r in conn.models.values() if r["runtime_enabled"]], [new["run_id"]])
        self.assertEqual(conn.history, [(old["run_id"], new["run_id"], "Select trained baseline")])
        repeat = store.select_active_model_run(new["run_id"], reason="Same selection")
        self.assertFalse(repeat["changed"])
        self.assertEqual(len(conn.history), 1)
        store.select_active_model_run(old["run_id"], reason="Revert")
        self.assertEqual([r["run_id"] for r in conn.models.values() if r["runtime_enabled"]], [old["run_id"]])
        self.assertEqual(conn.history[-1], (new["run_id"], old["run_id"], "Revert"))
        self.assertFalse(any("sentiment_model_bundles" in q or "DELETE" in q for q, _ in conn.calls))
        self.assertTrue(any("CREATE UNIQUE INDEX" in q and "WHERE runtime_enabled = 1" in q for q, _ in conn.calls))

    def test_disable_is_explicit_idempotent_and_can_be_reversed(self):
        model = model_run(b"model", active=True)
        store, conn = self.store(model)
        result = store.disable_active_model(reason="Pause learned ABSA")
        self.assertEqual(result["previous_run_id"], model["run_id"])
        self.assertIsNone(result["run_id"])
        self.assertFalse(result["runtime_enabled"])
        self.assertIsNone(store.active_model_run())
        self.assertFalse(store.disable_active_model(reason="Already off")["changed"])
        self.assertEqual(len(conn.history), 1)
        store.select_active_model_run(model["run_id"], reason="Resume")
        self.assertTrue(store.active_model_run()["runtime_enabled"])

    def test_unknown_or_corrupt_choice_cannot_disable_the_current_model(self):
        old = model_run(b"old", active=True)
        bad = model_run(b"new")
        bad["model_bytes"] = b"tampered"
        for chosen in ("0" * 64, bad["run_id"]):
            with self.subTest(chosen=chosen):
                store, conn = self.store(old, bad)
                with self.assertRaises(ValueError):
                    store.select_active_model_run(chosen, reason="Explicit choice")
                self.assertTrue(conn.models[old["run_id"]]["runtime_enabled"])
                self.assertEqual(conn.history, [])
                self.assertFalse(any(q.lstrip().startswith("UPDATE") for q, _ in conn.calls))

    def test_history_failure_rolls_back_flags_for_both_models(self):
        old, new = model_run(b"old", active=True), model_run(b"new")
        store, conn = self.store(old, new, fail_selection_insert=True)
        with self.assertRaisesRegex(RuntimeError, "history write failed"):
            store.select_active_model_run(new["run_id"], reason="Explicit choice")
        self.assertTrue(conn.models[old["run_id"]]["runtime_enabled"])
        self.assertFalse(conn.models[new["run_id"]]["runtime_enabled"])
        self.assertEqual(conn.history, [])
        self.assertEqual(conn.commits, 0)
        self.assertEqual(conn.rollbacks, 1)

    def test_invalid_choice_reason_or_unavailable_lock_prevents_updates(self):
        model = model_run(b"model")
        store, conn = self.store(model, lock_result=-1)
        for run_id, reason in (("latest", "Choose"), (model["run_id"], "")):
            with self.assertRaises(ValueError):
                store.select_active_model_run(run_id, reason=reason)
        self.assertFalse(conn.calls)
        with self.assertRaises(AnnotationConflictError):
            store.select_active_model_run(model["run_id"], reason="Choose")
        self.assertFalse(any(q.lstrip().startswith("UPDATE") for q, _ in conn.calls))
        self.assertEqual(conn.rollbacks, 1)


if __name__ == "__main__":
    unittest.main()
