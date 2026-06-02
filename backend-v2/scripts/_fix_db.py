import psycopg2
conn = psycopg2.connect("host=localhost port=5432 dbname=pacs_db user=pacs_user password=pacs_pass")
cur = conn.cursor()
try:
    cur.execute("ALTER TABLE users ADD COLUMN must_change_password BOOLEAN DEFAULT FALSE")
    conn.commit()
    print("OK: Added must_change_password column")
except Exception as e:
    conn.rollback()
    print(f"Skip: {e}")
cur.close()
conn.close()
