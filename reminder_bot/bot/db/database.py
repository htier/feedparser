from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import Session
from sqlalchemy import create_engine

from bot.db.models import Base
from bot.config import Config


_async_engine = None
_async_session_factory = None


def init_db(config: Config) -> None:
    global _async_engine, _async_session_factory

    _async_engine = create_async_engine(
        config.database_url,
        echo=False,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
    )
    _async_session_factory = async_sessionmaker(
        _async_engine,
        expire_on_commit=False,
        class_=AsyncSession,
    )


async def create_tables() -> None:
    async with _async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables() -> None:
    async with _async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


def get_session() -> AsyncSession:
    return _async_session_factory()
