from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
DATABASE_URL: str = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:password@localhost:5432/reminderbot")
REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
DEFAULT_TIMEZONE: str = os.getenv("DEFAULT_TIMEZONE", "Europe/Moscow")

# Ограничение запросов (антиспам)
THROTTLE_RATE: float = 0.5  # секунд между запросами

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не задан в .env файле!")
