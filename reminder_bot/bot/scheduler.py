"""
Планировщик напоминаний на APScheduler с Redis job store.
"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.redis import RedisJobStore
from apscheduler.executors.asyncio import AsyncIOExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

from bot.config import REDIS_URL

# Парсим redis URL для APScheduler
import re
_redis_match = re.match(r"redis://([^:]+):(\d+)/(\d+)", REDIS_URL)
_redis_host = _redis_match.group(1) if _redis_match else "localhost"
_redis_port = int(_redis_match.group(2)) if _redis_match else 6379
_redis_db = int(_redis_match.group(3)) if _redis_match else 1  # DB 1 для APScheduler

jobstores = {
    "default": RedisJobStore(host=_redis_host, port=_redis_port, db=_redis_db)
}
executors = {"default": AsyncIOExecutor()}

scheduler = AsyncIOScheduler(jobstores=jobstores, executors=executors)


async def send_reminder(bot, user_id: int, reminder_id: int, text: str):
    """Отправляет напоминание пользователю."""
    from sqlalchemy import update
    from bot.database import async_session, Reminder

    try:
        await bot.send_message(
            chat_id=user_id,
            text=f"⏰ *Напоминание:*\n\n{text}",
            parse_mode="Markdown",
        )
        # Помечаем как отправленное
        async with async_session() as session:
            await session.execute(
                update(Reminder).where(Reminder.id == reminder_id).values(is_sent=True)
            )
            await session.commit()
    except Exception as e:
        print(f"Ошибка отправки напоминания {reminder_id}: {e}")


def schedule_reminder(bot, user_id: int, reminder_id: int, text: str, run_at: datetime):
    """Добавляет задачу в планировщик."""
    scheduler.add_job(
        send_reminder,
        trigger="date",
        run_date=run_at,
        args=[bot, user_id, reminder_id, text],
        id=f"reminder_{reminder_id}",
        replace_existing=True,
        misfire_grace_time=300,  # 5 минут — если сервер был выключен
    )


def cancel_reminder(reminder_id: int):
    """Отменяет запланированное напоминание."""
    job_id = f"reminder_{reminder_id}"
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
        return True
    return False
