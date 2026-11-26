"""Отдельная точка входа для запуска Telegram-бота МЭШ-Планировщика."""

import argparse
import logging
import sys

from bot.telegram_bot import run_telegram_bot
from config import Config
from database.db import init_db


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Запуск Telegram-бота МЭШ-Планировщика")
    parser.add_argument(
        "--token",
        type=str,
        default=None,
        help="Токен Telegram-бота (если не указан, берётся TELEGRAM_BOT_TOKEN из .env)",
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    args = parse_args()
    token = args.token or Config.TELEGRAM_BOT_TOKEN
    if not token:
        print(
            "Ошибка: не задан токен Telegram-бота.\n"
            "Укажите TELEGRAM_BOT_TOKEN в файле .env или запустите: python3 run_bot.py --token YOUR_TOKEN",
            file=sys.stderr,
        )
        sys.exit(1)

    init_db()
    try:
        run_telegram_bot(token=token)
    except KeyboardInterrupt:
        print("\nTelegram-бот остановлен.")


if __name__ == "__main__":
    main()
