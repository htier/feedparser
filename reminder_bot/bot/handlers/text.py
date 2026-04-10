"""
Главный хендлер текстовых сообщений.
Определяет: это напоминание, заметка, или что-то неизвестное.
"""

import re

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from loguru import logger

from bot.config import Config
from bot.db.database import get_session
from bot.handlers.reminders import handle_reminder_text
from bot.handlers.notes import handle_note_text
from bot.keyboards.inline import main_menu_keyboard
from bot.services import get_or_create_user, set_user_timezone
from bot.services.parser import is_reminder_command, is_note_command

router = Router()

_UNKNOWN_TEXT = (
    "Не понял 🤔\n\n"
    "Попробуй:\n"
    "• <i>напомни через 10 минут позвонить маме</i>\n"
    "• <i>будильник на 7 утра</i>\n"
    "• <i>заметка: важная информация</i>\n\n"
    "Или нажми <b>❓ Помощь</b> в меню."
)


@router.message(Command("tz"))
async def cmd_set_timezone(message: Message, config: Config) -> None:
    """Команда /tz Europe/Moscow — устанавливает часовой пояс."""
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer(
            "Укажи часовой пояс, например:\n<code>/tz Europe/Moscow</code>",
            parse_mode="HTML",
        )
        return

    tz_name = parts[1].strip()
    try:
        import pytz
        pytz.timezone(tz_name)
    except Exception:
        await message.answer(
            f"Неизвестный часовой пояс: <code>{tz_name}</code>\n\n"
            "Примеры правильных значений:\n"
            "• Europe/Moscow\n• Asia/Tashkent\n• Asia/Almaty\n• Europe/Kiev",
            parse_mode="HTML",
        )
        return

    async with get_session() as session:
        await get_or_create_user(
            session=session,
            user_id=message.from_user.id,
            first_name=message.from_user.first_name,
            username=message.from_user.username,
            default_tz=config.default_timezone,
        )
        await set_user_timezone(session, message.from_user.id, tz_name)

    await message.answer(
        f"✅ Часовой пояс установлен: <b>{tz_name}</b>",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )


@router.message()
async def handle_text(message: Message, config: Config) -> None:
    """Маршрутизатор текстовых сообщений."""
    if not message.text:
        return

    text = message.text.strip()
    logger.debug(f"User {message.from_user.id} sent: {text!r}")

    if is_reminder_command(text):
        await handle_reminder_text(message, config)
    elif is_note_command(text):
        await handle_note_text(message, config)
    else:
        await message.answer(_UNKNOWN_TEXT, parse_mode="HTML", reply_markup=main_menu_keyboard())
