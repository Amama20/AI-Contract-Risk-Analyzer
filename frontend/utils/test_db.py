import sys
from pathlib import Path

# 👉 Add project ROOT to Python path (IMPORTANT FIX)
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

from backend.app.core.config import settings
import sqlite3

# ----------------------------
# Connect to SQLite database
# ----------------------------
def get_db_connection():
    db_path = settings.DATABASE_URL.replace("sqlite:///", "")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


# ----------------------------
# Test DB
# ----------------------------
conn = get_db_connection()
cursor = conn.cursor()

# List all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()

print("Tables in database:")
for t in tables:
    print("-", t[0])

conn.close()