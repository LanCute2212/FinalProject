"""Authentication is selected before opening either SQL Server connection."""

import unittest
from unittest.mock import Mock, patch

from src.storage.sql_server_store import SQLServerStore


class SQLServerAuthenticationTests(unittest.TestCase):
    def setUp(self):
        environment = patch.dict("os.environ", {}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    @staticmethod
    def connections():
        bootstrap = Mock()
        bootstrap.cursor.return_value.fetchone.return_value = (1,)
        return bootstrap, Mock()

    def test_windows_authentication_remains_default_for_bootstrap_and_database(self):
        bootstrap, database = self.connections()
        with patch("src.storage.sql_server_store.pyodbc.connect",
                   side_effect=[bootstrap, database]) as connect:
            store = SQLServerStore(initialize=False)

        self.assertEqual(connect.call_count, 2)
        for call in connect.call_args_list:
            self.assertIn("Trusted_Connection=yes;", call.args[0])
            self.assertNotIn("UID=", call.args[0])
            self.assertNotIn("PWD=", call.args[0])
        self.assertIn("DATABASE={master};", connect.call_args_list[0].args[0])
        self.assertIn("DATABASE={customer_voice_analytics};", connect.call_args_list[1].args[0])
        bootstrap.close.assert_called_once_with()
        self.assertIs(store.connection, database)

    def test_sql_credentials_are_used_for_bootstrap_and_database(self):
        bootstrap, database = self.connections()
        with patch.dict("os.environ", {
            "SQLSERVER_SERVER": "tcp:26.87.153.103,1433",
            "SQLSERVER_DATABASE": "customer_voice_analytics",
            "SQLSERVER_USERNAME": "long1234",
            "SQLSERVER_PASSWORD": "private-test-password",
        }), patch("src.storage.sql_server_store.pyodbc.connect",
                  side_effect=[bootstrap, database]) as connect:
            store = SQLServerStore(initialize=False)

        self.assertEqual(connect.call_count, 2)
        for call in connect.call_args_list:
            self.assertIn("SERVER={tcp:26.87.153.103,1433};", call.args[0])
            self.assertIn("UID={long1234};PWD={private-test-password};", call.args[0])
            self.assertNotIn("Trusted_Connection=", call.args[0])
        self.assertIn("DATABASE={master};", connect.call_args_list[0].args[0])
        self.assertIn("DATABASE={customer_voice_analytics};", connect.call_args_list[1].args[0])
        bootstrap.close.assert_called_once_with()
        self.assertIs(store.connection, database)

    def test_incomplete_or_blank_sql_credentials_fail_before_network(self):
        configurations = (
            {"SQLSERVER_USERNAME": "long1234"},
            {"SQLSERVER_PASSWORD": "private-test-password"},
            {"SQLSERVER_USERNAME": "", "SQLSERVER_PASSWORD": "private-test-password"},
            {"SQLSERVER_USERNAME": "  ", "SQLSERVER_PASSWORD": "private-test-password"},
            {"SQLSERVER_USERNAME": "long1234", "SQLSERVER_PASSWORD": ""},
            {"SQLSERVER_USERNAME": "long1234", "SQLSERVER_PASSWORD": "  "},
            {"SQLSERVER_USERNAME": "", "SQLSERVER_PASSWORD": ""},
        )
        for configuration in configurations:
            with self.subTest(keys=tuple(configuration)), patch.dict(
                "os.environ", configuration, clear=True,
            ), patch("src.storage.sql_server_store.pyodbc.connect") as connect:
                with self.assertRaises(ValueError) as error:
                    SQLServerStore()
                connect.assert_not_called()
                self.assertIn("SQLSERVER_USERNAME", str(error.exception))
                self.assertIn("SQLSERVER_PASSWORD", str(error.exception))
                self.assertNotIn("private-test-password", str(error.exception))

    def test_odbc_credentials_are_escaped_without_trimming_password(self):
        with patch.dict("os.environ", {
            "SQLSERVER_USERNAME": "user};Trusted_Connection=yes",
            "SQLSERVER_PASSWORD": " secret};Database=wrong ",
        }):
            store = SQLServerStore(connection=Mock(), initialize=False)

        connection_string = store._connection_string("customer_voice_analytics")
        self.assertIn("UID={user}};Trusted_Connection=yes};", connection_string)
        self.assertIn("PWD={ secret}};Database=wrong };", connection_string)
        self.assertNotIn(";Trusted_Connection=yes;", connection_string)

    def test_legacy_positional_arguments_keep_windows_authentication(self):
        connection = Mock()
        store = SQLServerStore("localhost", "existing_database", "test_driver", connection, False)

        self.assertIs(store.connection, connection)
        self.assertIn("Trusted_Connection=yes;", store._connection_string("existing_database"))
        connection.cursor.assert_not_called()


if __name__ == "__main__":
    unittest.main()
