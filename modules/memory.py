import sqlite3

from config import DB_PATH


class Memory:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.create_table()

    def create_table(self):
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_text TEXT,
            response TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """)
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL UNIQUE,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """)
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            remind_at TEXT NOT NULL,
            delivered INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """)
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS action_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_name TEXT NOT NULL,
            details TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """)
        self.conn.commit()

        columns = self.conn.execute("PRAGMA table_info(memory)").fetchall()
        column_names = {column["name"] for column in columns}
        if "created_at" not in column_names:
            self.conn.execute("ALTER TABLE memory ADD COLUMN created_at TEXT")
            self.conn.execute(
                "UPDATE memory SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL"
            )
            self.conn.commit()

    def save_interaction(self, user, response):
        self.conn.execute(
            "INSERT INTO memory (user_text, response) VALUES (?, ?)",
            (user, response)
        )
        self.conn.commit()

    def remember(self, text):
        fact = text.strip()
        if not fact:
            return False

        self.conn.execute(
            "INSERT OR IGNORE INTO facts (text) VALUES (?)",
            (fact,)
        )
        self.conn.commit()
        return True

    def get_facts(self, limit=10):
        rows = self.conn.execute(
            """
            SELECT text
            FROM facts
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()
        return [row["text"] for row in rows]

    def get_recent_interactions(self, limit=6):
        rows = self.conn.execute(
            """
            SELECT user_text, response
            FROM memory
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()
        return list(reversed(rows))

    def get_interaction_history(self, limit=80):
        rows = self.conn.execute(
            """
            SELECT id, user_text, response, created_at
            FROM memory
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            (limit,)
        ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def add_reminder(self, text, remind_at):
        self.conn.execute(
            "INSERT INTO reminders (text, remind_at) VALUES (?, ?)",
            (text.strip(), remind_at)
        )
        self.conn.commit()

    def get_pending_reminders(self):
        rows = self.conn.execute(
            """
            SELECT id, text, remind_at
            FROM reminders
            WHERE delivered = 0
            ORDER BY remind_at ASC
            """
        ).fetchall()
        return [dict(row) for row in rows]

    def get_due_reminders(self, now_text):
        rows = self.conn.execute(
            """
            SELECT id, text, remind_at
            FROM reminders
            WHERE delivered = 0 AND remind_at <= ?
            ORDER BY remind_at ASC
            """,
            (now_text,)
        ).fetchall()
        return [dict(row) for row in rows]

    def mark_reminder_delivered(self, reminder_id):
        self.conn.execute(
            "UPDATE reminders SET delivered = 1 WHERE id = ?",
            (reminder_id,)
        )
        self.conn.commit()

    def log_action(self, action_name, details=""):
        self.conn.execute(
            "INSERT INTO action_log (action_name, details) VALUES (?, ?)",
            (action_name, details)
        )
        self.conn.commit()