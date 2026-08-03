from .generic_jdbc import GenericJDBCConnector
from .astra import Astra
from .cassandra import Cassandra
from .googlesheet import GoogleSheet
from .s3 import S3
from .couchbase import Couchbase

# We retain Redshift since its YAML profile was missing/unmigrated
from .redshift import Redshift

from ..logger.logger import Logger, logger
from ..exceptions.exceptions import *

try:
    from core.datasource.registry import DB_PROFILES
except ImportError:
    DB_PROFILES = {}

logger = Logger

class DatabaseProvider:
    # Legacy connectors not fully generalized
    collection_mapping = {
        "astra": Astra,
        "cassandra": Cassandra,
        "google_sheets": GoogleSheet,
        "s3": S3,
        "couchbase": Couchbase,
        "redshift": Redshift
    }

    @staticmethod
    @logger.generate
    def create_object(collection, spark):
        try:
            logger.debug("Creating db object..")
            logger.debug(f"The database collection is {collection}")
            
            db_type = collection
            if db_type == "sqlserver":
                db_type = "ms_sql_server"
                
            # If the database has a generalized JDBC YAML config, route it there!
            if db_type in DB_PROFILES and DB_PROFILES[db_type].get("spark", {}).get("jdbc"):
                logger.debug(f"Using GenericJDBCConnector for {db_type}")
                return GenericJDBCConnector(spark, db_type)
                
            connector_class = DatabaseProvider.collection_mapping.get(collection)
            if not connector_class:
                raise ValueError(f"No connector found for {collection}")
                
            logger.debug("Returning db object..")
            return connector_class(spark)
        except Exception as e:
            logger.error(f"Error while creating db object: {str(e)}")
            raise UtilsException("Failed to create object.") from e
