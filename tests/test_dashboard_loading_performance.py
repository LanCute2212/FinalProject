"""Dashboard reads avoid crawler payloads without changing review content."""

import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from src.storage.sql_server_store import SQLServerStore


class ProjectedCursor:
    def __init__(self, connection):
        self.connection = connection
        self.columns = []

    def execute(self, query, *parameters):
        self.connection.queries.append(query)
        self.columns = re.findall(r"\[([^]]+)\]", query.split(" FROM ", 1)[0])
        return self

    def fetchall(self):
        return [tuple(record.get(column) for column in self.columns)
                for record in self.connection.records]


class ProjectedConnection:
    def __init__(self, records):
        self.records = records
        self.queries = []

    def cursor(self):
        return ProjectedCursor(self)


def review_record():
    # Long originals must remain complete even when raw crawler JSON is skipped.
    text = "Đánh giá nguyên gốc: giao hàng tốt nhưng bao bì móp. " * 100
    return {
        "platform": "tiki",
        "product_id": "0000123",
        "review_id": "0000456",
        "rating": 4,
        "comment_text": text,
        "comment_text_raw": text,
        "comment_text_clean": "Nội dung đã làm sạch",
        "comment_text_segmented": "nội_dung đã làm_sạch",
        "raw_payload": '{"original_crawler_response": "large payload"}',
        "is_duplicate": False,
        "is_valid_for_analysis": True,
        "first_seen_run_id": "internal-run",
        "extra_fields_json": json.dumps({"custom_field": "Thông tin bổ sung"}),
    }


class DashboardProjectionTests(unittest.TestCase):
    def setUp(self):
        values = {key: value for key, value in os.environ.items() if not key.startswith("SQLSERVER_")}
        environment = patch.dict("os.environ", values, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def test_dashboard_projection_omits_payload_in_query_and_keeps_all_review_content(self):
        record = review_record()
        connection = ProjectedConnection([record])
        store = SQLServerStore(connection=connection, initialize=False)

        projected = store.load_reviews_dataframe(include_raw_payload=False)

        self.assertNotIn("[raw_payload]", connection.queries[-1])
        self.assertNotIn("raw_payload", projected.columns)
        for column in ("platform", "product_id", "review_id", "comment_text",
                       "comment_text_raw", "comment_text_clean", "comment_text_segmented",
                       "rating", "is_duplicate", "is_valid_for_analysis"):
            self.assertEqual(projected.loc[0, column], record[column])
        self.assertEqual(projected.loc[0, "custom_field"], "Thông tin bổ sung")
        self.assertNotIn("first_seen_run_id", projected.columns)

        full = store.load_reviews_dataframe()
        self.assertIn("[raw_payload]", connection.queries[-1])
        self.assertEqual(full.loc[0, "raw_payload"], record["raw_payload"])
        pd.testing.assert_frame_equal(projected, full.drop(columns="raw_payload"))

    def test_empty_dashboard_projection_preserves_useful_columns_without_payload(self):
        connection = ProjectedConnection([])
        store = SQLServerStore(connection=connection, initialize=False)

        frame = store.load_reviews_dataframe(include_raw_payload=False)

        self.assertTrue(frame.empty)
        self.assertNotIn("raw_payload", frame.columns)
        for column in ("platform", "product_id", "review_id", "rating", "comment_text_raw"):
            self.assertIn(column, frame.columns)

    def test_full_export_still_contains_unmodified_crawler_payload(self):
        record = review_record()
        connection = ProjectedConnection([record])
        store = SQLServerStore(connection=connection, initialize=False)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "reviews.csv"
            self.assertEqual(store.export_reviews_csv(output), 1)
            exported = pd.read_csv(output, encoding="utf-8-sig", dtype=str)

        self.assertIn("[raw_payload]", connection.queries[-1])
        self.assertEqual(exported.loc[0, "raw_payload"], record["raw_payload"])
        self.assertEqual(exported.loc[0, "comment_text_raw"], record["comment_text_raw"])

    def test_app_requests_projection_instead_of_loading_then_dropping_payload(self):
        import app

        store = Mock()
        store.load_reviews_dataframe.return_value = pd.DataFrame({
            "review_id": ["0000456"], "rating": ["4"],
            "created_at": ["2026-12-10"], "comment_text_raw": ["Nội dung gốc"],
        })
        context = Mock()
        context.__enter__ = Mock(return_value=store)
        context.__exit__ = Mock(return_value=False)
        with patch.object(app, "SQLServerStore", return_value=context):
            frame = app.load_data.__wrapped__(
                "unused.csv", 0.0, sql_server="remote-test", database_name="test_database",
            )

        store.load_reviews_dataframe.assert_called_once_with(include_raw_payload=False)
        self.assertEqual(frame.loc[0, "comment_text_raw"], "Nội dung gốc")
        self.assertEqual(frame.loc[0, "rating"], 4)
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(frame["created_at"]))


class SQLQueryTimeoutTests(unittest.TestCase):
    def setUp(self):
        values = {key: value for key, value in os.environ.items() if not key.startswith("SQLSERVER_")}
        environment = patch.dict("os.environ", values, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def test_opened_connections_have_query_timeout_before_first_statement(self):
        bootstrap, database = Mock(), Mock()
        bootstrap.cursor.return_value.fetchone.return_value = (1,)

        def bootstrap_execute(*args):
            self.assertEqual(bootstrap.timeout, 30)
            return bootstrap.cursor.return_value

        def database_execute(*args):
            self.assertEqual(database.timeout, 30)
            return database.cursor.return_value

        bootstrap.cursor.return_value.execute.side_effect = bootstrap_execute
        database.cursor.return_value.execute.side_effect = database_execute
        with patch("src.storage.sql_server_store.pyodbc.connect",
                   side_effect=[bootstrap, database]) as connect:
            store = SQLServerStore()

        self.assertEqual(connect.call_count, 2)
        self.assertIs(store.connection, database)
        self.assertEqual(bootstrap.timeout, 30)
        self.assertEqual(database.timeout, 30)
        bootstrap.close.assert_called_once_with()

    def test_bootstrap_timeout_closes_connection_and_propagates_failure(self):
        bootstrap = Mock()
        bootstrap.cursor.return_value.execute.side_effect = TimeoutError("SQL query timed out")
        with patch("src.storage.sql_server_store.pyodbc.connect",
                   return_value=bootstrap) as connect:
            with self.assertRaisesRegex(TimeoutError, "SQL query timed out"):
                SQLServerStore()

        self.assertEqual(connect.call_count, 1)
        self.assertEqual(bootstrap.timeout, 30)
        bootstrap.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
