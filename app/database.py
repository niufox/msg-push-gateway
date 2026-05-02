from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.models import bot, log

engine = create_async_engine(f"sqlite+aiosqlite:///{settings.DB_PATH}", echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    """Create all tables if they don't exist."""
    async with engine.begin() as conn:
        from app.models.bot import Bot
        from app.models.log import PushLog
        await conn.run_sync(Bot.metadata.create_all)
        await conn.run_sync(PushLog.metadata.create_all)


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session
