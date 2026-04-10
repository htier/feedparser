"""Точка входа бота."""

import asyncio
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from loguru import logger

from bot.config import load_config
from bot.db.database import init_db, create_tables, get_session
from bot.handlers import get_router
from bot.services.scheduler import scheduler_loop


def setup_logging() -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        level="INFO",
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level}</level> | {message}",
        colorize=True,
    )
    logger.add(
        "logs/bot.log",
        level="DEBUG",
        rotation="10 MB",
        retention="7 days",
        compression="zip",
    )


async def main() -> None:
    setup_logging()
    config = load_config()

    if not config.bot_token:
        logger.error("BOT_TOKEN не задан в .env файле!")
        sys.exit(1)

    logger.info("Инициализация базы данных...")
    init_db(config)
    await create_tables()
    logger.info("Таблицы созданы/проверены")

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    dp = Dispatcher()

    # Передаём config в хендлеры через middleware
    dp["config"] = config

    # Регистрируем все роутеры
    dp.include_router(get_router())

    # Запускаем планировщик напоминаний в фоне
    scheduler_task = asyncio.create_task(scheduler_loop(bot, interval=30))

    logger.info("Бот запущен!")

    try:
        await dp.start_polling(bot, skip_updates=True, config=config)
    finally:
        scheduler_task.cancel()
        await bot.session.close()
        logger.info("Бот остановлен")


if __name__ == "__main__":
    asyncio.run(main())
