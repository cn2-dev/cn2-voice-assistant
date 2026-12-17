import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator


def get_db_path() -> str:
    """Return the configured SQLite database path."""
    return os.getenv("DB_PATH", "cn2_voice.db")


@contextmanager
def get_connection(db_path: str | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with row_factory enabled."""
    path = db_path or get_db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(db_path: str | None = None) -> None:
    """Create reminders, tasks, and support_tickets tables if they do not exist."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS support_tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                summary TEXT NOT NULL,
                language TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def insert_reminder(text: str, db_path: str | None = None) -> dict[str, Any]:
    init_db(db_path)
    created_at = _utc_now()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO reminders (text, created_at) VALUES (?, ?)",
            (text, created_at),
        )
        return {"id": cur.lastrowid, "text": text, "created_at": created_at}


def fetch_reminders(db_path: str | None = None) -> list[dict[str, Any]]:
    init_db(db_path)
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, text, created_at FROM reminders ORDER BY id DESC LIMIT 20"
        ).fetchall()
        return [dict(row) for row in rows]


def insert_task(text: str, db_path: str | None = None) -> dict[str, Any]:
    init_db(db_path)
    created_at = _utc_now()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO tasks (text, created_at) VALUES (?, ?)",
            (text, created_at),
        )
        return {"id": cur.lastrowid, "text": text, "created_at": created_at}


def insert_support_ticket(
    name: str, summary: str, language: str, db_path: str | None = None
) -> dict[str, Any]:
    init_db(db_path)
    created_at = _utc_now()
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO support_tickets (name, summary, language, created_at) VALUES (?, ?, ?, ?)",
            (name, summary, language, created_at),
        )
        return {
            "id": cur.lastrowid,
            "name": name,
            "summary": summary,
            "language": language,
            "created_at": created_at,
        }
