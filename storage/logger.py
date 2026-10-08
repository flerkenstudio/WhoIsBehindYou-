"""SQLite event logger (thread-safe)."""

import sqlite3
import threading
import time


class Logger:
    def __init__(self, db_path="events.db"):
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.lock = threading.Lock()
        with self.lock:
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    risk INTEGER,
                    message TEXT,
                    evidence_path TEXT,
                    clip_path TEXT
                )
            """)
            self.conn.commit()

    def log(self, risk, message, evidence_path="", clip_path=""):
        with self.lock:
            self.conn.execute(
                "INSERT INTO events (timestamp, risk, message, evidence_path, clip_path) "
                "VALUES (?,?,?,?,?)",
                (time.time(), risk, message, evidence_path, clip_path))
            self.conn.commit()

    def recent(self, limit=20):
        with self.lock:
            cur = self.conn.execute(
                "SELECT timestamp, risk, message, evidence_path, clip_path "
                "FROM events ORDER BY id DESC LIMIT ?", (limit,))
            return cur.fetchall()

    def close(self):
        with self.lock:
            self.conn.close()
