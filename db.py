"""
SQLite storage layer, extended with per-user reputation tracking.

Two tables:
- messages: every scored message (now also stores detected language)
- users: one row per chatter, tracking a rolling trust score
"""

import sqlite3

DB_PATH = "chat_data.db"


def init_db(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path, check_same_thread=False)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            author TEXT,
            text TEXT,
            timestamp TEXT,
            toxicity REAL,
            sentiment REAL,
            language TEXT,
            is_spam INTEGER
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            author TEXT PRIMARY KEY,
            message_count INTEGER DEFAULT 0,
            spam_count INTEGER DEFAULT 0,
            total_toxicity REAL DEFAULT 0,
            trust_score REAL DEFAULT 70
        )
    """)

    conn.commit()
    return conn


def insert_message(conn, author, text, timestamp, toxicity, sentiment, language, is_spam):
    conn.execute(
        """INSERT INTO messages (author, text, timestamp, toxicity, sentiment, language, is_spam)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (author, text, timestamp, toxicity, sentiment, language, int(is_spam)),
    )
    conn.commit()
