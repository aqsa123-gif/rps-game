import sqlite3

conn = sqlite3.connect("users.db")
c = conn.cursor()

# Create table if not exists
c.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    high_score INTEGER DEFAULT 0,
    best_streak INTEGER DEFAULT 0
    
)
""")

conn.commit()
conn.close()
print("Database initialized!")
