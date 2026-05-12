"""
Точка запуска Telegram-бота.

Бот работает как отдельный процесс и общается с FastAPI через HTTP.

Запуск:
    python -m src.bot.main
"""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from src.bot.client import ApiClient
from src.bot.handlers import create_peer, start
from src.config import settings

logging.basicConfig(level=logging.INFO, stream=sys.stdout)


async def main() -> None:
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN не задан в .env")
    if not settings.wg_host:
        raise RuntimeError("WG_HOST не задан в .env")

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode="HTML"),
    )

    api_client = ApiClient(base_url=settings.api_url)

    dp = Dispatcher()
    dp.include_router(start.router)
    dp.include_router(create_peer.router)

    # Передаём зависимости в хэндлеры через workflow_data
    await dp.start_polling(
        bot,
        api_client=api_client,
        wg_host=settings.wg_host,
    )


if __name__ == "__main__":
    asyncio.run(main())
