"""
External API routes for message sending.

These endpoints are used by Hermes Agent and OpenClaw to push messages.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.database import async_session
from app.models.bot import Bot
from app.services.sender import send as send_message
from sqlalchemy import select

router = APIRouter(prefix="/api")


# ─── Models ──────────────────────────────────────────────────
class SendRequest(BaseModel):
    bot_id: str = Field(..., description="机器人 UUID")
    msg_type: str = Field(default="text", pattern="^(text|markdown)$")
    content: str = Field(..., min_length=1, max_length=10000)
    title: str = Field(default="", max_length=200)


class BotInfo(BaseModel):
    id: str
    name: str
    platform: str


class HealthResponse(BaseModel):
    status: str
    timestamp: str


# ─── Health ──────────────────────────────────────────────────
@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


# ─── List Bots ──────────────────────────────────────────────
@router.get("/bots")
async def list_bots():
    """Return all enabled bots for API consumers."""
    async with async_session() as session:
        result = await session.execute(
            select(Bot).where(Bot.enabled == True).order_by(Bot.name)
        )
        bots = result.scalars().all()
    return {
        "bots": [
            BotInfo(id=b.id, name=b.name, platform=b.platform) for b in bots
        ]
    }


# ─── Send Message ───────────────────────────────────────────
@router.post("/send")
async def send(req: SendRequest):
    """Send a message through the specified bot."""
    result = await send_message(
        bot_id=req.bot_id,
        msg_type=req.msg_type,
        content=req.content,
        title=req.title,
    )

    if result["success"]:
        return {"success": True, "message": "推送成功"}

    status_code = 429 if result.get("status") == "rate_limited" else 400
    raise HTTPException(status_code=status_code, detail=result["message"])
