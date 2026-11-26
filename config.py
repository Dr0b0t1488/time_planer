"""Конфигурация приложения МЭШ-Планировщик."""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent


class Config:
    DB_PATH: str = os.getenv("DB_PATH", str(BASE_DIR / "mesh_planner.db"))
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    DAY_START_TIME: str = os.getenv("DAY_START_TIME", "08:00")
    DAY_END_TIME: str = os.getenv("DAY_END_TIME", "22:00")
    MIN_FREE_SLOT_MINUTES: int = int(os.getenv("MIN_FREE_SLOT_MINUTES", "15"))

    # Настройки ИИ и STT
    AI_BACKEND: str = os.getenv("AI_BACKEND", "none")  # none | ollama | llama_cpp
    OLLAMA_URL: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
    STT_BACKEND: str = os.getenv("STT_BACKEND", "none")  # none | faster_whisper | vosk
    TMP_DIR: Path = BASE_DIR / "tmp"


Config.TMP_DIR.mkdir(exist_ok=True)
