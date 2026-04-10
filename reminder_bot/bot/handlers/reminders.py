"""Хендлеры для напоминаний."""

from datetime import datetime, timedelta

import pytz
from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from loguru import logger

from bot.db.database import get_session
from bot.db.models import User
from bot.keyboards.inline import (
    main_menu_keyboard,
    reminders_list_keyboard,
    reminder_sent_keyboard,
    back_keyboard,
)
from bot.services import (
    create_reminder,
    get_user_reminders,
    delete_reminder,
    get_or_create_user,
)
from bot.services.parser import parse_reminder
from bot.utils.helpers import format_datetime_local, format_reminders_list
from bot.config import Config

router = Router()


async def _get_user(session, tg_user, config: Config) -> User:
    return await get_or_create_user(
        session=session,
        user_id=tg_user.id,
        first_name=tg_user.first_name,
        username=tg_user.username,
        default_tz=config.default_timezone,
    )


@router.message(Command("reminders"))
async def cmd_reminders(message: Message, config: Config) -> None:
    async with get_session() as session:
        user = await _get_user(session, message.from_user, config)
        reminders = await get_user_reminders(session, user.id)

    text = "<b>⏰ Твои напоминания:</b>\n\n" + format_reminders_list(reminders, user.timezone)
    kb = reminders_list_keyboard(reminders) if reminders else back_keyboard()
    await message.answer(text, parse_mode="HTML", reply_markup=kb)


@router.callback_query(lambda c: c.data == "my_reminders")
async def cb_my_reminders(callback: CallbackQuery, config: Config) -> None:
    async with get_session() as session:
        user = await _get_user(session, callback.from_user, config)
        reminders = await get_user_reminders(session, user.id)

    text = "<b>⏰ Твои напоминания:</b>\n\n" + format_reminders_list(reminders, user.timezone)
    kb = reminders_list_keyboard(reminders) if reminders else back_keyboard()
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
    await callback.answer()


async def handle_reminder_text(message: Message, config: Config) -> None:
    """Создаёт напоминание из текстового сообщения."""
    async with get_session() as session:
        user = await _get_user(session, message.from_user, config)
        result = parse_reminder(message.text, user_tz=user.timezone)

        if result is None:
            await message.answer(
                "Не смог понять время напоминания. 🤔\n\n"
                "Попробуй так:\n"
                "• <i>напомни через 10 минут позвонить</i>\n"
                "• <i>напомни завтра в 9 утра встреча</i>",
                parse_mode="HTML",
            )
            return

        reminder = await create_reminder(
            session=session,
            user_id=user.id,
            text=result.text,
            remind_at=result.remind_at,
            is_recurring=result.is_recurring,
            recur_interval=result.recur_interval,
        )

    time_str = format_datetime_local(reminder.remind_at, user.timezone)
    await message.answer(
        f"✅ <b>Напоминание установлено!</b>\n\n"
        f"📅 Время: <b>{time_str}</b>\n"
        f"📝 Текст: {reminder.text}",
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(),
    )
    logger.info(f"Reminder {reminder.id} created for user {user.id} at {reminder.remind_at}")


# ── Callback: удалить напоминание ──────────────────────────────────────────────

@router.callback_query(lambda c: c.data and c.data.startswith("del_reminder:"))
async def cb_delete_reminder(callback: CallbackQuery, config: Config) -> None:
    reminder_id = int(callback.data.split(":")[1])
    async with get_session() as session:
        user = await _get_user(session, callback.from_user, config)
        deleted = await delete_reminder(session, reminder_id, user.id)
        reminders = await get_user_reminders(session, user.id)

    if deleted:
        text = "<b>⏰ Твои напоминания:</b>\n\n" + format_reminders_list(reminders, user.timezone)
        kb = reminders_list_keyboard(reminders) if reminders else back_keyboard()
        await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)
        await callback.answer("Удалено!")
    else:
        await callback.answer("Напоминание не найдено", show_alert=True)


# ── Callback: "Готово" под напоминанием ──────────────────────────────────────

@router.callback_query(lambda c: c.data and c.data.startswith("ack:"))
async def cb_ack_reminder(callback: CallbackQuery) -> None:
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer("Отлично!")


# ── Callback: "Отложить на 10 минут" ─────────────────────────────────────────

@router.callback_query(lambda c: c.data and c.data.startswith("snooze:"))
async def cb_snooze_reminder(callback: CallbackQuery, config: Config) -> None:
    reminder_id = int(callback.data.split(":")[1])
    snooze_until = datetime.utcnow() + timedelta(minutes=10)

    async with get_session() as session:
        user = await _get_user(session, callback.from_user, config)
        original_text = callback.message.text or "напоминание"
        # Убираем заголовок "⏰ Напоминание!\n\n"
        clean_text = original_text.replace("⏰ Напоминание!\n\n", "").strip()

        await create_reminder(
            session=session,
            user_id=user.id,
            text=clean_text,
            remind_at=snooze_until,
        )

    time_str = format_datetime_local(snooze_until, user.timezone)
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.answer(f"Отложено до {time_str}!", show_alert=False)
