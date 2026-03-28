import mysql.connector
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def create_tables():
    """Create the conversation history tables if they don't exist."""
    try:
        # Get database credentials
        host = os.getenv("DB_HOST", "localhost")
        user = os.getenv("DB_USER", "root")
        password = os.getenv("DB_PASSWORD", "")
        database = os.getenv("DB_NAME", "mutual_fund_db")
        
        print(f"Connecting to MySQL at {host}...")
        
        # Connect to MySQL (no database specified to allow creation)
        conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password
        )
        cursor = conn.cursor()
        
        # Create database if not exists
        print(f"Creating database '{database}' if not exists...")
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database}")
        cursor.execute(f"USE {database}")
        
        # Create conversation_sessions table
        print("Creating table 'conversation_sessions'...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversation_sessions (
                session_id VARCHAR(255) PRIMARY KEY,
                title TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        
        # Create conversation_messages table
        print("Creating table 'conversation_messages'...")
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversation_messages (
                id INT AUTO_INCREMENT PRIMARY KEY,
                session_id VARCHAR(255),
                role ENUM('user', 'assistant') NOT NULL,
                content TEXT,
                sql_query TEXT,
                sql_result LONGTEXT,
                chart_path VARCHAR(255),
                suggested_queries JSON,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (session_id) REFERENCES conversation_sessions(session_id) ON DELETE CASCADE,
                INDEX idx_session_timestamp (session_id, timestamp)
            )
        """)
        
    except mysql.connector.Error as err:
        print(f"Error: {err}")
    finally:
        if 'conn' in locals() and conn.is_connected():
            cursor.close()
            conn.close()
            print("Database connection closed.")

if __name__ == "__main__":
    create_tables()
