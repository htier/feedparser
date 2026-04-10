from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from sqlalchemy import select

from bot.database import async_session, User

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    # Регистрируем пользователя если его нет
    async with async_session() as session:
        user = await session.get(User, message.from_user.id)
        if not user:
            user = User(
                id=message.from_user.id,
                username=message.from_user.username,
                full_name=message.from_user.full_name,
            )
            session.add(user)
            await session.commit()

    await message.answer(
        f"👋 Привет, *{message.from_user.first_name}*!\n\n"
        "Я — умный бот-напоминалка. Просто напиши мне что и когда нужно сделать:\n\n"
        "⏰ *Напоминания:*\n"
        "• `через 10 минут позвонить маме`\n"
        "• `через 2 часа выпить воду`\n"
        "• `в 15:30 встреча с командой`\n"
        "• `в 3 ночи таблетки`\n"
        "• `завтра в 9 утра зарядка`\n\n"
        "📝 *Заметки:*\n"
        "• `заметка: купить молоко, хлеб, яйца`\n"
        "• `сохрани: пароль от wifi — 12345678`\n\n"
        "📋 *Команды:*\n"
        "/reminders — мои напоминания\n"
        "/notes — мои заметки\n"
        "/help — помощь\n\n"
        "Просто пиши обычным текстом — я всё пойму! 🤖",
        parse_mode="Markdown",
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "📖 *Как использовать бота:*\n\n"
        "*Напоминания — примеры:*\n"
        "• `через 30 минут проверить духовку`\n"
        "• `через час позвонить врачу`\n"
        "• `в 8 утра выпить кофе`\n"
        "• `в 22:00 спать`\n"
        "• `завтра в 10 встреча`\n\n"
        "*Заметки — примеры:*\n"
        "• `заметка: идеи для проекта`\n"
        "• `запомни: номер карты 1234`\n\n"
        "*Команды:*\n"
        "/reminders — список активных напоминаний\n"
        "/notes — все заметки\n"
        "/timezone — изменить часовой пояс\n\n"
        "_Бот работает 24/7 — напоминания придут даже если ты не в сети!_",
        parse_mode="Markdown",
    )
