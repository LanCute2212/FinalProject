"""Storage boundaries for shared follow-ups and committed collection counts."""

import json
import unittest
from datetime import datetime

from src.storage.sql_server_store import (
    CRAWL_RUN_COLUMNS,
    FOLLOWUP_COLUMNS,
    FollowupConflictError,
    SQLServerStore,
)


class ScriptedCursor:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, query, *parameters):
        if len(parameters) == 1 and isinstance(parameters[0], tuple):
            parameters = parameters[0]
        self.connection.calls.append((query, parameters))
        if self.connection.fail_query and self.connection.fail_query in query:
            raise RuntimeError("write failed")
        return self

    def fetchone(self):
        if not self.connection.responses:
            raise AssertionError("No scripted response remains")
        return self.connection.responses.pop(0)

    def fetchall(self):
        return self.connection.rows


class ScriptedConnection:
    def __init__(self, responses=(), rows=(), fail_query=None, fail_commit=False):
        self.responses = list(responses)
        self.rows = list(rows)
        self.calls = []
        self.commits = 0
        self.rollbacks = 0
        self.fail_query = fail_query
        self.fail_commit = fail_commit

    def cursor(self):
        return ScriptedCursor(self)

    def commit(self):
        if self.fail_commit:
            raise RuntimeError("commit failed")
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def store(connection):
    return SQLServerStore(connection=connection, initialize=False)


class ReviewFollowupStoreTests(unittest.TestCase):
    def test_first_save_is_versioned_and_locks_complete_review_identity(self):
        updated = datetime(2026, 12, 6, 12, 30)
        saved = ("tiki", "P1", "R1", "following", "Kiểm tra đóng gói", 1, updated)
        connection = ScriptedConnection(responses=[(1,), None, saved])

        actual = store(connection).save_review_followup(
            " Tiki ", " P1 ", " R1 ", "following", "Kiểm tra đóng gói"
        )

        self.assertEqual(actual, dict(zip(FOLLOWUP_COLUMNS, saved)))
        self.assertEqual(connection.commits, 1)
        self.assertEqual(connection.rollbacks, 0)
        for query, parameters in connection.calls[:2]:
            self.assertIn("UPDLOCK, HOLDLOCK", query)
            self.assertIn("platform = ? AND product_id = ? AND review_id = ?", query)
            self.assertEqual(parameters, ("tiki", "P1", "R1"))
        insert, parameters = connection.calls[-1]
        self.assertIn("INSERT INTO dbo.review_followups", insert)
        self.assertIn("SYSUTCDATETIME()", insert)
        self.assertIn("OUTPUT inserted.[platform]", insert)
        self.assertEqual(parameters, ("tiki", "P1", "R1", "following", "Kiểm tra đóng gói"))
        self.assertFalse(any("UPDATE dbo.reviews" in query for query, _ in connection.calls))

    def test_existing_version_uses_guarded_update_and_returns_sql_metadata(self):
        saved = ("shopee", "p2", "same-id", "reviewed", "Đã đọc", 8, datetime(2026, 12, 6))
        connection = ScriptedConnection(responses=[(1,), (7,), saved])

        actual = store(connection).save_review_followup(
            "shopee", "p2", "same-id", "reviewed", "Đã đọc", expected_version=7
        )

        self.assertEqual(actual["followup_version"], 8)
        query, parameters = connection.calls[-1]
        self.assertIn("UPDATE dbo.review_followups", query)
        self.assertIn("AND followup_version = ?", query)
        self.assertEqual(parameters, ("reviewed", "Đã đọc", "shopee", "p2", "same-id", 7))
        self.assertEqual(connection.commits, 1)

    def test_stale_or_missing_expected_version_never_overwrites_teammate(self):
        for current, expected in [((3,), 2), ((1,), 0), (None, 1)]:
            with self.subTest(current=current, expected=expected):
                connection = ScriptedConnection(responses=[(1,), current])
                with self.assertRaises(FollowupConflictError):
                    store(connection).save_review_followup(
                        "tiki", "p1", "r1", "reviewed", expected_version=expected
                    )
                self.assertEqual(connection.commits, 0)
                self.assertEqual(connection.rollbacks, 1)
                self.assertEqual(len(connection.calls), 2)

    def test_rejects_review_no_longer_present(self):
        connection = ScriptedConnection(responses=[None])
        with self.assertRaisesRegex(ValueError, "không còn tồn tại"):
            store(connection).save_review_followup("tiki", "p1", "deleted", "following")
        self.assertEqual(len(connection.calls), 1)
        self.assertEqual(connection.rollbacks, 1)
        self.assertEqual(connection.commits, 0)

    def test_write_or_commit_failure_rolls_back_and_does_not_report_success(self):
        saved = ("tiki", "p1", "r1", "reviewed", "", 1, datetime(2026, 12, 6))
        scenarios = [
            ScriptedConnection(responses=[(1,), None], fail_query="INSERT INTO dbo.review_followups"),
            ScriptedConnection(responses=[(1,), None, saved], fail_commit=True),
        ]
        for connection in scenarios:
            with self.subTest(fail_commit=connection.fail_commit):
                with self.assertRaises(RuntimeError):
                    store(connection).save_review_followup("tiki", "p1", "r1", "reviewed")
                self.assertEqual(connection.commits, 0)
                self.assertEqual(connection.rollbacks, 1)

    def test_validation_happens_before_sql_and_does_not_silently_truncate_notes(self):
        invalid = [
            {"status": "replied"},
            {"note": "x" * 2001},
            {"note": "😀" * 1001},
            {"note": None},
            {"expected_version": -1},
            {"expected_version": True},
            {"expected_version": 1.5},
            {"expected_version": 2147483647},
            {"product_id": ""},
            {"review_id": None},
        ]
        for changed in invalid:
            with self.subTest(fields=list(changed)):
                connection = ScriptedConnection()
                arguments = dict(platform="tiki", product_id="p1", review_id="r1", status="unseen")
                arguments.update(changed)
                with self.assertRaises(ValueError):
                    store(connection).save_review_followup(**arguments)
                self.assertEqual(connection.calls, [])

    def test_reads_scope_same_review_id_to_product_and_platform(self):
        saved = ("shopee", "p2", "r1", "unseen", "", 4, datetime(2026, 12, 6))
        connection = ScriptedConnection(responses=[saved, None])
        instance = store(connection)
        self.assertEqual(instance.get_review_followup("Shopee", "p2", "r1")["followup_version"], 4)
        self.assertIsNone(instance.get_review_followup("tiki", "p1", "r1"))
        self.assertEqual(connection.calls[0][1], ("shopee", "p2", "r1"))
        self.assertEqual(connection.calls[1][1], ("tiki", "p1", "r1"))

    def test_load_empty_or_populated_followups_keeps_column_contract(self):
        saved = ("tiki", "p1", "r1", "following", "Giao hàng", 1, datetime(2026, 12, 6))
        for rows in [[], [saved]]:
            with self.subTest(populated=bool(rows)):
                connection = ScriptedConnection(rows=rows)
                frame = store(connection).load_review_followups()
                self.assertEqual(frame.columns.tolist(), FOLLOWUP_COLUMNS)
                self.assertEqual(len(frame), len(rows))
                if rows:
                    self.assertEqual(frame.iloc[0]["followup_note"], "Giao hàng")

    def test_schema_adds_followups_with_foreign_key_and_does_not_alter_review_data(self):
        connection = ScriptedConnection()
        store(connection).ensure_schema()
        followup_sql = next(query for query, _ in connection.calls if "CREATE TABLE dbo.review_followups" in query)
        self.assertIn("IF OBJECT_ID(N'dbo.review_followups', N'U') IS NULL", followup_sql)
        self.assertIn("REFERENCES dbo.reviews (platform, product_id, review_id)", followup_sql)
        self.assertEqual(followup_sql.count("COLLATE Latin1_General_100_BIN2"), 3)
        self.assertFalse(any("DROP " in query.upper() or "DELETE " in query.upper() for query, _ in connection.calls))


class ReviewUpsertStatisticsTests(unittest.TestCase):
    def test_counts_database_actions_and_input_duplicates_separately(self):
        connection = ScriptedConnection(responses=[("INSERT",), ("UPDATE",)])
        reviews = [
            {"platform": "tiki", "product_id": "p1", "review_id": "r1", "rating": 1},
            {"platform": "tiki", "product_id": "p1", "review_id": "r1", "rating": 5},
            {"platform": "tiki", "product_id": "p2", "review_id": "r1", "rating": 3},
        ]
        result = store(connection).upsert_reviews_with_stats(iter(reviews), crawl_run_id="run-1")
        self.assertEqual(result, {
            "received": 3, "unique": 2, "inserted": 1, "updated": 1,
            "duplicates_in_batch": 1, "processed": 2,
        })
        review_calls = [(query, values) for query, values in connection.calls if "MERGE dbo.reviews" in query]
        self.assertEqual(len(review_calls), 2)
        for query, values in review_calls:
            self.assertIn("OUTPUT $action AS merge_action", query)
            self.assertIn("WITH (HOLDLOCK)", query)
            self.assertNotIn("target.[first_seen_run_id]", query)
            self.assertEqual(values[-2:], ("run-1", "run-1"))
        self.assertEqual(review_calls[0][1][3], 5)
        self.assertEqual(connection.commits, 1)
        self.assertFalse(any("SELECT COUNT" in query.upper() for query, _ in connection.calls))

    def test_identity_only_match_does_not_claim_an_update_that_sql_did_not_perform(self):
        connection = ScriptedConnection(responses=[None])
        result = store(connection).upsert_reviews_with_stats([
            {"platform": "tiki", "product_id": "p1", "review_id": "r1"}
        ])
        self.assertEqual(result["unique"], 1)
        self.assertEqual(result["inserted"], 0)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["processed"], 0)

    def test_invalid_record_is_rejected_before_any_partial_write(self):
        connection = ScriptedConnection()
        with self.assertRaises(ValueError):
            store(connection).upsert_reviews_with_stats([
                {"platform": "tiki", "product_id": "p1", "review_id": "r1"},
                {"platform": "tiki", "product_id": "p1", "review_id": ""},
            ])
        self.assertEqual(connection.calls, [])

    def test_unexpected_sql_action_is_rolled_back(self):
        connection = ScriptedConnection(responses=[("DELETE",)])
        with self.assertRaises(RuntimeError):
            store(connection).upsert_reviews_with_stats([
                {"platform": "tiki", "product_id": "p1", "review_id": "r1", "rating": 1}
            ])
        self.assertEqual(connection.commits, 0)
        self.assertEqual(connection.rollbacks, 1)

    def test_empty_input_does_not_touch_database(self):
        connection = ScriptedConnection()
        result = store(connection).upsert_reviews_with_stats([])
        self.assertEqual(set(result.values()), {0})
        self.assertEqual(connection.calls, [])
        self.assertEqual(store(connection).upsert_reviews([]), 0)


class CrawlHistoryTests(unittest.TestCase):
    def test_loads_stored_result_without_inventing_new_or_duplicate_totals(self):
        row = ("run", "tiki", "p1", "", "Sản phẩm", "", 100, "no_reviews", 0, 0,
               datetime(2026, 12, 6), datetime(2026, 12, 6), None)
        connection = ScriptedConnection(rows=[row])
        frame = store(connection).load_crawl_runs(limit=20)
        self.assertEqual(frame.columns.tolist(), CRAWL_RUN_COLUMNS)
        self.assertEqual(frame.iloc[0]["status"], "no_reviews")
        self.assertNotIn("inserted", frame.columns)
        query, values = connection.calls[0]
        self.assertIn("SELECT TOP (?)", query)
        self.assertIn("ORDER BY started_at DESC, run_id DESC", query)
        self.assertEqual(values, (20,))

    def test_rejects_unbounded_or_non_integer_history_requests(self):
        connection = ScriptedConnection()
        for limit in [0, 201, True, "20", 2.5]:
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                store(connection).load_crawl_runs(limit)
        self.assertEqual(connection.calls, [])


class ReviewMetadataMergeTests(unittest.TestCase):
    def test_partial_extra_fields_preserve_old_keys_overlay_provided_and_clear_none(self):
        previous = {"old": "giữ nguyên", "current": "old", "nullable": "clear me"}
        connection = ScriptedConnection(responses=[(json.dumps(previous, ensure_ascii=False),)])
        count = store(connection).upsert_reviews([{
            "platform": "tiki", "product_id": "p1", "review_id": "r1",
            "current": "mới", "nullable": None,
            "raw_payload": {"current_source": "new blob"},
        }])
        self.assertEqual(count, 1)
        query, identity = next((q, p) for q, p in connection.calls if "SELECT extra_fields_json" in q)
        self.assertIn("WITH (UPDLOCK, HOLDLOCK)", query)
        self.assertEqual(identity, ("tiki", "p1", "r1"))
        merge, values = next((q, p) for q, p in connection.calls if "MERGE dbo.reviews" in q)
        self.assertIn("extra_fields_json", merge)
        self.assertEqual(json.loads(values[-1]), {"old": "giữ nguyên", "current": "mới", "nullable": None})
        self.assertIn("giữ nguyên", values[-1])
        self.assertEqual(json.loads(values[3]), {"current_source": "new blob"})
        self.assertEqual(connection.commits, 1)

    def test_metadata_merge_is_scoped_to_full_identity_and_keeps_action_counts(self):
        connection = ScriptedConnection(responses=[
            ('{"p1_only":1,"current":"old"}',), ("UPDATE",),
            ('{"p2_only":2,"current":"old"}',), ("UPDATE",),
        ])
        result = store(connection).upsert_reviews_with_stats([
            {"platform": "tiki", "product_id": "p1", "review_id": "r1", "current": "first"},
            {"platform": "tiki", "product_id": "p2", "review_id": "r1", "current": "second"},
        ])
        reads = [(q, p) for q, p in connection.calls if "SELECT extra_fields_json" in q]
        self.assertEqual([identity for _, identity in reads], [("tiki", "p1", "r1"), ("tiki", "p2", "r1")])
        writes = [values for query, values in connection.calls if "MERGE dbo.reviews" in query]
        self.assertEqual(json.loads(writes[0][-1]), {"p1_only": 1, "current": "first"})
        self.assertEqual(json.loads(writes[1][-1]), {"p2_only": 2, "current": "second"})
        self.assertEqual(result["updated"], 2)
        self.assertEqual(result["processed"], 2)

    def test_unreadable_metadata_is_not_treated_as_a_mapping(self):
        for old in [None, "not json", '["array"]', "null", "123"]:
            with self.subTest(old=old):
                connection = ScriptedConnection(responses=[(old,)])
                store(connection).upsert_reviews([
                    {"platform": "tiki", "product_id": "p1", "review_id": "r1", "current": "new"}
                ])
                values = next(p for q, p in connection.calls if "MERGE dbo.reviews" in q)
                self.assertEqual(json.loads(values[-1]), {"current": "new"})

    def test_extra_field_read_failure_rolls_back_product_and_review_batch(self):
        connection = ScriptedConnection(fail_query="SELECT extra_fields_json")
        with self.assertRaises(RuntimeError):
            store(connection).upsert_reviews([
                {"platform": "tiki", "product_id": "p1", "review_id": "r1", "current": "new"}
            ])
        self.assertEqual(connection.commits, 0)
        self.assertEqual(connection.rollbacks, 1)
        self.assertFalse(any("MERGE dbo.reviews" in query for query, _ in connection.calls))

    def test_source_blob_without_extra_fields_does_not_read_or_replace_metadata(self):
        connection = ScriptedConnection()
        store(connection).upsert_reviews([
            {"platform": "tiki", "product_id": "p1", "review_id": "r1", "raw_payload": {"new": True}}
        ])
        self.assertFalse(any("SELECT extra_fields_json" in query for query, _ in connection.calls))
        review_query = next(query for query, _ in connection.calls if "MERGE dbo.reviews" in query)
        self.assertNotIn("extra_fields_json", review_query)
        self.assertIn("raw_payload", review_query)

    def test_new_record_with_extra_fields_counts_actual_insert(self):
        connection = ScriptedConnection(responses=[None, ("INSERT",)])
        result = store(connection).upsert_reviews_with_stats([
            {"platform": "tiki", "product_id": "p1", "review_id": "r1", "custom": "new"}
        ])
        self.assertEqual(result["inserted"], 1)
        self.assertEqual(result["processed"], 1)


if __name__ == "__main__":
    unittest.main()
