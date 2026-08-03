from ..logger.logger import Logger, logger
from ..exceptions.exceptions import *
from .db_connector import DatabaseConnector
from ..pipeline.utilities import Utilities
import os

try:
    from core.datasource.registry import DB_PROFILES
except ImportError:
    DB_PROFILES = {}

logger = Logger
utils = Utilities()

class GenericJDBCConnector(DatabaseConnector):
    def __init__(self, spark, db_type):
        super().__init__()
        self.spark = spark
        self.db_type = db_type
        self.profile = DB_PROFILES.get(db_type, {})
        self.jdbc_config = self.profile.get("spark", {}).get("jdbc", {})

    def _build_options(self, connection):
        config_dict = connection.copy()
        
        # 1. Format URL
        url_template = self.jdbc_config.get("url_template")
        url_key = self.jdbc_config.get("url_key", "url")
        
        if url_template:
            # Snowflake uses {account}, standard uses {host}
            account = config_dict.get("account", config_dict.get("host", ""))
            config_dict[url_key] = url_template.format(
                host=config_dict.get("host", ""),
                port=config_dict.get("port", ""),
                database=config_dict.get("database", ""),
                account=account,
                s3_staging_dir=config_dict.get("s3_staging_dir", "")
            )
            
        # 2. Add fixed options
        fixed_options = self.jdbc_config.get("fixed_options", {})
        for k, v in fixed_options.items():
            config_dict[k] = v
            
        # 3. Map keys using options_mapping
        options_mapping = self.jdbc_config.get("options_mapping", {})
        for standard_key, jdbc_key in options_mapping.items():
            if standard_key in config_dict:
                config_dict[jdbc_key] = config_dict.pop(standard_key)
                
        # 4. Set Driver
        driver = self.jdbc_config.get("driver")
        if driver:
            config_dict["driver"] = driver
            
        # Remove internal payload fields that Spark shouldn't see
        config_dict.pop("type", None)
        config_dict.pop("sourceName", None)
        
        # Apply connection pool if present
        pool = config_dict.get("connection_pool")
        if pool and "spark_pooling" in pool:
            config_dict.update(pool["spark_pooling"])
            
        return config_dict

    @logger.generate
    def connect(self, connection_id):
        try:
            logger.info(f"Connecting to {self.db_type}..")
            config = connection_id["details"]
            logger.debug(f"Connection_details: {config}")
            return self._build_options(config)
        except Exception as e:
            logger.error(f"Failed to connect to {self.db_type}. Exception: {str(e)}")
            raise DatabaseConnectionException(f"Failed to connect to {self.db_type}.")

    @logger.generate
    def test_connection(self, configuration, connection):
        try:
            logger.info(f"Testing {self.db_type} connection.")
            first_table = configuration['table_name']
            database, table = self.check_database(first_table, connection)
            test_query = "(SELECT * FROM " + table + " LIMIT 1) AS test_query"
            
            config_dict = connection.copy()
            config_dict.update({"dbtable": test_query})
            
            format_type = self.jdbc_config.get("format", "jdbc")
            self.spark.read.format(format_type).options(**config_dict).load()
            logger.info(f"{self.db_type} connection test successful!")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to {self.db_type}. Exception: {str(e)}")
            raise DatabaseConnectionException(f"Failed to test {self.db_type} connection.")

    @logger.generate
    def fetch_data(self, configuration, connection, custom_config={}):
        try:
            dfs = {}
            database, table = self.check_database(configuration["table_name"], connection)
            if "columns" in configuration and len(configuration["columns"]) > 0:
                columns = configuration['columns']
                columns_str = ', '.join(columns)
                query = f"SELECT {columns_str} FROM {table}"
            else:
                query = f"SELECT * FROM {table}"
                
            config_dict = connection.copy()
            config_dict.update({"query": query})
            config_dict.update(custom_config)
            
            if "query" in config_dict and "dbtable" in config_dict:
                if "query" in custom_config:
                    config_dict.pop("dbtable", None) 
                elif "dbtable" in custom_config:
                    config_dict.pop("query", None)
                    
            format_type = self.jdbc_config.get("format", "jdbc")
            df = self.spark.read.format(format_type).options(**config_dict).load()
            new_columns = [utils.clean_column_name(col) for col in df.columns]
            df = df.toDF(*new_columns)
            
            alias = configuration.get("dataframe_alias", f"{self.db_type}_{database}_{table}")
            dfs.update({configuration["df_id"]: {"df": df, "alias": alias}})
            return dfs
        except Exception as e:
            logger.error(f"Error occured while fetching data from {self.db_type}: {str(e)}")
            raise DatabaseConnectionException("Failed to fetch the data from database.")

    @logger.generate
    def write_data(self, configuration, connection, dataframe, custom_config={}):
        try:
            database, table = self.check_database(configuration["table_name"], connection)
            logger.info(f"Writing data to {self.db_type}")
            config_dict = connection.copy()
            config_dict.update({"dbtable": table})
            config_dict.update(custom_config)
            
            if "query" in config_dict:
                config_dict.pop("query", None)
                
            mode = configuration.get("mode", self.DEFAULT_DB_CONNECTOR_MODE)
            
            format_type = self.jdbc_config.get("format", "jdbc")
            dataframe.write.format(format_type).options(**config_dict).mode(mode).save()
            return True
        except Exception as e:
            logger.error(f"Exception while writing data to {self.db_type}: {str(e)}")
            raise DatabaseConnectionException(f"Failed to write data to {self.db_type}.")

    @logger.generate
    def check_database(self, table, connection):
        try:
            db = ""
            if len(table.split('.')) > 1:
                db, table = table.split('.')[0], table.split('.')[1]
            elif "database" in connection:
                db = connection["database"]
            elif "sfDatabase" in connection:
                db = connection["sfDatabase"]
            elif "HTTPPath" in connection: # databricks
                db = connection.get("schema", "")
            return db, table
        except Exception as e:
            logger.error(f"Could not check Database Name due to {str(e)}")
            raise DatabaseConnectionException("Check schema configurations.")

