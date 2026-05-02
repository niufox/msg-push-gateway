import os
from pathlib import Path

APP_DIR = Path(__file__).parent.parent  # ~/msg-gateway


class Settings:
    DB_PATH: str = os.getenv("MSG_DB_PATH", str(APP_DIR / "msg_gateway.db"))
    SERVER_HOST: str = os.getenv("MSG_HOST", "0.0.0.0")
    SERVER_PORT: int = int(os.getenv("MSG_PORT", "8765"))
    CORS_ORIGINS: list = ["*"]


settings = Settings()
