"""Конфигурация бота. Загружает настройки из переменных окружения / .env."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _get_int_list(name: str) -> list[int]:
    """Разбирает список целых чисел из env, например ADMIN_IDS=123,456."""
    raw = os.getenv(name, "").strip()
    if not raw:
        return []
    result: list[int] = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            result.append(int(part))
    return result


@dataclass(frozen=True)
class Settings:
    # Telegram
    bot_token: str = os.getenv("BOT_TOKEN", "")

    # AI-провайдер (OpenAI-совместимый)
    ai_api_key: str = (
        os.getenv("AI_API_KEY", "").strip()
        or os.getenv("OPENAI_API_KEY", "").strip()
    )
    ai_base_url: str = os.getenv("AI_BASE_URL", "https://api.openai.com/v1").strip()
    ai_model: str = os.getenv("AI_MODEL", os.getenv("OPENAI_MODEL", "gpt-4o-mini")).strip()
    whisper_model: str = os.getenv("WHISPER_MODEL", os.getenv("OPENAI_WHISPER_MODEL", "whisper-1")).strip()

    # Прочее
    database_path: str = os.getenv("DATABASE_PATH", "foodbot.db")
    language: str = os.getenv("LANGUAGE", "ru")
    demo_mode: bool = os.getenv("DEMO_MODE", "0") == "1"
    admin_ids: tuple[int, ...] = tuple(_get_int_list("ADMIN_IDS"))

    @property
    def ai_available(self) -> bool:
        """True, если можно делать реальные запросы к AI-провайдеру."""
        return bool(self.ai_api_key) and not self.demo_mode

    @property
    def provider_label(self) -> str:
        """Короткое название провайдера для логов."""
        return self.ai_base_url.rstrip("/").split("//")[-1].split("/")[0]


settings = Settings()
