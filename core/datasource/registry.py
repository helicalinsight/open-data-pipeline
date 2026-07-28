"""
Central registry of supported SQL database dialects.

``DEFAULT_DRIVERS`` is the **single source of truth** for all SQL dialect
metadata — driver strings, default ports, connectivity test queries, and
LIMIT syntax styles.  It is consumed by:

- ``core.datasource.implementations.sql_alchemy`` — for dialect resolution
- ``core.datasource.utils.CreateStrings`` — for query generation
- ``core.datasource.connector`` — for auto-registration of SQLAlchemy-backed databases

To add a new standard RDBMS database, add a single entry here. No other
Python files need to change unless the database has non-standard behaviour.
"""

from typing import Any, Dict

# ---------------------------------------------------------------------------
# Limit-style constants
# ---------------------------------------------------------------------------
# "limit"       → SELECT ... LIMIT N          (MySQL, Postgres, Snowflake, etc.)
# "top"         → SELECT TOP N ...            (SQL Server)
# "first"       → SELECT FIRST N ...          (Firebird)
# "fetch_first"        → ... FETCH FIRST N ROWS ONLY (Oracle, schema-specific quoting)
# "fetch_first_simple" → ... FETCH FIRST N ROWS ONLY (Db2 and similar)
# ---------------------------------------------------------------------------

DEFAULT_DRIVERS: Dict[str, Dict[str, Any]] = {
    "postgres": {
        "drivername": "postgresql+psycopg2",
        "default_port": 5432,
        "version_query": "SELECT VERSION()",
        "limit_style": "limit",
    },
    "mysql": {
        "drivername": "mysql+mysqlconnector",
        "default_port": 3306,
        "version_query": "SELECT VERSION()",
        "limit_style": "limit",
    },
    "ms_sql_server": {
        "drivername": "mssql+pyodbc",
        "driver_name": "ODBC Driver 18 for SQL Server",
        "default_port": 1433,
        "version_query": "SELECT @@VERSION;",
        "limit_style": "top",
    },
    "oracle": {
        "drivername": "oracle+cx_oracle",
        "default_port": 1521,
        "version_query": "SELECT * FROM v$version",
        "limit_style": "fetch_first",
    },
    "firebird": {
        "drivername": "firebird+firebird",
        "default_port": 3050,
        "version_query": "SELECT rdb$get_context('SYSTEM', 'ENGINE_VERSION') FROM rdb$database;",
        "limit_style": "first",
    },
    "snowflake": {
        "drivername": "snowflake",
        "default_port": None,
        "version_query": "select current_version()",
        "limit_style": "limit",
    },
    "databricks": {
        "drivername": "databricks",
        "default_port": None,
        "version_query": "SELECT current_catalog()",
        "limit_style": "limit",
    },
    "cockroachdb": {
        "drivername": "cockroachdb",
        "default_port": 26257,
        "version_query": "SELECT VERSION()",
        "limit_style": "limit",
    },
    "clickhouse": {
        "drivername": "clickhouse+http",
        "default_port": 8123,
        "version_query": "SELECT version()",
        "limit_style": "limit",
    },
    "greenplum": {
        "drivername": "greenplum+psycopg2",
        "default_port": 5432,
        "version_query": "SELECT VERSION()",
        "limit_style": "limit",
    },
    "db2": {
        "drivername": "db2+ibm_db",
        "default_port": 50000,
        "version_query": "SELECT SERVICE_LEVEL FROM SYSIBMADM.ENV_INST_INFO",
        "limit_style": "fetch_first_simple",
    },
}
