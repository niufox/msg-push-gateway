"""
Unified message sender.

Coordinates: rate limit check → webhook send → log record.
"""

from sqlalchemy import select

from app.database import async_session
from app.models.bot import Bot
from app.models.log import PushLog
from app.services import dingtalk, ratelimit


async def send(bot_id: str, msg_type: str, content: str, title: str = "") -> dict:
    """
    Send message through the specified bot.

    Returns {"success": bool, "message": str, "status": str}
    """
    # Get bot
    async with async_session() as session:
        result = await session.execute(select(Bot).where(Bot.id == bot_id))
        bot = result.scalar_one_or_none()

    if not bot:
        return {"success": False, "message": "机器人不存在", "status": "failed"}

    if not bot.enabled:
        return {"success": False, "message": "机器人已禁用", "status": "failed"}

    # Rate limit check
    allowed = await ratelimit.check(bot_id, bot.rate_limit)
    if not allowed:
        # Record rate limited attempt
        await _record_log(bot, msg_type, content, "rate_limited", error="超过频率限制")
        return {"success": False, "message": f"推送频率超限（每分钟限{bot.rate_limit}次）", "status": "rate_limited"}

    # Record rate limit counter
    await ratelimit.record(bot_id)

    # Send webhook
    result = await dingtalk.send_webhook(
        url=bot.webhook_url,
        secret=bot.secret,
        msg_type=msg_type,
        content=content,
        title=title,
    )

    # Record log
    await _record_log(
        bot, msg_type, content,
        status=result["status"],
        error=result.get("error"),
        response=result.get("response"),
    )

    if result["status"] == "success":
        return {"success": True, "message": "推送成功", "status": "success"}
    else:
        return {"success": False, "message": f"推送失败: {result.get('error', '未知错误')}", "status": "failed"}


async def _record_log(bot: Bot, msg_type: str, content: str, status: str, error: str = None, response: str = None):
    """Save a push log entry."""
    async with async_session() as session:
        log = PushLog(
            bot_id=bot.id,
            platform=bot.platform,
            bot_name=bot.name,
            msg_type=msg_type,
            content_preview=content[:200],
            status=status,
            error=error,
            response=response,
        )
        session.add(log)
        await session.commit()
