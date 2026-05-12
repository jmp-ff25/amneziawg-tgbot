from __future__ import annotations

import asyncio

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.bot.client import ApiClient, ApiError

router = Router()

_POLL_INTERVAL = 2.0    # секунды между запросами статуса
_POLL_TIMEOUT = 60.0    # максимальное время ожидания


@router.message(Command("create"))
async def handle_create(message: Message, api_client: ApiClient, wg_host: str) -> None:
    wait_msg = await message.answer("Создаю конфиг, подождите...")

    try:
        task_id = await api_client.enqueue_create_peer(host=wg_host)
    except ApiError as e:
        await wait_msg.delete()
        await message.answer(f"Не удалось поставить задачу в очередь: {e}")
        return

    # Поллинг до получения результата или таймаута
    elapsed = 0.0
    while elapsed < _POLL_TIMEOUT:
        await asyncio.sleep(_POLL_INTERVAL)
        elapsed += _POLL_INTERVAL

        try:
            result = await api_client.get_task_status(task_id)
        except ApiError as e:
            await wait_msg.delete()
            await message.answer(f"Ошибка при проверке статуса: {e}")
            return

        if result.status == "done" and result.peer:
            await wait_msg.delete()
            await message.answer(
                f"Ваш VPN-конфиг готов.\n\n"
                f"IP-адрес: <code>{result.peer.ip}</code>\n"
                f"ID конфига: <code>{result.peer.peer_id}</code>\n\n"
                f"Ссылка для импорта в Amnezia:\n"
                f"<code>{result.peer.vpn_link}</code>",
                parse_mode="HTML",
            )
            return

        if result.status == "failed":
            await wait_msg.delete()
            await message.answer(f"Не удалось создать конфиг: {result.error}")
            return

    await wait_msg.delete()
    await message.answer(
        f"Конфиг создаётся дольше обычного.\n"
        f"Проверь статус позже командой /status {task_id}"
    )
