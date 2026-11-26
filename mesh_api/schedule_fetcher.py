"""Клиент для выгрузки расписания из официального API МЭШ (school.mos.ru).

Реальная структура ответа API /api/family/web/v1/schedule:
    GET ?date=YYYY-MM-DD&student_id=...
  -> {"date": "...", "activities": [
        {"type": "LESSON"|"BREAK"|...,
         "begin_time": "HH:MM", "end_time": "HH:MM",
         "room_number": "...", "room_name": "...",
         "lesson": {"subject_name": "...", "teacher": {"last_name": ..., "first_name": ...},
                    "homework": ["текст", ...]}
        }, ...
      ]}
Один запрос = один день.
"""

import logging
import os
from datetime import datetime, timedelta
from typing import Any

from database.models import get_user_session, save_mesh_session, upsert_lessons


class MeshAuthExpiredError(Exception):
    """Токен МЭШ недействителен или истёк (HTTP 401/403)."""


MESH_PROFILE_URL = "https://school.mos.ru/api/family/web/v1/profile"
MESH_SCHEDULE_URL = "https://school.mos.ru/api/family/web/v1/schedule"

logger = logging.getLogger(__name__)

_BASE_HEADERS = {
    "Accept": "application/json",
    "X-Mes-Subsystem": "familyweb",
    "User-Agent": "Mozilla/5.0",
}


def _make_client():
    """Создаёт httpx.Client, очищая proxy-переменные окружения (могут вызывать SOCKS-ошибку)."""
    import httpx
    for key in ["http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "all_proxy"]:
        os.environ.pop(key, None)
    return httpx.Client(timeout=15.0, follow_redirects=True)


def _auth_headers(token: str, profile_id: str = "") -> dict[str, str]:
    h = {**_BASE_HEADERS, "Authorization": f"Bearer {token}"}
    if profile_id:
        h["Profile-Id"] = profile_id
    return h


def fetch_student_profile(auth_token: str) -> tuple[str, str, str]:
    """
    Возвращает (student_id, full_name, profile_id).
    Использует /api/family/web/v1/profile.
    """
    with _make_client() as c:
        r = c.get(MESH_PROFILE_URL, headers=_auth_headers(auth_token))

    if r.status_code in (401, 403):
        raise MeshAuthExpiredError("Сессия МЭШ истекла. Требуется повторный вход.")
    r.raise_for_status()

    data = r.json()
    profile = data.get("profile") or {}
    profile_id = str(profile.get("id") or "")

    children = data.get("children") or []
    if children:
        child = children[0]
        student_id = str(child.get("id") or "")
        full_name = " ".join(
            filter(None, [child.get("last_name"), child.get("first_name"), child.get("middle_name")])
        )
        return student_id, full_name, profile_id

    # Запасной вариант — сам профиль
    student_id = profile_id
    full_name = " ".join(filter(None, [profile.get("last_name"), profile.get("first_name")]))
    return student_id, full_name, profile_id


def _parse_day_response(data: dict[str, Any]) -> list[dict[str, Any]]:
    """
    Парсит ответ для одного дня.
    data = {"date": "YYYY-MM-DD", "activities": [...]}
    """
    day_date = str(data.get("date") or "")[:10]
    activities = data.get("activities") or []
    lessons: list[dict[str, Any]] = []

    for activity in activities:
        if activity.get("type") != "LESSON":
            continue

        begin = str(activity.get("begin_time") or "")[:5]
        end = str(activity.get("end_time") or "")[:5]
        if not begin or not end:
            # Запасной вариант — unix timestamps
            b_utc = activity.get("begin_utc")
            e_utc = activity.get("end_utc")
            if b_utc:
                begin = datetime.fromtimestamp(float(b_utc)).strftime("%H:%M")
            if e_utc:
                end = datetime.fromtimestamp(float(e_utc)).strftime("%H:%M")

        lesson = activity.get("lesson") or {}
        subject = str(lesson.get("subject_name") or activity.get("info") or "Урок")

        # Учитель может быть словарём или строкой
        teacher_raw = lesson.get("teacher") or {}
        if isinstance(teacher_raw, dict):
            teacher = " ".join(filter(None, [
                teacher_raw.get("last_name"),
                teacher_raw.get("first_name"),
                teacher_raw.get("middle_name"),
            ]))
        else:
            teacher = str(teacher_raw)

        # Домашнее задание — список или строка
        hw_raw = lesson.get("homework") or []
        if isinstance(hw_raw, list):
            homework = "; ".join(str(h) for h in hw_raw if h)
        else:
            homework = str(hw_raw)

        room = str(activity.get("room_number") or activity.get("room_name") or "")
        lesson_id = str(lesson.get("schedule_item_id") or lesson.get("id") or f"{day_date}_{begin}_{subject}")

        lessons.append({
            "mesh_lesson_id": lesson_id,
            "date": day_date,
            "start_time": begin,
            "end_time": end,
            "subject": subject,
            "room": room,
            "teacher": teacher,
            "homework": homework,
        })

    return lessons


def fetch_schedule_for_day(
    date: str,
    auth_token: str,
    student_id: str,
    profile_id: str = "",
) -> list[dict[str, Any]]:
    """Загружает расписание на один конкретный день."""
    with _make_client() as c:
        r = c.get(
            MESH_SCHEDULE_URL,
            headers=_auth_headers(auth_token, profile_id),
            params={"date": date, "student_id": student_id},
        )

    if r.status_code in (401, 403):
        raise MeshAuthExpiredError("Сессия МЭШ истекла. Требуется повторный вход.")
    r.raise_for_status()
    data = r.json()
    response_date = str(data.get("date") or "")[:10]
    if response_date and response_date != date:
        raise ValueError(f"МЭШ вернул расписание на {response_date} вместо {date}.")

    lessons = _parse_day_response(data)
    for lesson in lessons:
        lesson["date"] = date
    return lessons


def _schedule_credentials() -> tuple[str, str, str]:
    session = get_user_session()
    if not session or not session.get("mesh_token"):
        raise MeshAuthExpiredError("Токен МЭШ отсутствует. Необходима авторизация.")

    auth_token = session["mesh_token"]
    student_id = session.get("student_id") or ""
    profile_id = ""

    # Если student_id нет — получаем из профиля
    if not student_id:
        student_id, full_name, profile_id = fetch_student_profile(auth_token)
        if student_id:
            save_mesh_session(token=auth_token, student_id=student_id, full_name=full_name)

    if not student_id:
        raise MeshAuthExpiredError("Не удалось получить student_id. Попробуйте заново войти в МЭШ.")

    return auth_token, student_id, profile_id


def sync_schedule_for_day(target_date: str) -> int:
    """Загружает и сохраняет расписание на одну указанную дату."""
    auth_token, student_id, profile_id = _schedule_credentials()
    lessons = fetch_schedule_for_day(target_date, auth_token, student_id, profile_id)
    return upsert_lessons(lessons)


def sync_week_schedule(target_date: str | None = None) -> int:
    """
    Синхронизирует расписание на неделю (Пн–Вс), содержащую target_date.
    Загружает каждый день отдельным запросом (так работает API МЭШ).
    Возвращает количество уроков, сохранённых в БД.
    """
    auth_token, student_id, profile_id = _schedule_credentials()

    dt = datetime.strptime(target_date, "%Y-%m-%d") if target_date else datetime.now()
    monday = dt - timedelta(days=dt.weekday())

    all_lessons: list[dict[str, Any]] = []
    for i in range(7):  # Пн–Вс
        day = (monday + timedelta(days=i)).strftime("%Y-%m-%d")
        try:
            day_lessons = fetch_schedule_for_day(day, auth_token, student_id, profile_id)
            all_lessons.extend(day_lessons)
        except MeshAuthExpiredError:
            raise
        except Exception as exc:
            logger.warning("Не удалось загрузить расписание на %s: %s", day, exc)

    return upsert_lessons(all_lessons)
