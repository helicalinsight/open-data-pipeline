from ..logger.logger import Logger, logger
from ..exceptions.exceptions import *
from .db_connector import DatabaseConnector
from ..pipeline.utilities import Utilities

logger = Logger
utils = Utilities()


class Db2(DatabaseConnector):
    def __init__(self, spark):
        super().__init__()
        self.spark = spark

    @logger.generate
    def connect(self, connection_id):
        try:
            logger.info("Connecting to db2..")
            config = connection_id["details"]
            logger.debug(f"Connection_details: {config}")
            config.update({"driver": "com.ibm.db2.jcc.DB2Driver"})
            config.update(
                {
                    "url": "jdbc:db2://"
                    + config["host"]
                    + ":"
                    + str(config["port"])
                    + "/"
                    + config["database"]
                }
            )
            conn = config.copy()
            conn["user"] = conn.pop("username")
            conn.pop("type", None)
            conn.pop("sourceName", None)
            pool = conn.get("connection_pool")
            if pool is None or pool.get("spark_pooling") is None:
                pass
            else:
                conn.update(pool.get("spark_pooling", {}))
            logger.info("Connection to db2 is successfull.")
            return conn
        except Exception as e:
            logger.error(
                f"Failed to connect to Db2. Operation Completed with Exception: {str(e)}"
            )
            raise DatabaseConnectionException("Failed to connect to db2.")

    @logger.generate
    def test_connection(self, configuration, connection):
        try:
            logger.info("Testing db2 connection.")
            first_table = configuration["table_name"]
            database, table = self.check_database(first_table, connection)
            test_query = (
                "(SELECT * FROM "
                + table
                + " FETCH FIRST 1 ROW ONLY) AS test_query"
            )
            config_dict = connection.copy()
            config_dict.update({"dbtable": test_query})
            self.spark.read.format("jdbc").options(**config_dict).load()
            logger.info("Db2 connection test successful!")
            return True
        except Exception as e:
            logger.error(
                f"Failed to connect to Db2. Operation Completed with Exception: {str(e)}"
            )
            raise DatabaseConnectionException("Failed to test db2 connection.")

    @logger.generate
    def fetch_data(self, configuration, connection, custom_config={}):
        try:
            dfs = {}
            database, table = self.check_database(configuration["table_name"], connection)
            if "columns" in configuration and len(configuration["columns"]) > 0:
                columns = configuration["columns"]
                columns_str = ", ".join(columns)
                query = f"SELECT {columns_str} FROM {table}"
            else:
                query = f"SELECT * FROM {table}"
            config_dict = connection.copy()
            config_dict.update({"query": query})
            logger.info("Fetching the db2 database.")
            config_dict.update(custom_config)
            if "query" and "dbtable" in config_dict:
                if "query" in custom_config:
                    config_dict.pop("dbtable", None)
                elif "dbtable" in custom_config:
                    config_dict.pop("query", None)
            logger.debug(f"config: {config_dict}")
            df = self.spark.read.format("jdbc").options(**config_dict).load()
            new_columns = [utils.clean_column_name(col) for col in df.columns]
            df = df.toDF(*new_columns)
            alias = configuration.get("dataframe_alias", "db2_" + database + "_" + table)
            dfs.update({configuration["df_id"]: {"df": df, "alias": alias}})
            logger.info("Fetched data successfully.")
            return dfs
        except Exception as e:
            logger.error(f"Error occured while fetching data from db2: {str(e)}")
            raise DatabaseConnectionException("Failed to fetch the data from database.")

    @logger.generate
    def write_data(self, configuration, connection, dataframe, custom_config={}):
        """
        Writes data to Db2 database table
        """
        try:
            database, table = self.check_database(configuration["table_name"], connection)
            logger.info("Writing data to db2")
            config_dict = connection.copy()
            config_dict.update({"dbtable": table})
            config_dict.update(custom_config)
            logger.debug(f"config: {config_dict}")
            mode = (
                config_dict.get("mode")
                if config_dict.get("mode")
                else self.DEFAULT_DB_CONNECTOR_MODE
            )
            if config_dict.get("mode"):
                config_dict.pop("mode")
            dataframe.write.format("jdbc").options(**config_dict).mode(mode).save()
            logger.info("Write data to Db2 database table successful")
            return True
        except Exception as e:
            logger.error(
                f"Failed to write data to Db2 database table. Operation Completed with Exception: {str(e)}"
            )
            raise DatabaseConnectionException("Failed to write to db2 database.")

    def check_database(self, configuration, connection):
        try:
            if connection["database"] is None:
                database = configuration.split(".")[0]
                table = configuration.split(".")[1]
            else:
                database = connection["database"]
                table = configuration
            logger.debug(f"Database details, database: {database}, table: {table}")
            logger.debug("Database exists..")
            return database, table
        except Exception as e:
            logger.error(f"Failed to check db2 database: {str(e)}")
            raise DatabaseConnectionException("Failed to check database.")
