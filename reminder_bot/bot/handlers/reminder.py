from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from sqlalchemy import select, delete
from datetime import datetime
from zoneinfo import ZoneInfo

from bot.database import async_session, Reminder, User
from bot.scheduler import schedule_reminder, cancel_reminder
from bot.utils.time_parser import parse_time, extract_reminder_text

router = Router()

# Ключевые слова для распознавания напоминаний
REMINDER_KEYWORDS = [
    "через", "напомни", "разбуди", "буди", "поставь будильник",
    "в ", "завтра", "сегодня"
]


def is_reminder(text: str) -> bool:
    text_lower = text.lower()
    return any(kw in text_lower for kw in REMINDER_KEYWORDS)


@router.message(Command("reminders"))
async def cmd_reminders(message: Message):
    async with async_session() as session:
        result = await session.execute(
            select(Reminder)
            .where(Reminder.user_id == message.from_user.id, Reminder.is_sent == False)
            .order_by(Reminder.remind_at)
        )
        reminders = result.scalars().all()

    if not reminders:
        await message.answer("📭 У тебя нет активных напоминаний.\n\nНапиши что-то типа: _через 1 час позвонить_", parse_mode="Markdown")
        return

    # Получаем часовой пояс пользователя
    async with async_session() as session:
        user = await session.get(User, message.from_user.id)
        tz = ZoneInfo(user.timezone if user else "Europe/Moscow")

    lines = ["📋 *Твои напоминания:*\n"]
    for r in reminders:
        local_time = r.remind_at.replace(tzinfo=ZoneInfo("UTC")).astimezone(tz)
        time_str = local_time.strftime("%d.%m в %H:%M")
        lines.append(f"⏰ *{time_str}* — {r.text}")

    lines.append("\nЧтобы удалить — нажми кнопку ниже:")

    # Кнопки для удаления
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"❌ {r.remind_at.replace(tzinfo=ZoneInfo('UTC')).astimezone(tz).strftime('%H:%M')} — {r.text[:30]}",
            callback_data=f"del_reminder:{r.id}"
        )]
        for r in reminders
    ])

    await message.answer("\n".join(lines), parse_mode="Markdown", reply_markup=keyboard)


@router.callback_query(F.data.startswith("del_reminder:"))
async def delete_reminder(callback: CallbackQuery):
    reminder_id = int(callback.data.split(":")[1])

    async with async_session() as session:
        reminder = await session.get(Reminder, reminder_id)
        if reminder and reminder.user_id == callback.from_user.id:
            cancel_reminder(reminder_id)
            await session.delete(reminder)
            await session.commit()
            await callback.answer("✅ Напоминание удалено!")
            await callback.message.delete()
        else:
            await callback.answer("❌ Напоминание не найдено")


async def process_reminder(message: Message, bot):
    """Обрабатывает текст как напоминание."""
    text = message.text

    # Получаем часовой пояс пользователя
    async with async_session() as session:
        user = await session.get(User, message.from_user.id)
        user_tz = user.timezone if user else "Europe/Moscow"

    remind_at_local = parse_time(text, user_tz)
    if not remind_at_local:
        return False

    reminder_text = extract_reminder_text(text)
    if not reminder_text:
        reminder_text = "Напоминание"

    # Конвертируем в UTC для хранения
    remind_at_utc = remind_at_local.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)

    # Сохраняем в базу
    async with async_session() as session:
        reminder = Reminder(
            user_id=message.from_user.id,
            text=reminder_text,
            remind_at=remind_at_utc,
        )
        session.add(reminder)
        await session.commit()
        await session.refresh(reminder)

    # Планируем отправку
    schedule_reminder(bot, message.from_user.id, reminder.id, reminder_text, remind_at_local)

    # Красивое отображение времени
    local_display = remind_at_local.strftime("%d.%m.%Y в %H:%M")
    await message.answer(
        f"✅ *Напоминание создано!*\n\n"
        f"📝 _{reminder_text}_\n"
        f"⏰ {local_display}",
        parse_mode="Markdown",
    )
    return True
