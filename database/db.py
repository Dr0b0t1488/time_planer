"""Инициализация и подключение к базе данных SQLite."""

import sqlite3
from contextlib import contextmanager
from typing import Generator

from config import Config


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Возвращает подключение к SQLite с включёнными внешними ключами и Row-фабрикой."""
    path = db_path or Config.DB_PATH
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def db_session(db_path: str | None = None) -> Generator[sqlite3.Connection, None, None]:
    """Контекстный менеджер для безопасного выполнения транзакций."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | None = None) -> None:
    """Создаёт все необходимые таблицы, если они ещё не существуют."""
    with db_session(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                mesh_token TEXT,
                student_id TEXT,
                full_name TEXT,
                telegram_chat_id INTEGER UNIQUE,
                day_start_time TEXT DEFAULT '08:00',
                day_end_time TEXT DEFAULT '22:00',
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS schedule_lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mesh_lesson_id TEXT UNIQUE NOT NULL,
                date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                subject TEXT NOT NULL,
                room TEXT DEFAULT '',
                teacher TEXT DEFAULT '',
                homework TEXT DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_lessons_date ON schedule_lessons(date);

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'personal',
                date TEXT NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                description TEXT DEFAULT '',
                source TEXT DEFAULT 'desktop',
                is_completed INTEGER DEFAULT 0,
                remind_before_min INTEGER DEFAULT 30,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_events_date ON events(date);

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT,
                title TEXT DEFAULT '',
                content TEXT NOT NULL,
                is_pinned INTEGER DEFAULT 0,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_notes_date ON notes(date);
            """
        )
