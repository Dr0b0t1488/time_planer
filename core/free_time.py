"""Алгоритм расчёта свободного времени на день."""

from typing import Any
from config import Config
from database.models import get_events_by_date, get_lessons_by_date


def parse_time_to_minutes(time_str: str) -> int:
    """Переводит время формата 'HH:MM' в количество минут от начала суток."""
    hours, minutes = map(int, time_str.strip().split(":"))
    return hours * 60 + minutes


def minutes_to_time_str(minutes: int) -> str:
    """Переводит количество минут от начала суток в строку 'HH:MM'."""
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"


def _merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Сортирует и объединяет пересекающиеся или смежные занятые интервалы."""
    if not intervals:
        return []
    sorted_intervals = sorted(intervals, key=lambda x: (x[0], x[1]))
    merged: list[tuple[int, int]] = [sorted_intervals[0]]
    for start, end in sorted_intervals[1:]:
        last_start, last_end = merged[-1]
        if start <= last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def calculate_free_slots(
    date: str,
    day_start: str | None = None,
    day_end: str | None = None,
    min_slot_minutes: int | None = None,
    db_path: str | None = None,
) -> list[dict[str, Any]]:
    """
    Вычисляет свободные временные окна на указанную дату.
    Учитывает уроки из МЭШ и личные дела из таблицы events.
    """
    start_bound = parse_time_to_minutes(day_start or Config.DAY_START_TIME)
    end_bound = parse_time_to_minutes(day_end or Config.DAY_END_TIME)
    min_slot = min_slot_minutes if min_slot_minutes is not None else Config.MIN_FREE_SLOT_MINUTES

    lessons = get_lessons_by_date(date, db_path=db_path)
    events = get_events_by_date(date, db_path=db_path)

    busy_intervals: list[tuple[int, int]] = []
    for item in lessons + events:
        s = max(start_bound, parse_time_to_minutes(item["start_time"]))
        e = min(end_bound, parse_time_to_minutes(item["end_time"]))
        if s < e:
            busy_intervals.append((s, e))

    merged_busy = _merge_intervals(busy_intervals)

    free_slots: list[dict[str, Any]] = []
    cursor = start_bound

    for busy_start, busy_end in merged_busy:
        if busy_start - cursor >= min_slot:
            free_slots.append(
                {
                    "start": minutes_to_time_str(cursor),
                    "end": minutes_to_time_str(busy_start),
                    "duration_min": busy_start - cursor,
                }
            )
        cursor = max(cursor, busy_end)

    if end_bound - cursor >= min_slot:
        free_slots.append(
            {
                "start": minutes_to_time_str(cursor),
                "end": minutes_to_time_str(end_bound),
                "duration_min": end_bound - cursor,
            }
        )

    return free_slots


def get_total_free_time_summary(
    date: str,
    db_path: str | None = None,
) -> str:
    """Возвращает человекочитаемую сводку по свободному времени на день."""
    slots = calculate_free_slots(date, db_path=db_path)
    total_min = sum(s["duration_min"] for s in slots)
    hours, mins = divmod(total_min, 60)
    if total_min == 0:
        return "Свободного времени нет"
    parts = []
    if hours:
        parts.append(f"{hours} ч")
    if mins:
        parts.append(f"{mins} мин")
    return f"Свободно: {' '.join(parts)} ({len(slots)} ок.)"
