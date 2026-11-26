"""Telegram-бот для добавления дел текстом и голосовыми сообщениями."""

import asyncio
import logging
from datetime import datetime
from pathlib import Path

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command

from ai.assistant import parse_task_from_text
from ai.stt import transcribe_voice
from config import Config
from core.free_time import calculate_free_slots, get_total_free_time_summary
from database.models import add_event, get_events_by_date, get_lessons_by_date, set_telegram_chat_id

logger = logging.getLogger(__name__)


def build_dispatcher() -> Dispatcher:
    """Создаёт и настраивает Dispatcher со всеми обработчиками бота."""
    dp = Dispatcher()

    @dp.message(Command("start"))
    async def cmd_start(message: types.Message) -> None:
        set_telegram_chat_id(message.chat.id)
        await message.answer(
            "Привет! Я МЭШ-Планировщик.\n"
            "Отправь мне текст или голосовое сообщение (например: «Завтра в 16:30 стоматолог»), "
            "и я добавлю дело в твоё расписание.\n\n"
            "Команды:\n"
            "/today — расписание и дела на сегодня\n"
            "/free — свободные окна на сегодня"
        )

    @dp.message(Command("today"))
    async def cmd_today(message: types.Message) -> None:
        today = datetime.now().strftime("%Y-%m-%d")
        lessons = get_lessons_by_date(today)
        events = get_events_by_date(today)
        summary = get_total_free_time_summary(today)

        lines = [f"<b>План на {today}</b>", summary, ""]
        if lessons:
            lines.append("<b>Уроки (МЭШ):</b>")
            for lesson in lessons:
                lines.append(f"- {lesson['start_time']} - {lesson['end_time']} | {lesson['subject']}")
            lines.append("")
        if events:
            lines.append("<b>Личные дела:</b>")
            for event in events:
                lines.append(
                    f"- {event['start_time']} - {event['end_time']} | {event['title']} [{event['category']}]"
                )
        if not lessons and not events:
            lines.append("На сегодня уроков и дел пока нет.")

        await message.answer("\n".join(lines), parse_mode="HTML")

    @dp.message(Command("free"))
    async def cmd_free(message: types.Message) -> None:
        today = datetime.now().strftime("%Y-%m-%d")
        slots = calculate_free_slots(today)
        if not slots:
            await message.answer("На сегодня свободных окон нет.")
            return
        lines = [f"<b>Свободные окна на {today}:</b>"]
        for slot in slots:
            lines.append(f"- {slot['start']} - {slot['end']} ({slot['duration_min']} мин)")
        await message.answer("\n".join(lines), parse_mode="HTML")

    @dp.message(F.voice)
    async def handle_voice(message: types.Message, bot: Bot) -> None:
        if not message.voice:
            return
        file = await bot.get_file(message.voice.file_id)
        ogg_path = Config.TMP_DIR / f"voice_{message.message_id}.ogg"
        await bot.download_file(file.file_path, destination=ogg_path)

        text = transcribe_voice(str(ogg_path))
        if Path(ogg_path).exists():
            Path(ogg_path).unlink()

        if not text:
            await message.answer(
                "Не удалось распознать голосовое сообщение (проверьте настройку STT_BACKEND в .env)."
            )
            return

        parsed = parse_task_from_text(text)
        add_event(
            title=parsed["title"],
            category=parsed["category"],
            date=parsed["date"],
            start_time=parsed["start_time"],
            end_time=parsed["end_time"],
            source="telegram",
        )
        await message.answer(
            f"Распознано: «{text}»\n"
            f"Добавлено: <b>{parsed['title']}</b>\n"
            f"Дата: {parsed['date']} | Время: {parsed['start_time']} - {parsed['end_time']}",
            parse_mode="HTML",
        )

    @dp.message(F.text)
    async def handle_text(message: types.Message) -> None:
        if not message.text:
            return
        parsed = parse_task_from_text(message.text)
        add_event(
            title=parsed["title"],
            category=parsed["category"],
            date=parsed["date"],
            start_time=parsed["start_time"],
            end_time=parsed["end_time"],
            source="telegram",
        )
        await message.answer(
            f"Добавлено: <b>{parsed['title']}</b>\n"
            f"Дата: {parsed['date']} | Время: {parsed['start_time']} - {parsed['end_time']} [{parsed['category']}]",
            parse_mode="HTML",
        )

    return dp


async def start_bot_polling(token: str | None = None) -> None:
    """Асинхронный запуск polling Telegram-бота."""
    bot_token = token or Config.TELEGRAM_BOT_TOKEN
    if not bot_token:
        raise ValueError("Не задан TELEGRAM_BOT_TOKEN. Укажите его в .env или передайте через --token.")

    bot = Bot(token=bot_token)
    dp = build_dispatcher()
    logger.info("Telegram-бот запущен и ожидает сообщения...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


def run_telegram_bot(token: str | None = None) -> None:
    """Синхронная обёртка для запуска Telegram-бота."""
    asyncio.run(start_bot_polling(token=token))
