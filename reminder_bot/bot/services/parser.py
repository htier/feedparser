"""
Парсер напоминаний на естественном языке (русский + английский).

Примеры команд которые понимает бот:
  - "напомни через 10 минут позвонить маме"
  - "разбуди меня в 7 утра"
  - "напомни завтра в 15:00 встреча"
  - "remind me in 2 hours to drink water"
  - "будильник на 3 ночи"
  - "через час купить хлеб"
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

import dateparser
import pytz


@dataclass
class ParseResult:
    text: str               # Текст напоминания
    remind_at: datetime     # UTC дата/время
    is_recurring: bool = False
    recur_interval: Optional[str] = None


# ── Паттерны для "через X минут/часов" ──────────────────────────────────────

_RELATIVE_PATTERNS = [
    # через 10 минут / through 10 minutes
    (r"через\s+(\d+)\s*мин(?:ут)?(?:у|ы)?", "minutes"),
    (r"через\s+(\d+)\s*час(?:а|ов)?", "hours"),
    (r"через\s+(\d+)\s*(?:д|дн(?:ей|я))", "days"),
    (r"через\s+(\d+)\s*секунд[ыу]?", "seconds"),
    # english
    (r"in\s+(\d+)\s*min(?:utes?)?", "minutes"),
    (r"in\s+(\d+)\s*hours?", "hours"),
    (r"in\s+(\d+)\s*days?", "days"),
    (r"in\s+(\d+)\s*seconds?", "seconds"),
]

# ── Маппинг "утра/дня/вечера/ночи" → период дня ────────────────────────────

_PERIOD_MAP = {
    "утра": "am",
    "дня": "pm",
    "вечера": "pm",
    "ночи": "am",   # 3 ночи == 3:00 AM
    "am": "am",
    "pm": "pm",
}

# Слова, которые надо убрать из текста напоминания
_FILLER_WORDS_RU = re.compile(
    r"^(напомни(ть)?(\s+мне)?|разбуди(\s+меня)?|поставь\s+будильник(\s+на)?|"
    r"буд(и|ильник)(\s+на)?|remind(\s+me)?|wake(\s+me)?(\s+up)?|set\s+alarm(\s+for)?)\s*",
    re.IGNORECASE,
)


def _strip_filler(text: str) -> str:
    return _FILLER_WORDS_RU.sub("", text).strip()


def parse_reminder(raw: str, user_tz: str = "Europe/Moscow") -> Optional[ParseResult]:
    """
    Парсит текст напоминания. Возвращает ParseResult или None если не удалось.
    remind_at всегда в UTC.
    """
    tz = pytz.timezone(user_tz)
    now_local = datetime.now(tz)
    text = raw.strip()

    # 1. Попробуем "через X минут/часов/дней"
    for pattern, unit in _RELATIVE_PATTERNS:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            amount = int(m.group(1))
            delta_map = {
                "seconds": timedelta(seconds=amount),
                "minutes": timedelta(minutes=amount),
                "hours": timedelta(hours=amount),
                "days": timedelta(days=amount),
            }
            remind_at_local = now_local + delta_map[unit]
            remind_at_utc = remind_at_local.astimezone(pytz.utc).replace(tzinfo=None)

            # Убираем временну́ю часть из текста напоминания
            reminder_text = re.sub(pattern, "", text, flags=re.IGNORECASE).strip(" ,.-")
            reminder_text = _strip_filler(reminder_text) or text

            return ParseResult(text=reminder_text, remind_at=remind_at_utc)

    # 2. Попробуем "в HH:MM" или "в X утра/вечера/ночи"
    time_match = re.search(
        r"в\s+(\d{1,2})(?::(\d{2}))?\s*(утра|дня|вечера|ночи)?",
        text, re.IGNORECASE
    )
    if not time_match:
        time_match = re.search(
            r"at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?",
            text, re.IGNORECASE
        )

    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2) or 0)
        period_word = (time_match.group(3) or "").lower()
        period = _PERIOD_MAP.get(period_word)

        # Скорректируем часы по AM/PM
        if period == "pm" and hour < 12:
            hour += 12
        elif period == "am" and hour == 12:
            hour = 0

        # Если "ночи" и час < 12, оставляем как есть (3 ночи == 3:00)
        if period_word == "ночи" and hour >= 12:
            hour -= 12  # на случай "15 ночи" — маловероятно, но защита

        remind_at_local = now_local.replace(hour=hour, minute=minute, second=0, microsecond=0)

        # Если время уже прошло сегодня — ставим на завтра
        if remind_at_local <= now_local:
            remind_at_local += timedelta(days=1)

        # Проверяем: есть ли слово "завтра"
        if re.search(r"завтра|tomorrow", text, re.IGNORECASE):
            remind_at_local += timedelta(days=1)

        remind_at_utc = remind_at_local.astimezone(pytz.utc).replace(tzinfo=None)
        reminder_text = re.sub(
            r"(в\s+\d{1,2}(?::\d{2})?\s*(?:утра|дня|вечера|ночи)?|"
            r"at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?|завтра|tomorrow)",
            "", text, flags=re.IGNORECASE
        ).strip(" ,.-")
        reminder_text = _strip_filler(reminder_text) or text

        return ParseResult(text=reminder_text, remind_at=remind_at_utc)

    # 3. Fallback — используем dateparser для сложных фраз
    settings = {
        "PREFER_DATES_FROM": "future",
        "RETURN_AS_TIMEZONE_AWARE": True,
        "TIMEZONE": user_tz,
        "TO_TIMEZONE": "UTC",
        "PREFER_DAY_OF_MONTH": "first",
    }
    parsed_dt = dateparser.parse(text, languages=["ru", "en"], settings=settings)
    if parsed_dt:
        remind_at_utc = parsed_dt.replace(tzinfo=None)
        reminder_text = _strip_filler(text) or text
        return ParseResult(text=reminder_text, remind_at=remind_at_utc)

    return None


def is_reminder_command(text: str) -> bool:
    """Определяет, является ли сообщение командой напоминания."""
    keywords = [
        r"напомни",
        r"напоминани",
        r"разбуди",
        r"будильник",
        r"буди",
        r"через\s+\d",
        r"remind",
        r"alarm",
        r"wake",
        r"in\s+\d+\s*min",
        r"in\s+\d+\s*hour",
    ]
    pattern = "|".join(keywords)
    return bool(re.search(pattern, text, re.IGNORECASE))


def is_note_command(text: str) -> bool:
    """Определяет, является ли сообщение командой сохранения заметки."""
    keywords = [r"заметк", r"запомни", r"сохрани", r"note", r"save", r"remember"]
    pattern = "|".join(keywords)
    return bool(re.search(pattern, text, re.IGNORECASE))


def extract_note_content(text: str) -> str:
    """Убирает команду и возвращает чистое содержимое заметки."""
    clean = re.sub(
        r"^(заметк[аи]?:?|запомни|сохрани|note:?|save:?|remember:?)\s*",
        "", text, flags=re.IGNORECASE
    ).strip()
    return clean or text
