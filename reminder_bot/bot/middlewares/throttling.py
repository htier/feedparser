"""
Middleware для защиты от спама (rate limiting через Redis).
"""
import time
from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import Message
import redis.asyncio as aioredis

from bot.config import REDIS_URL, THROTTLE_RATE


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(self):
        self.redis = aioredis.from_url(REDIS_URL, decode_responses=True)

    async def __call__(
        self,
        handler: Callable[[Message, Dict[str, Any]], Awaitable[Any]],
        event: Message,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message):
            return await handler(event, data)

        user_id = event.from_user.id
        key = f"throttle:{user_id}"

        last_time = await self.redis.get(key)
        now = time.time()

        if last_time and (now - float(last_time)) < THROTTLE_RATE:
            # Слишком быстро — игнорируем
            return

        await self.redis.set(key, now, ex=10)
        return await handler(event, data)
