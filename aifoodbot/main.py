"""Точка входа Telegram-бота AIFoodBot.

Запуск:
    python main.py
"""

from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

import config
from config import settings
from database import db
from handlers import callbacks, commands, food

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("aifoodbot")


BOT_COMMANDS = [
    {"command": "start", "description": "Запустить бота"},
    {"command": "day", "description": "Дневник на сегодня"},
    {"command": "week", "description": "Статистика за неделю"},
    {"command": "goal", "description": "Цель по калориям"},
    {"command": "bots", "description": "Другие проекты"},
    {"command": "help", "description": "Как пользоваться"},
    {"command": "cancel", "description": "Отменить действие"},
]


async def main() -> None:
    if not settings.bot_token:
        logger.error(
            "BOT_TOKEN не задан! Скопируйте .env.example в .env и вставьте токен "
            "от @BotFather."
        )
        sys.exit(1)

    await db.init()
    logger.info("База данных инициализирована")

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(commands.router)
    dp.include_router(food.router)
    dp.include_router(callbacks.router)

    # Регистрируем меню команд
    from aiogram.types import BotCommand

    await bot.set_my_commands(
        [BotCommand(**cmd) for cmd in BOT_COMMANDS]
    )

    me = await bot.get_me()
    logger.info("Бот @%s запущен", me.username)

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен")
