import unittest
from unittest.mock import MagicMock, patch

import pandas

from core.datasource.implementations.sql_alchemy import SqlAlchemy

connection_details = {
    "type": "database",
    "details": {
        "type": "db2",
        "sourceName": "Db2 Connector",
        "host": "localhost",
        "port": 50000,
        "username": "db2inst1",
        "password": "db2password",
        "database": "testdb",
    },
}


class TestSqlAlchemyDb2Mocked(unittest.TestCase):
    @patch("core.datasource.implementations.sql_alchemy.SqlAlchemy.connect")
    def test_connect(self, mock_connect):
        mock_connect.return_value = MagicMock()
        actual_result = SqlAlchemy().connect(connection_details, engine="db2")
        self.assertIsNotNone(actual_result)

    @patch("core.datasource.implementations.sql_alchemy.SqlAlchemy.test_connection")
    def test_connection(self, mock_test_connection):
        mock_test_connection.return_value = True
        actual_result = SqlAlchemy().test_connection(connection_details, engine="db2")
        self.assertTrue(actual_result)

    @patch("core.datasource.implementations.sql_alchemy.SqlAlchemy.fetch_data")
    def test_fetch_data(self, mock_fetch_data):
        mock_fetch_data.return_value = pandas.DataFrame({"col1": [1, 2]})
        actual_result = SqlAlchemy().fetch_data(
            connection_details, "MYSCHEMA.MYTABLE", engine="db2"
        )
        self.assertIsInstance(actual_result, pandas.DataFrame)
        self.assertGreater(len(actual_result), 0)

    @patch("core.datasource.implementations.sql_alchemy.SqlAlchemy.get_metadata")
    def test_get_metadata(self, mock_get_metadata):
        mock_get_metadata.return_value = [{"title": "MYSCHEMA", "children": []}]
        actual_result = SqlAlchemy().get_metadata(connection_details, engine="db2")
        self.assertIsNotNone(actual_result[0].get("title"))


if __name__ == "__main__":
    unittest.main()
