import psycopg2
conn = psycopg2.connect('dbname=pacs_db user=pacs_user password=pacs_pass host=localhost')
cur = conn.cursor()
cur.execute('SELECT count(*) FROM diagnostic_reports')
print('Reports:', cur.fetchone()[0])
cur.execute('SELECT count(*) FROM diagnostic_reports WHERE embedding IS NOT NULL')
print('With embedding:', cur.fetchone()[0])
cur.execute("SELECT id, findings FROM diagnostic_reports LIMIT 3")
for row in cur.fetchall():
    print(f"  #{row[0]}: {row[1][:80] if row[1] else 'NULL'}...")
conn.close()
