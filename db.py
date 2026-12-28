#!/usr/bin/env python3
"""Shared SQLite data layer for the Daily Checklist app."""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "checklist.db"


def today_key() -> str:
    return date.today().isoformat()


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL UNIQUE,
            position    INTEGER NOT NULL DEFAULT 0,
            active      INTEGER NOT NULL DEFAULT 1,
            created_at  TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS daily_results (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            day         TEXT NOT NULL,
            task_id     INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
            done        INTEGER NOT NULL DEFAULT 0,
            notes       TEXT NOT NULL DEFAULT '',
            UNIQUE(day, task_id)
        );

        CREATE TABLE IF NOT EXISTS settings (
            key         TEXT PRIMARY KEY,
            value       TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_results_day ON daily_results(day);
        """
    )
    conn.commit()


def get_setting(conn, key: str, default=None):
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(conn, key: str, value) -> None:
    conn.execute(
        """
        INSERT INTO settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (key, str(value)),
    )
    conn.commit()


def add_task(conn: sqlite3.Connection, name: str) -> bool:
    name = name.strip()
    if not name:
        return False
    if conn.execute("SELECT 1 FROM tasks WHERE name = ?", (name,)).fetchone():
        return False
    pos = conn.execute(
        "SELECT COALESCE(MAX(position), 0) + 1 AS p FROM tasks"
    ).fetchone()["p"]
    conn.execute("INSERT INTO tasks (name, position) VALUES (?, ?)", (name, pos))
    conn.commit()
    return True


def add_or_restore_task(conn: sqlite3.Connection, name: str) -> bool:
    """Add a new task, or reactivate a previously deleted one with the same name."""
    name = name.strip()
    if not name:
        return False
    row = conn.execute("SELECT id, active FROM tasks WHERE name = ?", (name,)).fetchone()
    if row:
        if row["active"]:
            return False
        conn.execute("UPDATE tasks SET active = 1 WHERE id = ?", (row["id"],))
        conn.commit()
        return True
    return add_task(conn, name)


def ensure_today_rows(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO daily_results (day, task_id)
        SELECT ?, id FROM tasks WHERE active = 1
        """,
        (today_key(),),
    )
    conn.commit()


def get_today(conn: sqlite3.Connection):
    return conn.execute(
        """
        SELECT t.id AS task_id, t.name,
               COALESCE(r.done, 0) AS done,
               COALESCE(r.notes, '') AS notes
        FROM tasks t
        LEFT JOIN daily_results r
               ON r.task_id = t.id AND r.day = ?
        WHERE t.active = 1
        ORDER BY t.position, t.id
        """,
        (today_key(),),
    ).fetchall()


def set_done_task(conn: sqlite3.Connection, task_id: int, value: int) -> None:
    conn.execute(
        """
        INSERT INTO daily_results (day, task_id, done)
        VALUES (?, ?, ?)
        ON CONFLICT(day, task_id) DO UPDATE SET done = excluded.done
        """,
        (today_key(), task_id, value),
    )
    conn.commit()


def set_done_by_index(conn: sqlite3.Connection, index: int, value: int) -> bool:
    """CLI helper: set done by 1-based position in today's list."""
    rows = get_today(conn)
    if index < 1 or index > len(rows):
        return False
    set_done_task(conn, rows[index - 1]["task_id"], value)
    return True


def get_streak(conn: sqlite3.Connection, task_id: int) -> int:
    rows = conn.execute(
        "SELECT day FROM daily_results WHERE task_id = ? AND done = 1", (task_id,)
    ).fetchall()
    done_days = {r["day"] for r in rows}
    if not done_days:
        return 0

    today = date.today()
    if today.isoformat() in done_days:
        cursor = today
    else:
        yesterday = today - timedelta(days=1)
        if yesterday.isoformat() in done_days:
            cursor = yesterday
        else:
            return 0

    streak = 0
    while cursor.isoformat() in done_days:
        streak += 1
        cursor -= timedelta(days=1)
    return streak