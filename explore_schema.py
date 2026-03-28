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

# Explore key tables
tables = ['scheme_master', 'nav', 'amc_aum', 'scheme_return', 'amc_master', 'sip_detail']

for table in tables:
    try:
        print(f"\n{'='*60}")
        print(f"Table: {table}")
        print('='*60)
        cursor.execute(f"DESCRIBE {table}")
        cols = cursor.fetchall()
        for c in cols:
            print(f"  {c[0]:30} {c[1]:20} {c[2]:5}")
    except Exception as e:
        print(f"  Error: {e}")

cursor.close()
conn.close()
