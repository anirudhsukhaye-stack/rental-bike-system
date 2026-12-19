import sqlite3
conn = sqlite3.connect('database.db')
cursor = conn.cursor()
cursor.execute('SELECT image_url FROM bikes LIMIT 10')
for row in cursor.fetchall():
    print(row[0])
