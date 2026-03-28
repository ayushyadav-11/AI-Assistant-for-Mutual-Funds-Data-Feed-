
import os
import mysql.connector
from dotenv import load_dotenv
from pathlib import Path
import time

# Load env from parent
env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

print(f"Loaded env from {env_path}")
print(f"Host: {os.getenv('MYSQL_HOST')}")
print(f"Port: {os.getenv('MYSQL_PORT')}")
print(f"User: {os.getenv('MYSQL_USER')}")
print(f"Database: {os.getenv('MYSQL_DATABASE')}")

try:
    print("Connecting (use_pure=True)...")
    conn = mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        port=int(os.getenv("MYSQL_PORT")),
        database=os.getenv("MYSQL_DATABASE"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        connect_timeout=10,
        use_pure=True,
        ssl_disabled=True
    )
    print("Connected successfully!")
    
    cursor = conn.cursor()
    
    print("Executing SELECT 1...")
    start = time.time()
    cursor.execute("SELECT 1")
    res = cursor.fetchone()
    print(f"SELECT 1 result: {res} (took {time.time() - start:.4f}s)")
    
    print("Executing SELECT on amc_master...")
    query = "SELECT count(*) FROM amc_master"
    start = time.time()
    cursor.execute(query)
    rows = cursor.fetchall()
    print(f"Found {len(rows)} tables (took {time.time() - start:.4f}s)")
    for r in rows:
        print(r)
        
    conn.close()
    print("Connection closed.")
    
except Exception as e:
    print(f"FAILED: {e}")
