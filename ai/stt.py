"""Локальное распознавание речи (STT) для голосовых сообщений Telegram."""

from config import Config


def transcribe_voice(file_path: str) -> str:
    """
    Распознаёт речь из аудиофайла (.ogg / .wav) и возвращает текст на русском языке.
    Поддерживает faster-whisper или заглушку, если STT не настроен.
    """
    if Config.STT_BACKEND == "faster_whisper":
        try:
            from faster_whisper import WhisperModel

            model = WhisperModel("tiny", device="cpu", compute_type="int8")
            segments, _ = model.transcribe(file_path, language="ru")
            return " ".join(seg.text.strip() for seg in segments).strip()
        except Exception as exc:
            return f"[Ошибка STT: {exc}]"

    return ""
