import sqlite3
from config import DB_PATH


class Memory:

    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.create_table()

    def create_table(self):
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_text TEXT,
            response TEXT
        )
        """)
        self.conn.commit()

    def save(self, user, response):
        self.conn.execute(
            "INSERT INTO memory (user_text, response) VALUES (?, ?)",
            (user, response)
        )
        self.conn.commit()