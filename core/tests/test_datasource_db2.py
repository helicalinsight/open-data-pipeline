"""Unit tests for IBM Db2 datasource registration and query helpers."""

import unittest

from core.datasource.connector import DataSourceConnector
from core.datasource.implementations.sql_alchemy import SqlAlchemy
from core.datasource.registry import DEFAULT_DRIVERS
from core.datasource.utils import CreateStrings


class TestDb2Registry(unittest.TestCase):
    def test_db2_driver_registered(self):
        driver = DEFAULT_DRIVERS["db2"]
        self.assertEqual(driver["drivername"], "db2+ibm_db")
        self.assertEqual(driver["default_port"], 50000)
        self.assertEqual(driver["limit_style"], "fetch_first_simple")

    def test_connector_creates_sqlalchemy_instance(self):
        connector = DataSourceConnector().create("db2")
        self.assertIsInstance(connector, SqlAlchemy)


class TestDb2CreateStrings(unittest.TestCase):
    def setUp(self):
        self.create_strings = CreateStrings()

    def test_get_query_string(self):
        query = self.create_strings.get_query_string("db2")
        self.assertIn("SYSIBMADM.ENV_INST_INFO", query)

    def test_get_fetch_data_string(self):
        query = self.create_strings.get_fetch_data_string(
            "db2", "MYSCHEMA.MYTABLE", num_rows=10
        )
        self.assertEqual(
            query, "SELECT * FROM MYSCHEMA.MYTABLE FETCH FIRST 10 ROWS ONLY"
        )

    def test_get_fetch_data_string_with_columns(self):
        query = self.create_strings.get_fetch_data_string(
            "db2", "MYSCHEMA.MYTABLE", columns=["col1", "col2"], num_rows=5
        )
        self.assertEqual(
            query, "SELECT col1, col2 FROM MYSCHEMA.MYTABLE FETCH FIRST 5 ROWS ONLY"
        )

    def test_create_connection_string(self):
        url = self.create_strings.create_connection_string(
            {
                "driver": "db2+ibm_db",
                "username": "db2inst1",
                "password": "secret",
                "host": "localhost",
                "port": 50000,
                "database": "testdb",
            },
            "db2",
        )
        self.assertEqual(str(url), "db2+ibm_db://db2inst1:***@localhost:50000/testdb")


if __name__ == "__main__":
    unittest.main()
