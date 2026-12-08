import copy
import re
import threading
import unittest
from datetime import datetime

from src.storage.sql_server_store import (
    MANUAL_LABEL_STORAGE_COLUMNS,
    ManualLabelConflictError,
    SQLServerStore,
)


def manual_label(review_id="r1", platform="tiki", **changes):
    return {
        "review_id": review_id,
        "platform": platform,
        "product_name": "Sản phẩm thử nghiệm",
        "category": "Điện tử",
        "rating": 2,
        "text": "Giao hàng chậm, hộp bị móp.",
        "text_model": "giao_hàng chậm hộp bị móp",
        "sentiment_manual": "Tiêu cực",
        "aspects_manual": "delivery, packaging",
        "sentiment_source": "manual",
        "labelled_at": "2026-12-06T09:00:00+07:00",
        "annotated_at": "2026-12-06T09:00:00+07:00",
        **changes,
    }


class LabelDatabase:
    """Transactional fake shared by distinct annotation connections."""

    def __init__(self):
        self.rows = {}
        self.lock = threading.Lock()


class LabelConnection:
    def __init__(self, database):
        self.database = database
        self.calls = []
        self.commits = 0
        self.rollbacks = 0
        self.autocommit = False
        self.locked = False
        self.before = None
        self.fail_write = False

    def cursor(self):
        return LabelCursor(self)

    def commit(self):
        self.commits += 1
        self._release()

    def rollback(self):
        self.rollbacks += 1
        if self.locked:
            self.database.rows = self.before
        self._release()

    def _release(self):
        if self.locked:
            self.locked = False
            self.before = None
            self.database.lock.release()


class LabelCursor:
    def __init__(self, connection):
        self.connection = connection
        self.result = []
        self.rowcount = 0

    def execute(self, query, *parameters):
        if len(parameters) == 1 and isinstance(parameters[0], tuple):
            parameters = parameters[0]
        self.connection.calls.append((query, parameters))
        database = self.connection.database
        if "WITH (UPDLOCK, HOLDLOCK)" in query:
            if not database.lock.acquire(timeout=5):
                raise TimeoutError("Annotation transaction lock timed out")
            self.connection.locked = True
            self.connection.before = copy.deepcopy(database.rows)
            row = database.rows.get(tuple(parameters))
            self.result = [(row["revision"],)] if row is not None else []
        elif query.startswith("INSERT INTO dbo.manual_labels"):
            if self.connection.fail_write:
                raise RuntimeError("Database write failed")
            columns = re.findall(r"\[([^]]+)\]", query)
            row = dict(zip(columns, parameters))
            row["updated_at"] = datetime(2026, 12, 6, 2)
            key = (row["platform"], row["review_id"])
            if key in database.rows:
                raise RuntimeError("Duplicate primary key")
            database.rows[key] = row
            self.rowcount = 1
        elif query.startswith("UPDATE dbo.manual_labels SET"):
            if self.connection.fail_write:
                raise RuntimeError("Database write failed")
            columns = re.findall(r"\[([^]]+)\] = \?", query.split(" WHERE ")[0])
            platform, review_id, expected = parameters[-3:]
            row = database.rows.get((platform, review_id))
            if row is not None and row["revision"] == expected:
                row.update(dict(zip(columns, parameters[:-3])))
                self.rowcount = 1
            else:
                self.rowcount = 0
        elif query.startswith("SELECT ") and "FROM dbo.manual_labels" in query:
            self.result = [
                tuple(row.get(column) for column in MANUAL_LABEL_STORAGE_COLUMNS)
                for _, row in sorted(database.rows.items())
            ]
        else:
            raise AssertionError(f"Unexpected SQL: {query}")
        return self

    def fetchone(self):
        return self.result[0] if self.result else None

    def fetchall(self):
        return self.result


class SharedManualLabelSQLTests(unittest.TestCase):
    def setUp(self):
        self.database = LabelDatabase()
        self.connection = LabelConnection(self.database)
        self.store = SQLServerStore(connection=self.connection, initialize=False)

    def new_store(self):
        connection = LabelConnection(self.database)
        return SQLServerStore(connection=connection, initialize=False), connection

    def test_create_reads_from_another_connection_with_revision_and_original_text(self):
        label = manual_label(platform=" TIKI ")
        self.assertEqual(self.store.save_manual_label(label), 1)
        other, _ = self.new_store()

        frame = other.load_manual_labels_dataframe()

        self.assertEqual(frame.loc[0, "platform"], "tiki")
        self.assertEqual(frame.loc[0, "text"], label["text"])
        self.assertEqual(frame.loc[0, "sentiment_manual"], "Tiêu cực")
        self.assertEqual(frame.loc[0, "revision"], 1)
        self.assertEqual(frame.loc[0, "labelled_at"], datetime(2026, 12, 6, 2))
        query, parameters = self.connection.calls[-1]
        self.assertNotIn(label["text"], query)
        self.assertIn(label["text"], parameters)
        self.assertEqual(self.connection.commits, 1)

    def test_fresh_update_increments_revision_and_preserves_other_annotations(self):
        self.store.save_manual_label(manual_label())
        self.store.save_manual_label(manual_label("r2"))
        revision = self.store.save_manual_label(
            manual_label(sentiment_manual="Trung tính"), expected_revision=1,
        )

        self.assertEqual(revision, 2)
        self.assertEqual(self.database.rows[("tiki", "r1")]["sentiment_manual"], "Trung tính")
        self.assertEqual(self.database.rows[("tiki", "r2")]["sentiment_manual"], "Tiêu cực")
        self.assertTrue(any("WITH (UPDLOCK, HOLDLOCK)" in sql for sql, _ in self.connection.calls))

    def test_stale_session_cannot_overwrite_newer_human_label(self):
        self.store.save_manual_label(manual_label())
        other, connection = self.new_store()
        snapshot = other.load_manual_labels_dataframe()
        self.store.save_manual_label(manual_label(sentiment_manual="Tích cực"), expected_revision=1)

        with self.assertRaises(ManualLabelConflictError) as caught:
            other.save_manual_label(
                manual_label(sentiment_manual="Trung tính"),
                expected_revision=int(snapshot.loc[0, "revision"]),
            )

        self.assertEqual(caught.exception.current_revision, 2)
        self.assertEqual(caught.exception.platform, "tiki")
        self.assertEqual(caught.exception.review_id, "r1")
        self.assertEqual(self.database.rows[("tiki", "r1")]["sentiment_manual"], "Tích cực")
        self.assertEqual(connection.rollbacks, 1)

    def test_create_only_does_not_overwrite_existing_label(self):
        self.store.save_manual_label(manual_label(), expected_revision=0)
        with self.assertRaises(ManualLabelConflictError):
            self.store.save_manual_label(manual_label(sentiment_manual="Trung tính"))
        self.assertEqual(self.database.rows[("tiki", "r1")]["revision"], 1)

    def test_update_requires_existing_review_at_the_expected_revision(self):
        with self.assertRaises(ManualLabelConflictError) as caught:
            self.store.save_manual_label(manual_label(), expected_revision=1)
        self.assertIsNone(caught.exception.current_revision)
        self.assertEqual(self.database.rows, {})

    def test_same_review_id_on_two_platforms_stays_independent(self):
        self.store.save_manual_label(manual_label())
        self.store.save_manual_label(manual_label(platform="shopee", sentiment_manual="Trung tính"))
        self.assertEqual(len(self.database.rows), 2)
        self.assertEqual(self.database.rows[("tiki", "r1")]["sentiment_manual"], "Tiêu cực")
        self.assertEqual(self.database.rows[("shopee", "r1")]["sentiment_manual"], "Trung tính")

    def test_two_simultaneous_creates_preserve_first_commit_and_signal_conflict(self):
        stores = [self.new_store()[0] for _ in range(2)]
        start = threading.Barrier(2)
        results = []

        def save(store, sentiment):
            start.wait(timeout=5)
            try:
                store.save_manual_label(manual_label(sentiment_manual=sentiment))
                results.append(("saved", sentiment))
            except ManualLabelConflictError:
                results.append(("conflict", sentiment))

        threads = [
            threading.Thread(target=save, args=(stores[0], "Tiêu cực")),
            threading.Thread(target=save, args=(stores[1], "Trung tính")),
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=6)
            self.assertFalse(thread.is_alive())
        self.assertEqual(sorted(result[0] for result in results), ["conflict", "saved"])
        winner = next(sentiment for status, sentiment in results if status == "saved")
        self.assertEqual(self.database.rows[("tiki", "r1")]["sentiment_manual"], winner)

    def test_write_error_rolls_back_and_allows_next_annotation(self):
        self.connection.fail_write = True
        with self.assertRaisesRegex(RuntimeError, "Database write failed"):
            self.store.save_manual_label(manual_label())
        self.assertEqual(self.database.rows, {})
        self.assertEqual(self.connection.rollbacks, 1)
        self.connection.fail_write = False
        self.assertEqual(self.store.save_manual_label(manual_label()), 1)

    def test_rejects_invalid_or_automatic_labels_before_touching_sql(self):
        cases = [
            {"platform": ""}, {"review_id": ""}, {"review_id": "r" * 129},
            {"sentiment_manual": "positive"}, {"sentiment_source": "ai"},
            {"sentiment_source": ""}, {"sentiment_source": None},
            {"text": "   "}, {"rating": 0}, {"rating": 3.5},
            {"annotated_at": "not-a-date"},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    self.store.save_manual_label(manual_label(**changes))
        self.assertEqual(self.connection.calls, [])

    def test_missing_manual_source_cannot_be_promoted_to_human_annotation(self):
        record = manual_label()
        del record["sentiment_source"]
        with self.assertRaisesRegex(ValueError, "sentiment_source=manual"):
            self.store.save_manual_label(record)
        self.assertEqual(self.connection.calls, [])

    def test_invalid_revision_or_autocommit_is_rejected_before_lock(self):
        for revision in (-1, 1.5, True, "1"):
            with self.subTest(revision=revision):
                with self.assertRaises(ValueError):
                    self.store.save_manual_label(manual_label(), expected_revision=revision)
        self.connection.autocommit = True
        with self.assertRaisesRegex(ValueError, "autocommit=False"):
            self.store.save_manual_label(manual_label())
        self.assertEqual(self.connection.calls, [])

    def test_legacy_missing_optional_fields_can_be_loaded_without_inventing_labels(self):
        label = manual_label(text_model="", rating=None, labelled_at="", annotated_at="")
        self.store.save_manual_label(label)
        row = self.database.rows[("tiki", "r1")]
        self.assertEqual(row["text_model"], label["text"])
        self.assertIsNone(row["labelled_at"])
        self.assertIsNone(row["annotated_at"])
        self.assertIsNone(row["rating"])
        self.assertEqual(row["sentiment_manual"], label["sentiment_manual"])

    def test_empty_table_still_exposes_csv_and_revision_columns(self):
        frame = self.store.load_manual_labels_dataframe()
        self.assertTrue(frame.empty)
        self.assertEqual(list(frame.columns), MANUAL_LABEL_STORAGE_COLUMNS)
        self.assertEqual(self.connection.commits, 1)


if __name__ == "__main__":
    unittest.main()
