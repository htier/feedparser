"""CRUD-операции для напоминаний и заметок."""

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from bot.db.models import Reminder, Note, User


# ── User ─────────────────────────────────────────────────────────────────────

async def get_or_create_user(
    session: AsyncSession,
    user_id: int,
    first_name: str,
    username: Optional[str] = None,
    last_name: Optional[str] = None,
    default_tz: str = "Europe/Moscow",
) -> User:
    result = await session.get(User, user_id)
    if result is None:
        result = User(
            id=user_id,
            first_name=first_name,
            username=username,
            last_name=last_name,
            timezone=default_tz,
        )
        session.add(result)
        await session.commit()
        await session.refresh(result)
    else:
        # Обновим имя/username если изменились
        result.first_name = first_name
        result.username = username
        await session.commit()
    return result


async def set_user_timezone(session: AsyncSession, user_id: int, timezone: str) -> None:
    await session.execute(
        update(User).where(User.id == user_id).values(timezone=timezone)
    )
    await session.commit()


# ── Reminders ─────────────────────────────────────────────────────────────────

async def create_reminder(
    session: AsyncSession,
    user_id: int,
    text: str,
    remind_at: datetime,
    is_recurring: bool = False,
    recur_interval: Optional[str] = None,
) -> Reminder:
    reminder = Reminder(
        user_id=user_id,
        text=text,
        remind_at=remind_at,
        is_recurring=is_recurring,
        recur_interval=recur_interval,
    )
    session.add(reminder)
    await session.commit()
    await session.refresh(reminder)
    return reminder


async def get_pending_reminders(session: AsyncSession) -> list[Reminder]:
    """Возвращает все неотправленные напоминания у которых время пришло."""
    now = datetime.utcnow()
    result = await session.execute(
        select(Reminder)
        .where(Reminder.is_sent == False, Reminder.remind_at <= now)  # noqa: E712
    )
    return list(result.scalars().all())


async def mark_reminder_sent(session: AsyncSession, reminder_id: int) -> None:
    await session.execute(
        update(Reminder)
        .where(Reminder.id == reminder_id)
        .values(is_sent=True)
    )
    await session.commit()


async def reschedule_recurring(session: AsyncSession, reminder: Reminder) -> None:
    """Для повторяющихся напоминаний — сдвигает remind_at на следующий период."""
    if not reminder.is_recurring or not reminder.recur_interval:
        return
    delta_map = {"daily": timedelta(days=1), "weekly": timedelta(weeks=1)}
    delta = delta_map.get(reminder.recur_interval)
    if delta:
        await session.execute(
            update(Reminder)
            .where(Reminder.id == reminder.id)
            .values(remind_at=reminder.remind_at + delta, is_sent=False)
        )
        await session.commit()


async def get_user_reminders(session: AsyncSession, user_id: int) -> list[Reminder]:
    result = await session.execute(
        select(Reminder)
        .where(Reminder.user_id == user_id, Reminder.is_sent == False)  # noqa: E712
        .order_by(Reminder.remind_at)
    )
    return list(result.scalars().all())


async def delete_reminder(session: AsyncSession, reminder_id: int, user_id: int) -> bool:
    result = await session.execute(
        select(Reminder).where(Reminder.id == reminder_id, Reminder.user_id == user_id)
    )
    reminder = result.scalar_one_or_none()
    if reminder:
        await session.delete(reminder)
        await session.commit()
        return True
    return False


# ── Notes ─────────────────────────────────────────────────────────────────────

async def create_note(
    session: AsyncSession,
    user_id: int,
    content: str,
    title: Optional[str] = None,
) -> Note:
    note = Note(user_id=user_id, content=content, title=title)
    session.add(note)
    await session.commit()
    await session.refresh(note)
    return note


async def get_user_notes(session: AsyncSession, user_id: int) -> list[Note]:
    result = await session.execute(
        select(Note)
        .where(Note.user_id == user_id)
        .order_by(Note.created_at.desc())
        .limit(20)
    )
    return list(result.scalars().all())


async def delete_note(session: AsyncSession, note_id: int, user_id: int) -> bool:
    result = await session.execute(
        select(Note).where(Note.id == note_id, Note.user_id == user_id)
    )
    note = result.scalar_one_or_none()
    if note:
        await session.delete(note)
        await session.commit()
        return True
    return False
