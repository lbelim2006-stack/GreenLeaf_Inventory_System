
import sqlite3

conn = sqlite3.connect("data/greenleaf.db")
cursor = conn.cursor()

tables = [
    "users",
    "products",
    "suppliers",
    "sales",
    "sale_items"
]

for table in tables:
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"{table}: {count} records")

conn.close()
