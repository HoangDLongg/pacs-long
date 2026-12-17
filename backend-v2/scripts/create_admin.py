"""Create (or reset) an admin account in a fresh database.

Usage (from backend-v2):
    .\\venv\\Scripts\\python.exe scripts\\create_admin.py [username] [password]
Defaults: admin / Admin@123  (change it after first login!)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import bcrypt
import psycopg2

from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASS

username = sys.argv[1] if len(sys.argv) > 1 else "admin"
password = sys.argv[2] if len(sys.argv) > 2 else "Admin@123"
pw_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS)
with conn, conn.cursor() as cur:
    cur.execute(
        """
        INSERT INTO users (username, password_hash, full_name, role, is_active, must_change_password)
        VALUES (%s, %s, %s, 'admin', TRUE, FALSE)
        ON CONFLICT (username) DO UPDATE
            SET password_hash = EXCLUDED.password_hash, role = 'admin', is_active = TRUE
        """,
        (username, pw_hash, "Administrator"),
    )
conn.close()
print(f"Admin account ready: {username}")
