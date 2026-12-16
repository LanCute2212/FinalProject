"""Streamlit entry point for the local, read-only P5 browser audit only."""
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.storage.sql_server_store import SQLServerStore


class ReadCursor:
    def __init__(self, cursor):
        self.cursor = cursor

    def execute(self, query, *args):
        if not query.strip().upper().startswith('SELECT ') or ';' in query.strip().rstrip(';'):
            raise RuntimeError('Only single SELECT statements allowed in this audit')
        self.cursor.execute(query, *args)
        return self

    def __iter__(self):
        return iter(self.cursor)

    def fetchone(self):
        return self.cursor.fetchone()

    def fetchall(self):
        return self.cursor.fetchall()

    @property
    def description(self):
        return self.cursor.description


class ReadConnection:
    def __init__(self, connection):
        self.connection = connection

    def cursor(self):
        return ReadCursor(self.connection.cursor())

    def commit(self):
        self.connection.rollback()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        self.connection.close()


if __name__ == '__main__':
    original = SQLServerStore.__init__

    def read_only(store, server=None, database_name=None, driver=None, connection=None, initialize=False):
        original(store, server, database_name, driver, connection, initialize=False)
        store.connection = ReadConnection(store.connection)

    # Use in a dedicated Streamlit process for the browser run, never in app.py.
    with patch.object(SQLServerStore, '__init__', read_only):
        runpy.run_path(str(ROOT / 'app.py'), run_name='__main__')
