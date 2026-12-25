"""Application configuration, read from environment variables / .env."""
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _flag(name, default="0"):
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3306"))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "expense_manager")

    CURRENCY_SYMBOL = os.getenv("CURRENCY_SYMBOL", "₹")
    # "indian" -> 12,34,567.00   "international" -> 1,234,567.00
    NUMBER_GROUPING = os.getenv("NUMBER_GROUPING", "indian")
    PAGE_SIZE = 10

    # The app has no login, so only accept requests addressed to these hosts.
    TRUSTED_HOSTS = [
        h.strip() for h in os.getenv("TRUSTED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()
    ]
    SESSION_COOKIE_SAMESITE = "Lax"
    MAX_CONTENT_LENGTH = 64 * 1024
    CSRF_ENABLED = True
    DEBUG = _flag("FLASK_DEBUG")
