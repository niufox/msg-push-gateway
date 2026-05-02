"""
Message Push Gateway - Main Application

Unified webhook message push gateway for DingTalk, 浙政钉, and WeCom.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.routers import admin, api


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    await init_db()
    yield


app = FastAPI(
    title="消息推送网关",
    description="统一管理钉钉、浙政钉、企业微信 Webhook 机器人消息推送",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS - allow all origins for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# Routers
app.include_router(admin.router)
app.include_router(api.router)
