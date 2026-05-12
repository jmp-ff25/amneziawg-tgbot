from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

router = Router()


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    await message.answer(
        "Привет! Это бот для управления AmneziaWG.\n\n"
        "Доступные команды:\n"
        "/create — получить новый VPN-конфиг\n"
    )
