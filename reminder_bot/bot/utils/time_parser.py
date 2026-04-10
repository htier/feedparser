"""
Парсер времени на русском языке.
Понимает фразы типа:
  - "через 10 минут"
  - "через 2 часа"
  - "в 15:30"
  - "в 3 ночи"
  - "в 9 утра"
  - "завтра в 10"
  - "через час"
  - "через полчаса"
"""
import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


def parse_time(text: str, user_tz: str = "Europe/Moscow") -> datetime | None:
    """
    Пытается найти время в тексте. Возвращает datetime (UTC) или None.
    """
    tz = ZoneInfo(user_tz)
    now = datetime.now(tz)
    text_lower = text.lower().strip()

    # --- "через X минут/часов/дней" ---
    match = re.search(
        r"через\s+"
        r"(полчаса|час(?:а|ов)?|\d+)\s*"
        r"(минут[ау]?|час(?:а|ов)?|ден[ьё]|дн(?:я|ей))?",
        text_lower,
    )
    if match:
        amount_str = match.group(1)
        unit = (match.group(2) or "").strip()

        if amount_str == "полчаса":
            return now + timedelta(minutes=30)
        if amount_str in ("час", "часа", "часов") or unit in ("час", "часа", "часов"):
            hours = 1 if amount_str in ("час", "часа", "часов") else int(amount_str)
            return now + timedelta(hours=hours)
        if unit and unit.startswith("мин"):
            return now + timedelta(minutes=int(amount_str))
        if unit and (unit.startswith("ден") or unit.startswith("дн")):
            return now + timedelta(days=int(amount_str))
        # "через 30" без единицы — считаем минуты
        try:
            return now + timedelta(minutes=int(amount_str))
        except ValueError:
            pass

    # --- "в HH:MM" или "в HH" ---
    tomorrow = "завтра" in text_lower

    # Словарные обозначения ночи/утра/дня/вечера
    period_map = {
        "ночи": "night",
        "ночь": "night",
        "утра": "morning",
        "утром": "morning",
        "дня": "afternoon",
        "днём": "afternoon",
        "вечера": "evening",
        "вечером": "evening",
    }
    period = None
    for word, p in period_map.items():
        if word in text_lower:
            period = p
            break

    match = re.search(r"в\s+(\d{1,2})(?::(\d{2}))?", text_lower)
    if match:
        hour = int(match.group(1))
        minute = int(match.group(2)) if match.group(2) else 0

        # Корректируем час по периоду дня
        if period == "night" and hour < 6:
            hour = hour  # 1 ночи = 01:00
        elif period == "morning" and hour < 12:
            hour = hour  # 9 утра = 09:00
        elif period == "afternoon" and hour < 12:
            hour += 12  # 2 дня = 14:00
        elif period == "evening" and hour < 12:
            hour += 12  # 7 вечера = 19:00

        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if tomorrow:
            target += timedelta(days=1)
        elif target <= now:
            target += timedelta(days=1)  # Если время уже прошло — завтра

        return target

    return None


def extract_reminder_text(text: str) -> str:
    """
    Убирает из текста временную часть, оставляет только суть напоминания.
    """
    # Убираем временные фразы
    patterns = [
        r"через\s+(полчаса|час(?:а|ов)?|\d+)\s*(минут[ау]?|час(?:а|ов)?|дн(?:я|ей)|ден[ьё])?",
        r"(завтра\s+)?в\s+\d{1,2}(?::\d{2})?\s*(ночи|утра|дня|вечера|ночь|утром|днём|вечером)?",
        r"^(напомни|напомни мне|поставь будильник|разбуди меня?|буди меня?|сохрани заметку)\s*",
        r"завтра\s+",
    ]
    result = text
    for p in patterns:
        result = re.sub(p, "", result, flags=re.IGNORECASE).strip()

    # Убираем лишние союзы в начале
    result = re.sub(r"^(что|что бы|чтобы|о том что)\s+", "", result, flags=re.IGNORECASE).strip()

    return result if result else text
