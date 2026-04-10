"""
Планировщик напоминаний.

Каждые 30 секунд проверяет базу данных на наличие напоминаний,
время которых наступило, и отправляет их пользователям.
"""

import asyncio
from datetime import datetime

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest
from loguru import logger

from bot.db.database import get_session
from bot.db.models import Reminder
from bot.services.reminder_service import (
    get_pending_reminders,
    mark_reminder_sent,
    reschedule_recurring,
)
from bot.keyboards.inline import reminder_sent_keyboard


async def send_reminder(bot: Bot, reminder: Reminder) -> bool:
    """Отправляет одно напоминание пользователю. Возвращает True при успехе."""
    try:
        text = (
            f"⏰ <b>Напоминание!</b>\n\n"
            f"{reminder.text}"
        )
        await bot.send_message(
            chat_id=reminder.user_id,
            text=text,
            parse_mode="HTML",
            reply_markup=reminder_sent_keyboard(reminder.id),
        )
        return True
    except TelegramForbiddenError:
        logger.warning(f"User {reminder.user_id} blocked the bot — skipping reminder {reminder.id}")
        return True  # Всё равно помечаем как отправленное
    except TelegramBadRequest as e:
        logger.error(f"BadRequest sending reminder {reminder.id}: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error sending reminder {reminder.id}: {e}")
        return False


async def check_and_send_reminders(bot: Bot) -> None:
    """Одна итерация проверки: загружаем pending, отправляем, помечаем как sent."""
    async with get_session() as session:
        reminders = await get_pending_reminders(session)
        if not reminders:
            return

        logger.info(f"Found {len(reminders)} pending reminder(s)")
        for reminder in reminders:
            success = await send_reminder(bot, reminder)
            if success:
                if reminder.is_recurring:
                    await reschedule_recurring(session, reminder)
                else:
                    await mark_reminder_sent(session, reminder.id)


async def scheduler_loop(bot: Bot, interval: int = 30) -> None:
    """
    Бесконечный цикл планировщика.
    interval — интервал проверки в секундах (по умолчанию 30).
    """
    logger.info(f"Scheduler started, checking every {interval}s")
    while True:
        try:
            await check_and_send_reminders(bot)
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
        await asyncio.sleep(interval)
