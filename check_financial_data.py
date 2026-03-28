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

# Check for tables that support financial calculations
patterns = [
    'performance_return%',
    '%nav%', 
    '%sip%',
    '%benchmark%',
    '%category%',
    '%aum%'
]

print("AVAILABLE DATA FOR CALCULATION TOOLS")
print("="*80)

for pattern in patterns:
    cursor.execute(f"SHOW TABLES LIKE '{pattern}'")
    tables = cursor.fetchall()
    if tables:
        print(f"\n{pattern}:")
        for t in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {t[0]}")
            count = cursor.fetchone()[0]
            print(f"  - {t[0]:40} ({count:,} rows)")

cursor.close()
conn.close()
