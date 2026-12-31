import sqlite3

def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(path):
    conn = connect(path)
    with conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS donations (
            donation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_name TEXT NOT NULL,
            cause TEXT NOT NULL,
            donation_date TEXT NOT NULL,
            amount REAL NOT NULL CHECK (amount > 0))""")
    conn.close()
