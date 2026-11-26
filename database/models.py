"""CRUD-операции для работы с таблицами SQLite."""

from typing import Any
from database.db import db_session


def save_mesh_session(
    token: str,
    student_id: str = "",
    full_name: str = "",
    db_path: str | None = None,
) -> None:
    """Сохраняет или обновляет токен авторизации МЭШ для текущего пользователя."""
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO users (id, mesh_token, student_id, full_name, updated_at)
            VALUES (1, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                mesh_token = excluded.mesh_token,
                student_id = CASE WHEN excluded.student_id != '' THEN excluded.student_id ELSE users.student_id END,
                full_name = CASE WHEN excluded.full_name != '' THEN excluded.full_name ELSE users.full_name END,
                updated_at = CURRENT_TIMESTAMP
            """,
            (token, student_id, full_name),
        )


def save_local_profile(
    full_name: str,
    day_start_time: str = "08:00",
    day_end_time: str = "22:00",
    db_path: str | None = None,
) -> None:
    """Сохраняет локальный профиль (без обязательного токена МЭШ) и режим дня."""
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO users (id, mesh_token, student_id, full_name, day_start_time, day_end_time, updated_at)
            VALUES (1, '', '', ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                full_name = CASE WHEN excluded.full_name != '' THEN excluded.full_name ELSE users.full_name END,
                day_start_time = excluded.day_start_time,
                day_end_time = excluded.day_end_time,
                updated_at = CURRENT_TIMESTAMP
            """,
            (full_name.strip(), day_start_time, day_end_time),
        )


def update_user_preferences(
    full_name: str | None = None,
    day_start_time: str | None = None,
    day_end_time: str | None = None,
    telegram_chat_id: int | None = None,
    db_path: str | None = None,
) -> None:
    """Обновляет пользовательские настройки (имя, границы дня, Telegram chat_id)."""
    with db_session(db_path) as conn:
        existing = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
        if not existing:
            conn.execute(
                """
                INSERT INTO users (id, full_name, day_start_time, day_end_time, telegram_chat_id, updated_at)
                VALUES (1, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    (full_name or "").strip(),
                    day_start_time or "08:00",
                    day_end_time or "22:00",
                    telegram_chat_id,
                ),
            )
            return

        new_name = full_name.strip() if full_name is not None else existing["full_name"]
        new_start = day_start_time if day_start_time is not None else existing["day_start_time"]
        new_end = day_end_time if day_end_time is not None else existing["day_end_time"]
        new_tg = telegram_chat_id if telegram_chat_id is not None else existing["telegram_chat_id"]
        conn.execute(
            """
            UPDATE users
            SET full_name = ?, day_start_time = ?, day_end_time = ?, telegram_chat_id = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = 1
            """,
            (new_name, new_start, new_end, new_tg),
        )


def clear_user_session(db_path: str | None = None) -> None:
    """Выход из текущего аккаунта (очищает данные авторизации в users)."""
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM users WHERE id = 1")


def get_user_session(db_path: str | None = None) -> dict[str, Any] | None:
    """Возвращает данные пользователя и токен МЭШ, если они сохранены."""
    with db_session(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = 1").fetchone()
        return dict(row) if row else None


def set_telegram_chat_id(chat_id: int, db_path: str | None = None) -> None:
    """Привязывает Telegram chat_id к пользователю."""
    with db_session(db_path) as conn:
        conn.execute(
            """
            INSERT INTO users (id, telegram_chat_id, updated_at)
            VALUES (1, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                telegram_chat_id = excluded.telegram_chat_id,
                updated_at = CURRENT_TIMESTAMP
            """,
            (chat_id,),
        )


def upsert_lessons(lessons: list[dict[str, Any]], db_path: str | None = None) -> int:
    """Пакетно добавляет или обновляет уроки из МЭШ по mesh_lesson_id."""
    if not lessons:
        return 0
    with db_session(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO schedule_lessons (
                mesh_lesson_id, date, start_time, end_time, subject, room, teacher, homework
            )
            VALUES (
                :mesh_lesson_id, :date, :start_time, :end_time, :subject, :room, :teacher, :homework
            )
            ON CONFLICT(mesh_lesson_id) DO UPDATE SET
                date = excluded.date,
                start_time = excluded.start_time,
                end_time = excluded.end_time,
                subject = excluded.subject,
                room = excluded.room,
                teacher = excluded.teacher,
                homework = excluded.homework
            """,
            lessons,
        )
    return len(lessons)


def get_lessons_by_date(date: str, db_path: str | None = None) -> list[dict[str, Any]]:
    """Возвращает уроки на указанную дату (YYYY-MM-DD), отсортированные по времени начала."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM schedule_lessons WHERE date = ? ORDER BY start_time ASC",
            (date,),
        ).fetchall()
        return [dict(r) for r in rows]


def count_all_lessons(db_path: str | None = None) -> int:
    """Возвращает общее количество уроков, сохранённых в локальной БД."""
    with db_session(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM schedule_lessons").fetchone()
        return int(row["cnt"]) if row else 0


def add_event(
    title: str,
    category: str,
    date: str,
    start_time: str,
    end_time: str,
    description: str = "",
    source: str = "desktop",
    remind_before_min: int = 30,
    db_path: str | None = None,
) -> int:
    """Добавляет личное дело (врач, планы после учёбы и т.д.) и возвращает его ID."""
    with db_session(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO events (
                title, category, date, start_time, end_time, description, source, remind_before_min
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (title, category, date, start_time, end_time, description, source, remind_before_min),
        )
        return int(cursor.lastrowid)


def get_events_by_date(date: str, db_path: str | None = None) -> list[dict[str, Any]]:
    """Возвращает все личные дела на выбранную дату, отсортированные по времени начала."""
    with db_session(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM events WHERE date = ? ORDER BY start_time ASC",
            (date,),
        ).fetchall()
        return [dict(r) for r in rows]


def toggle_event_status(event_id: int, db_path: str | None = None) -> None:
    """Переключает статус выполнения дела (is_completed 0 <-> 1)."""
    with db_session(db_path) as conn:
        conn.execute(
            "UPDATE events SET is_completed = CASE WHEN is_completed = 0 THEN 1 ELSE 0 END WHERE id = ?",
            (event_id,),
        )


def delete_event(event_id: int, db_path: str | None = None) -> None:
    """Удаляет дело по ID."""
    with db_session(db_path) as conn:
        conn.execute("DELETE FROM events WHERE id = ?", (event_id,))


def save_note(
    content: str,
    title: str = "",
    date: str | None = None,
    is_pinned: int = 0,
    note_id: int | None = None,
    db_path: str | None = None,
) -> int:
    """Создаёт новую заметку или обновляет существующую по note_id."""
    with db_session(db_path) as conn:
        if note_id is not None:
            conn.execute(
                """
                UPDATE notes
                SET title = ?, content = ?, date = ?, is_pinned = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (title, content, date, is_pinned, note_id),
            )
            return note_id
        cursor = conn.execute(
            "INSERT INTO notes (date, title, content, is_pinned) VALUES (?, ?, ?, ?)",
            (date, title, content, is_pinned),
        )
        return int(cursor.lastrowid)


def get_notes(date: str | None = None, db_path: str | None = None) -> list[dict[str, Any]]:
    """Возвращает заметки за конкретную дату или общие/закреплённые."""
    with db_session(db_path) as conn:
        if date is not None:
            rows = conn.execute(
                "SELECT * FROM notes WHERE date = ? OR is_pinned = 1 ORDER BY is_pinned DESC, updated_at DESC",
                (date,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM notes ORDER BY is_pinned DESC, updated_at DESC"
            ).fetchall()
        return [dict(r) for r in rows]
