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

# Find all numeric columns across key tables
numeric_types = ['int', 'decimal', 'float', 'double', 'bigint', 'tinyint']

tables = ['scheme_master', 'amc_aum', 'amc_master', 'sip_detail', 'performance_return_annual', 
          'performance_return_monthly', 'scheme_detail', 'average_scheme_aum', 'portfolio_holding']

print("NUMERIC COLUMNS ANALYSIS")
print("="*80)

for table in tables:
    try:
        cursor.execute(f"DESCRIBE {table}")
        cols = cursor.fetchall()
        numeric_cols = [c for c in cols if any(nt in c[1].lower() for nt in numeric_types)]
        
        if numeric_cols:
            print(f"\n{table}:")
            for c in numeric_cols:
                print(f"  - {c[0]:30} ({c[1]})")
                
    except Exception as e:
        pass  # Skip tables that don't exist

cursor.close()
conn.close()
