"""
Главный файл бота-напоминалки.
Запуск: python -m bot.main
"""
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Message

from bot.config import BOT_TOKEN
from bot.database import init_db
from bot.scheduler import scheduler
from bot.middlewares.throttling import ThrottlingMiddleware
from bot.handlers import start, reminder, notes

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


async def main():
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # Middleware для защиты от спама
    dp.message.middleware(ThrottlingMiddleware())

    # Регистрируем роутеры
    dp.include_router(start.router)
    dp.include_router(reminder.router)
    dp.include_router(notes.router)

    # Умный обработчик любого текста
    @dp.message()
    async def smart_handler(message: Message):
        if not message.text:
            return

        text = message.text.lower()

        # Проверяем заметка или напоминание
        if notes.is_note(message.text):
            await notes.process_note(message)
        elif reminder.is_reminder(message.text):
            success = await reminder.process_reminder(message, bot)
            if not success:
                await message.answer(
                    "🤔 Не понял время. Попробуй так:\n\n"
                    "• `через 30 минут позвонить`\n"
                    "• `в 15:00 встреча`\n"
                    "• `завтра в 9 утра зарядка`",
                    parse_mode="Markdown",
                )
        else:
            await message.answer(
                "👋 Я бот-напоминалка!\n\n"
                "Напиши например:\n"
                "• _через 10 минут проверить суп_\n"
                "• _в 8 утра подъём_\n"
                "• _заметка: купить хлеб_\n\n"
                "Или /help для полной справки.",
                parse_mode="Markdown",
            )

    # Инициализируем базу данных
    logger.info("Подключение к базе данных...")
    await init_db()
    logger.info("База данных готова")

    # Запускаем планировщик
    scheduler.start()
    logger.info("Планировщик запущен")

    # Запускаем бота
    logger.info("Бот запускается...")
    try:
        await dp.start_polling(bot, allowed_updates=["message", "callback_query"])
    finally:
        scheduler.shutdown()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
