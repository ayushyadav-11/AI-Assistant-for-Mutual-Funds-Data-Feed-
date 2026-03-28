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

print("CHECKING NAV/RETURN DATA AVAILABILITY")
print("="*80)

# Check what return/NAV data we actually have
cursor.execute("SHOW TABLES")
all_tables = [t[0] for t in cursor.fetchall()]

nav_related = [t for t in all_tables if 'nav' in t.lower() or 'return' in t.lower() or 'performance' in t.lower()]

print("\nReturn/NAV Related Tables:")
for table in nav_related:
    try:
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        count = cursor.fetchone()[0]
        print(f"\n{table} ({count:,} rows):")
        
        cursor.execute(f"DESCRIBE {table}")
        cols = cursor.fetchall()
        for c in cols[:10]:  # First 10 columns
            print(f"  {c[0]:30} {c[1]:20}")
    except Exception as e:
        print(f"  Error: {e}")

cursor.close()
conn.close()
