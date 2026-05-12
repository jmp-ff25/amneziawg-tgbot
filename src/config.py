"""
Конфигурация приложения.

Все параметры читаются из переменных окружения или .env файла.
Модуль импортируется один раз — при старте процесса.
"""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Telegram Bot
    bot_token: str | None = None

    # WireGuard
    wg_host: str | None = None          # публичный IP сервера (не из wg show)

    # API (используется ботом для HTTP-вызовов)
    api_url: str = "http://localhost:8000"

    # wg-manager (внутренний микросервис)
    wg_manager_url: str | None = None
    wg_manager_secret: str | None = None

    # PostgreSQL (если не задан — используется InMemoryPeerRepository)
    database_url: str | None = None

    # Redis / Celery broker
    redis_url: str = "redis://localhost:6379/0"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
    )


settings = Settings()
