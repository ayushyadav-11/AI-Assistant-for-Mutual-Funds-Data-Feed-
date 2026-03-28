import mysql.connector
import os
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", "root"),
        database=os.getenv("MYSQL_DATABASE", "fundzpark_uat")
    )

query = """
WITH RankedAMCs AS (
    SELECT 
        m.amc,
        a.aumdate,
        CAST(a.totalaum AS DECIMAL(20,2)) as aum_value,
        RANK() OVER (PARTITION BY a.aumdate ORDER BY CAST(a.totalaum AS DECIMAL(20,2)) DESC) as rnk
    FROM amc_master m
    JOIN amc_aum a ON m.amc_code = a.amc_code
)
SELECT * FROM RankedAMCs LIMIT 5;
"""

print(f"Executing Query:\n{query}")

try:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(query)
    results = cursor.fetchall()
    print("Success!")
    for row in results:
        print(row)
except mysql.connector.Error as err:
    print(f"FAILED: {err}")
finally:
    if 'conn' in locals() and conn.is_connected():
        cursor.close()
        conn.close()
