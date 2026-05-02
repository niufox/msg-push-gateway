"""
Admin web UI routes.

Dashboard, bot CRUD, and log viewer.
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import delete, func, select

from app.database import async_session
from app.models.bot import Bot
from app.models.log import PushLog

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


# ─── Dashboard ────────────────────────────────────────────────
@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    async with async_session() as session:
        # Total bots
        total_result = await session.execute(select(func.count(Bot.id)))
        total_bots = total_result.scalar() or 0

        # Today stats
        today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        today_counts = {}
        for s in ["success", "failed", "rate_limited"]:
            q = select(func.count(PushLog.id)).where(
                PushLog.status == s, PushLog.created_at >= today_start
            )
            r = await session.execute(q)
            today_counts[s] = r.scalar() or 0

        # Recent 10 logs
        recent_result = await session.execute(
            select(PushLog).order_by(PushLog.created_at.desc()).limit(10)
        )
        recent_logs = recent_result.scalars().all()

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "total_bots": total_bots,
            "today_success": today_counts.get("success", 0),
            "today_failed": today_counts.get("failed", 0),
            "today_rate_limited": today_counts.get("rate_limited", 0),
            "recent_logs": recent_logs,
        },
    )


# ─── Bot CRUD ─────────────────────────────────────────────────
@router.get("/bots", response_class=HTMLResponse)
async def bot_list(request: Request):
    async with async_session() as session:
        result = await session.execute(select(Bot).order_by(Bot.created_at.desc()))
        bots = result.scalars().all()
    return templates.TemplateResponse("bots.html", {"request": request, "bots": bots})


@router.get("/bots/new", response_class=HTMLResponse)
async def bot_new_form(request: Request):
    return templates.TemplateResponse("bot_form.html", {"request": request, "bot": None})


@router.post("/bots")
async def bot_create(
    request: Request,
    name: str = Form(...),
    platform: str = Form(...),
    webhook_url: str = Form(...),
    secret: str = Form(""),
    rate_limit: int = Form(20),
    enabled: str = Form("0"),
):
    if platform not in ("dingtalk", "zjgdingtalk", "wecom"):
        return templates.TemplateResponse(
            "bot_form.html",
            {"request": request, "bot": None, "error": "无效的平台类型"},
        )

    async with async_session() as session:
        existing = await session.execute(select(Bot).where(Bot.name == name))
        if existing.scalar_one_or_none():
            return templates.TemplateResponse(
                "bot_form.html",
                {"request": request, "bot": None, "error": f"机器人名称「{name}」已存在"},
            )
        bot = Bot(
            name=name,
            platform=platform,
            webhook_url=webhook_url,
            secret=secret,
            rate_limit=rate_limit,
            enabled=(enabled == "1"),
        )
        session.add(bot)
        await session.commit()

    return RedirectResponse(url="/bots", status_code=303)


@router.get("/bots/{bot_id}/edit", response_class=HTMLResponse)
async def bot_edit_form(request: Request, bot_id: str):
    async with async_session() as session:
        result = await session.execute(select(Bot).where(Bot.id == bot_id))
        bot = result.scalar_one_or_none()
    if not bot:
        return HTMLResponse("机器人不存在", status_code=404)
    return templates.TemplateResponse("bot_form.html", {"request": request, "bot": bot})


@router.post("/bots/{bot_id}")
async def bot_update(
    request: Request,
    bot_id: str,
    name: str = Form(...),
    platform: str = Form(...),
    webhook_url: str = Form(...),
    secret: str = Form(""),
    rate_limit: int = Form(20),
    enabled: str = Form("0"),
):
    if platform not in ("dingtalk", "zjgdingtalk", "wecom"):
        return templates.TemplateResponse(
            "bot_form.html",
            {"request": request, "bot": None, "error": "无效的平台类型"},
        )

    async with async_session() as session:
        result = await session.execute(select(Bot).where(Bot.id == bot_id))
        bot = result.scalar_one_or_none()
        if not bot:
            return HTMLResponse("机器人不存在", status_code=404)

        # Check name uniqueness
        dup = await session.execute(select(Bot).where(Bot.name == name, Bot.id != bot_id))
        if dup.scalar_one_or_none():
            return templates.TemplateResponse(
                "bot_form.html",
                {"request": request, "bot": bot, "error": f"机器人名称「{name}」已存在"},
            )

        bot.name = name
        bot.platform = platform
        bot.webhook_url = webhook_url
        bot.secret = secret
        bot.rate_limit = rate_limit
        bot.enabled = (enabled == "1")
        await session.commit()

    return RedirectResponse(url="/bots", status_code=303)


@router.post("/bots/{bot_id}/delete")
async def bot_delete(bot_id: str):
    async with async_session() as session:
        await session.execute(delete(Bot).where(Bot.id == bot_id))
        await session.commit()
    return RedirectResponse(url="/bots", status_code=303)


# ─── Log Viewer ──────────────────────────────────────────────
@router.get("/logs", response_class=HTMLResponse)
async def log_list(
    request: Request,
    page: int = Query(1, ge=1),
    platform: str = Query(""),
    status: str = Query(""),
    date_from: str = Query(""),
    date_to: str = Query(""),
):
    per_page = 20
    async with async_session() as session:
        query = select(PushLog)

        if platform:
            query = query.where(PushLog.platform == platform)
        if status:
            query = query.where(PushLog.status == status)
        if date_from:
            try:
                fd = datetime.strptime(date_from, "%Y-%m-%d").replace(tzinfo=timezone.utc)
                query = query.where(PushLog.created_at >= fd)
            except ValueError:
                pass
        if date_to:
            try:
                td = datetime.strptime(date_to, "%Y-%m-%d").replace(tzinfo=timezone.utc) + timedelta(days=1)
                query = query.where(PushLog.created_at < td)
            except ValueError:
                pass

        # Count total
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await session.execute(count_query)
        total = total_result.scalar() or 0
        total_pages = max(1, (total + per_page - 1) // per_page)

        # Fetch page
        query = query.order_by(PushLog.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
        result = await session.execute(query)
        logs = result.scalars().all()

    return templates.TemplateResponse(
        "logs.html",
        {
            "request": request,
            "logs": logs,
            "current_page": page,
            "total_pages": total_pages,
            "filters": {
                "platform": platform,
                "status": status,
                "date_from": date_from,
                "date_to": date_to,
            },
        },
    )


@router.get("/logs/{log_id}", response_class=HTMLResponse)
async def log_detail(request: Request, log_id: int):
    async with async_session() as session:
        result = await session.execute(select(PushLog).where(PushLog.id == log_id))
        log_entry = result.scalar_one_or_none()
    if not log_entry:
        return HTMLResponse("日志不存在", status_code=404)

    return templates.TemplateResponse("log_detail.html", {"request": request, "log": log_entry})
