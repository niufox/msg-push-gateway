"""
Sliding window rate limiter.

Tracks message send timestamps per bot_id in SQLite.
Window = 60 seconds, limit = bot.rate_limit.
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text, delete, func, select
from sqlalchemy.orm import Mapped, mapped_column

from app.database import async_session
from app.models.bot import Base

WINDOW_SECONDS = 60


class RateLimitRecord(Base):
    """Store individual send timestamps for each bot."""
    __tablename__ = "rate_limits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bot_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


async def cleanup(bot_id: str, session):
    """Remove entries older than the window."""
    cutoff = datetime.now(timezone.utc).timestamp() - WINDOW_SECONDS
    cutoff_dt = datetime.fromtimestamp(cutoff, tz=timezone.utc)
    await session.execute(
        delete(RateLimitRecord).where(
            RateLimitRecord.bot_id == bot_id,
            RateLimitRecord.timestamp < cutoff_dt
        )
    )
    await session.commit()


async def check(bot_id: str, limit: int) -> bool:
    """Check if sending is allowed for this bot. Returns True if allowed."""
    async with async_session() as session:
        await cleanup(bot_id, session)
        cutoff = datetime.now(timezone.utc).timestamp() - WINDOW_SECONDS
        cutoff_dt = datetime.fromtimestamp(cutoff, tz=timezone.utc)
        result = await session.execute(
            select(func.count(RateLimitRecord.id)).where(
                RateLimitRecord.bot_id == bot_id,
                RateLimitRecord.timestamp > cutoff_dt
            )
        )
        count = result.scalar() or 0
        return count < limit


async def record(bot_id: str):
    """Record a send attempt for this bot."""
    async with async_session() as session:
        entry = RateLimitRecord(bot_id=bot_id)
        session.add(entry)
        await session.commit()
