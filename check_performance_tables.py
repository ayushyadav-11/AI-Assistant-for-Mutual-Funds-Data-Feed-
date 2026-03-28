import mysql.connector
from dotenv import load_dotenv
import os

load_dotenv('mysql-agent-app/.env')

conn = mysql.connector.connect(
    host=os.getenv('MYSQL_HOST'),
    user=os.getenv('MYSQL_USER'),
    password=os.getenv('MYSQL_PASSWORD'),
    database=os.getenv('MYSQL_DATABASE')
)

cursor = conn.cursor()

# Check performance return tables structure
print("PERFORMANCE RETURN TABLES")
print("="*80)

for table in ['performance_return_annual', 'performance_return_monthly']:
    try:
        print(f"\n{table}:")
        cursor.execute(f"DESCRIBE {table}")
        cols = cursor.fetchall()
        for c in cols:
            print(f"  {c[0]:30} {c[1]:20}")
        
        # Sample data
        cursor.execute(f"SELECT * FROM {table} LIMIT 2")
        print(f"\nSample data:")
        for row in cursor.fetchall():
            print(f"  {row}")
    except Exception as e:
        print(f"  Error: {e}")

cursor.close()
conn.close()
