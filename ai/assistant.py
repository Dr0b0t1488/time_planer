"""Легковесный ИИ-ассистент для разбора задач из естественной речи/текста."""

import json
import re
from datetime import datetime, timedelta
from typing import Any

from config import Config


def _fallback_parse(text: str, current_date: str) -> dict[str, Any]:
    """Быстрый локальный парсер (fallback без LLM) на основе регулярных выражений."""
    dt = datetime.strptime(current_date, "%Y-%m-%d")
    lower = text.lower()

    if "послезавтра" in lower:
        dt += timedelta(days=2)
    elif "завтра" in lower:
        dt += timedelta(days=1)

    time_match = re.search(r"\b(\d{1,2})[:.](\d{2})\b", lower)
    if time_match:
        h, m = int(time_match.group(1)), int(time_match.group(2))
        start_time = f"{min(h, 23):02d}:{min(m, 59):02d}"
    else:
        start_time = "16:00"

    start_dt = datetime.strptime(start_time, "%H:%M")
    end_dt = start_dt + timedelta(hours=1)
    end_time = end_dt.strftime("%H:%M")

    category = "personal"
    if any(w in lower for w in ("врач", "стоматолог", "больниц", "поликлиник", "доктор")):
        category = "doctor"
    elif any(w in lower for w in ("домашк", "дз", "урок", "читать", "выучить")):
        category = "homework"
    elif any(w in lower for w in ("секц", "трениров", "зал", "бассейн", "после уч")):
        category = "after_school"

    return {
        "title": text.strip()[:100] or "Новое дело",
        "date": dt.strftime("%Y-%m-%d"),
        "start_time": start_time,
        "end_time": end_time,
        "category": category,
    }


def parse_task_from_text(text: str, current_date: str | None = None) -> dict[str, Any]:
    """
    Извлекает структуру задачи {title, date, start_time, end_time, category} из текста.
    Если настроен Ollama, использует локальную LLM, иначе — быстрый fallback-парсер.
    """
    ref_date = current_date or datetime.now().strftime("%Y-%m-%d")

    if Config.AI_BACKEND == "ollama":
        prompt = (
            f"Сегодня {ref_date}. Извлеки из текста задачу и верни ТОЛЬКО валидный JSON с полями: "
            f"title (строка), date (YYYY-MM-DD), start_time (HH:MM), end_time (HH:MM), "
            f"category (одно из: doctor, after_school, homework, personal). "
            f"Текст: {text}"
        )
        try:
            import httpx

            with httpx.Client(timeout=15.0) as client:
                resp = client.post(
                    f"{Config.OLLAMA_URL}/api/generate",
                    json={"model": Config.OLLAMA_MODEL, "prompt": prompt, "stream": False},
                )
                resp.raise_for_status()
                raw = resp.json().get("response", "")
                json_match = re.search(r"\{.*\}", raw, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group(0))
        except Exception:
            pass

    return _fallback_parse(text, ref_date)


def chat_with_assistant(messages: list[dict[str, str]]) -> str:
    """Отправляет историю диалога локальному Ollama-агенту и возвращает ответ."""
    if Config.AI_BACKEND != "ollama":
        raise RuntimeError("ИИ-чат выключен. Установите AI_BACKEND=ollama в .env.")

    import httpx

    system_message = {
        "role": "system",
        "content": (
            "Ты русскоязычный ИИ-помощник школьного планировщика. "
            "Помогай разбираться с расписанием, домашними заданиями и планами. "
            "Отвечай кратко и не утверждай, что изменил расписание или данные приложения."
        ),
    }
    with httpx.Client(timeout=60.0) as client:
        response = client.post(
            f"{Config.OLLAMA_URL.rstrip('/')}/api/chat",
            json={
                "model": Config.OLLAMA_MODEL,
                "messages": [system_message, *messages[-20:]],
                "think": False,
                "options": {"num_predict": 256},
                "stream": False,
            },
        )
        response.raise_for_status()

    reply = str(response.json().get("message", {}).get("content") or "").strip()
    if not reply:
        raise RuntimeError("ИИ вернул пустой ответ.")
    return reply
