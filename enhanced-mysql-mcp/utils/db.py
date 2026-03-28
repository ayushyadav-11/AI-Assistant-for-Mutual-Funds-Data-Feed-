
import os
import mysql.connector
from mysql.connector import pooling
import pandas as pd
from dotenv import load_dotenv

import logging
from pathlib import Path

# Configure file-based logging for MCP server debugging
log_file = Path("C:/Users/acer/Downloads/mysql-mcp-final/mcp_debug.log")
logging.basicConfig(
    filename=log_file,
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    filemode='a'
)
logger = logging.getLogger("mcp_server")

# Load .env from parent directory (legacy-mysql-mcp root)
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

logger.info(f"Loading environment from: {env_path}")
logger.info(f"MYSQL_HOST: {os.getenv('MYSQL_HOST')}")
logger.info(f"MYSQL_DATABASE: {os.getenv('MYSQL_DATABASE')}")

# Create a connection pool
try:
    logger.info("Attempting to create MySQL connection pool...")
    connection_pool = pooling.MySQLConnectionPool(
        pool_name="mcp_pool",
        pool_size=5,
        pool_reset_session=True,
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DATABASE"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        connect_timeout=10,
        use_pure=True,  # Force pure Python implementation to avoid C-extension hangs
        ssl_disabled=True 
    )
    logger.info("Connection pool created successfully")
except Exception as e:
    logger.error(f"Error creating connection pool: {e}")
    print(f"Error creating connection pool: {e}")
    connection_pool = None

def get_connection():
    if not connection_pool:
        logger.error("Attempted to get connection but pool is None")
        raise Exception("Database connection pool is not initialized.")
    try:
        logger.debug("Getting connection from pool...")
        conn = connection_pool.get_connection()
        logger.debug(f"Connection acquired: {conn}")
        return conn
    except Exception as e:
        logger.error(f"Failed to get connection from pool: {e}")
        raise

def execute_query_df(query: str, params=None) -> pd.DataFrame:
    """Execute a SELECT query and return result as a Pandas DataFrame."""
    logger.info(f"Executing query: {query[:50]}... Params: {params}")
    conn = get_connection()
    try:
        # Security check: Allow SELECT, SHOW, DESCRIBE, and WITH (CTEs)
        q_upper = query.strip().upper()
        if not (q_upper.startswith("SELECT") or 
                q_upper.startswith("SHOW") or 
                q_upper.startswith("DESCRIBE") or
                q_upper.startswith("WITH")):
             logger.warning(f"Blocked non-SELECT query: {query}")
             raise ValueError("Only SELECT/SHOW/DESCRIBE/WITH queries are allowed.")
        
        # return pd.read_sql(query, conn, params=params)
        
        logger.debug("Manual cursor execution started...")
        cursor = conn.cursor(dictionary=True)
        try:
            logger.debug(f"Executing cursor.execute with params: {params}")
            cursor.execute(query, params or ())
            logger.debug("Cursor execute completed. Fetching all...")
            rows = cursor.fetchall()
            logger.debug(f"Fetched {len(rows)} rows.")
            df = pd.DataFrame(rows)
            return df
        finally:
            cursor.close()
            logger.debug("Cursor closed.")
    except Exception as e:
        logger.error(f"Query execution failed: {e}")
        raise
    finally:
        if conn:
            logger.debug("Closing connection...")
            conn.close()
            logger.debug("Connection closed")

def get_all_tables_summary():
    """Get a summary of all tables for LLM context."""
    query = """
    SELECT 
        TABLE_NAME, TABLE_COMMENT, TABLE_ROWS
    FROM information_schema.TABLES 
    WHERE TABLE_SCHEMA = %s
    """
    df = execute_query_df(query, (os.getenv("MYSQL_DATABASE"),))
    return df.to_dict(orient='records')

def get_table_schema(table_name: str):
    """Get detailed schema for a specific table."""
    query = f"DESCRIBE `{table_name}`"
    try:
        df = execute_query_df(query)
        return df.to_dict(orient='records')
    except Exception:
        return []

def get_table_description(table_name: str):
    """Get comprehensive table information including schema, stats, relationships, and indexes."""
    result = {
        "table_name": table_name,
        "schema": get_table_schema(table_name),
        "statistics": get_table_stats(table_name),
        "relationships": get_table_relationships(table_name),
        "indexes": get_table_indexes(table_name),
        "sample_data": get_sample_data(table_name, 5)
    }
    return result

def get_table_stats(table_name: str):
    """Get table statistics like row count and size."""
    query = """
    SELECT 
        TABLE_NAME as table_name,
        ENGINE as engine,
        TABLE_ROWS as row_count,
        ROUND((DATA_LENGTH) / 1024 / 1024, 2) as data_size_mb,
        ROUND((INDEX_LENGTH) / 1024 / 1024, 2) as index_size_mb,
        ROUND((DATA_LENGTH + INDEX_LENGTH) / 1024 / 1024, 2) as total_size_mb,
        CREATE_TIME as created_at,
        UPDATE_TIME as updated_at
    FROM information_schema.TABLES
    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
    """
    try:
        df = execute_query_df(query, (os.getenv("MYSQL_DATABASE"), table_name))
        if not df.empty:
            return df.to_dict(orient='records')[0]
    except Exception:
        pass
    return {}

def get_table_relationships(table_name: str):
    """Get foreign key relationships for a table."""
    query = """
    SELECT 
        CONSTRAINT_NAME as constraint_name,
        TABLE_NAME as table_name,
        COLUMN_NAME as column_name,
        REFERENCED_TABLE_NAME as foreign_table_name,
        REFERENCED_COLUMN_NAME as foreign_column_name
    FROM information_schema.KEY_COLUMN_USAGE
    WHERE TABLE_SCHEMA = %s 
    AND (TABLE_NAME = %s OR REFERENCED_TABLE_NAME = %s)
    AND REFERENCED_TABLE_NAME IS NOT NULL
    """
    try:
        df = execute_query_df(query, (os.getenv("MYSQL_DATABASE"), table_name, table_name))
        return df.to_dict(orient='records')
    except Exception:
        return []

def get_table_indexes(table_name: str):
    """Get index information for a table."""
    query = """
    SELECT 
        INDEX_NAME as index_name,
        COLUMN_NAME as column_name,
        NON_UNIQUE as non_unique,
        SEQ_IN_INDEX as sequence,
        INDEX_TYPE as index_type
    FROM information_schema.STATISTICS
    WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
    ORDER BY INDEX_NAME, SEQ_IN_INDEX
    """
    try:
        df = execute_query_df(query, (os.getenv("MYSQL_DATABASE"), table_name))
        return df.to_dict(orient='records')
    except Exception:
        return []

def get_sample_data(table_name: str, limit: int = 10):
    """Get sample rows from a table."""
    safe_limit = min(max(1, limit), 100)  # Clamp between 1 and 100
    query = f"SELECT * FROM `{table_name}` LIMIT {safe_limit}"
    try:
        df = execute_query_df(query)
        return df.to_dict(orient='records')
    except Exception:
        return []

def analyze_full_schema():
    """Get comprehensive analysis of entire database schema."""
    tables = get_all_tables_summary()
    result = {
        "database": os.getenv("MYSQL_DATABASE"),
        "total_tables": len(tables),
        "tables": []
    }
    
    for table in tables:
        table_name = table['TABLE_NAME']
        schema = get_table_schema(table_name)
        relationships = get_table_relationships(table_name)
        
        result["tables"].append({
            "name": table_name,
            "row_count": table.get('TABLE_ROWS', 0),
            "columns": len(schema),
            "primary_keys": [col['Field'] for col in schema if col.get('Key') == 'PRI'],
            "foreign_keys": [
                {"column": r['column_name'], "references": f"{r['foreign_table_name']}.{r['foreign_column_name']}"}
                for r in relationships if r['table_name'] == table_name
            ],
            "referenced_by": [
                {"table": r['table_name'], "column": r['column_name']}
                for r in relationships if r['foreign_table_name'] == table_name
            ]
        })
    
    return result
