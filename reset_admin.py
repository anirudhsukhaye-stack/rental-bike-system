import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect('c:\\rental\\database.db')
hashed_pw = generate_password_hash('admin123')
conn.execute('UPDATE users SET password_hash = ? WHERE username = "admin"', (hashed_pw,))
conn.commit()
conn.close()
print("Admin password reset to 'admin123'")
