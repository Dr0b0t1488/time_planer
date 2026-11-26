"""Тесты базы данных, свободного времени и парсера расписания МЭШ."""

import os
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch

from ai.assistant import parse_task_from_text
from core.free_time import calculate_free_slots, get_total_free_time_summary
from database.db import init_db
from database.models import add_event, get_events_by_date, upsert_lessons
from mesh_api.schedule_fetcher import _parse_day_response, fetch_schedule_for_day, sync_schedule_for_day


class TestCoreAndDB(unittest.TestCase):
    def setUp(self) -> None:
        self.fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(self.fd)
        init_db(self.db_path)

    def tearDown(self) -> None:
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_free_slots_calculation(self) -> None:
        date = "2026-11-26"
        upsert_lessons([
            {"mesh_lesson_id": "l1", "date": date, "start_time": "08:30", "end_time": "09:15",
             "subject": "Математика", "room": "204", "teacher": "Иванова И.И.", "homework": "№12"},
            {"mesh_lesson_id": "l2", "date": date, "start_time": "09:25", "end_time": "10:10",
             "subject": "Физика", "room": "301", "teacher": "Петров П.П.", "homework": ""},
        ], db_path=self.db_path)
        add_event(title="Стоматолог", category="doctor", date=date,
                  start_time="15:00", end_time="16:00", db_path=self.db_path)

        slots = calculate_free_slots(
            date, day_start="08:00", day_end="18:00", min_slot_minutes=15, db_path=self.db_path
        )
        self.assertEqual(len(slots), 3)
        self.assertEqual(slots[0]["start"], "08:00")
        self.assertEqual(slots[1]["start"], "10:10")
        self.assertEqual(slots[2]["start"], "16:00")
        events = get_events_by_date(date, db_path=self.db_path)
        self.assertEqual(events[0]["title"], "Стоматолог")
        self.assertIn("Свободно:", get_total_free_time_summary(date, db_path=self.db_path))

    def test_parse_task_from_text_fallback(self) -> None:
        parsed = parse_task_from_text("Завтра в 16:30 запись к стоматологу", current_date="2026-11-26")
        self.assertEqual(parsed["date"], "2026-11-27")
        self.assertEqual(parsed["start_time"], "16:30")
        self.assertEqual(parsed["category"], "doctor")

    @patch("mesh_api.schedule_fetcher.upsert_lessons", return_value=2)
    @patch("mesh_api.schedule_fetcher.fetch_schedule_for_day", return_value=[{}, {}])
    @patch("mesh_api.schedule_fetcher.get_user_session", return_value={"mesh_token": "token", "student_id": "student"})
    def test_sync_schedule_for_selected_day(self, get_session, fetch_day, save_lessons) -> None:
        count = sync_schedule_for_day("2026-11-27")
        self.assertEqual(count, 2)
        fetch_day.assert_called_once_with("2026-11-27", "token", "student", "")
        save_lessons.assert_called_once_with([{}, {}])

    @patch("mesh_api.schedule_fetcher._make_client")
    def test_fetch_schedule_uses_date_query_parameter(self, make_client) -> None:
        response = Mock()
        response.status_code = 200
        response.json.return_value = {"date": "2026-11-27", "activities": []}
        client = MagicMock()
        client.__enter__.return_value = client
        client.get.return_value = response
        make_client.return_value = client

        lessons = fetch_schedule_for_day("2026-11-27", "token", "student")

        self.assertEqual(lessons, [])
        self.assertEqual(client.get.call_args.kwargs["params"], {"date": "2026-11-27", "student_id": "student"})

    def test_parse_day_response_real_format(self) -> None:
        """Тест нового формата API МЭШ: один объект {date, activities:[{type, begin_time, lesson:{...}}]}"""
        payload = {
            "date": "2026-11-26",
            "activities": [
                {
                    "type": "LESSON",
                    "begin_time": "08:30",
                    "end_time": "09:10",
                    "room_number": "215",
                    "room_name": "Каб. 215",
                    "lesson": {
                        "schedule_item_id": 12345,
                        "subject_name": "История",
                        "teacher": {"last_name": "Матюхов", "first_name": "Владимир", "middle_name": "Владимирович"},
                        "homework": ["Параграф 12", "Вопросы 1-5"],
                    },
                },
                {
                    "type": "BREAK",
                    "begin_time": "09:10",
                    "end_time": "09:30",
                },
            ]
        }
        lessons = _parse_day_response(payload)
        self.assertEqual(len(lessons), 1)  # BREAK отфильтрован
        self.assertEqual(lessons[0]["mesh_lesson_id"], "12345")
        self.assertEqual(lessons[0]["subject"], "История")
        self.assertEqual(lessons[0]["start_time"], "08:30")
        self.assertEqual(lessons[0]["room"], "215")
        self.assertEqual(lessons[0]["teacher"], "Матюхов Владимир Владимирович")
        self.assertEqual(lessons[0]["homework"], "Параграф 12; Вопросы 1-5")


if __name__ == "__main__":
    unittest.main()
