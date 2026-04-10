"""Вспомогательные утилиты."""

from datetime import datetime
import pytz


def format_datetime_local(dt_utc: datetime, user_tz: str) -> str:
    """Форматирует UTC datetime в строку по часовому поясу пользователя."""
    tz = pytz.timezone(user_tz)
    dt_local = pytz.utc.localize(dt_utc).astimezone(tz)
    return dt_local.strftime("%d.%m.%Y %H:%M")


def format_reminders_list(reminders: list, user_tz: str) -> str:
    if not reminders:
        return "У тебя нет активных напоминаний."
    lines = []
    for i, r in enumerate(reminders, 1):
        time_str = format_datetime_local(r.remind_at, user_tz)
        recurring = " (повтор)" if r.is_recurring else ""
        lines.append(f"{i}. <b>{time_str}</b>{recurring}\n   {r.text}")
    return "\n\n".join(lines)


def format_notes_list(notes: list) -> str:
    if not notes:
        return "У тебя нет сохранённых заметок."
    lines = []
    for i, note in enumerate(notes, 1):
        title = note.title or note.content[:40]
        lines.append(f"{i}. {title}")
    return "\n".join(lines)
