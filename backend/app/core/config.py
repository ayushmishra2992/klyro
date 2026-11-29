"""Centralised, environment-driven configuration for the Klyro API.

All values are read once at import time. Secrets are never logged.
"""
import os

from dotenv import load_dotenv

load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _list(name: str, default: list[str]) -> list[str]:
    value = os.getenv(name)
    if not value:
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


APP_NAME = "Klyro API"

# Environment ----------------------------------------------------------------
# "production" turns on strict settings validation (see production_problems).
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
IS_PRODUCTION = APP_ENV == "production"
# Interactive API docs (/docs, /redoc, /openapi.json). Off in production unless
# explicitly enabled.
ENABLE_API_DOCS = _bool("ENABLE_API_DOCS", not IS_PRODUCTION)

# Request limits --------------------------------------------------------------
MAX_REQUEST_MB = float(os.getenv("MAX_REQUEST_MB", "6"))  # any request body
MAX_JSON_KB = int(os.getenv("MAX_JSON_KB", "256"))  # JSON request bodies

# Database ------------------------------------------------------------------
MONGO_URI = os.getenv("MONGO_URI")
# Default keeps the original database name so existing data stays reachable.
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "nextround")
ENSURE_INDEXES = _bool("ENSURE_INDEXES", True)

# Auth ----------------------------------------------------------------------
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "24"))

# HTTP ----------------------------------------------------------------------
CORS_ORIGINS = _list(
    "CORS_ORIGINS",
    ["http://localhost:3000", "http://127.0.0.1:3000"],
)
ENABLE_DEBUG_ROUTES = _bool("ENABLE_DEBUG_ROUTES", False)

# Uploads -------------------------------------------------------------------
MAX_RESUME_MB = float(os.getenv("MAX_RESUME_MB", "5"))
CLOUDINARY_FOLDER = os.getenv("CLOUDINARY_FOLDER", "nextround/resumes")
# Lifetime of signed links to private files (seconds).
SIGNED_URL_TTL_SECONDS = int(os.getenv("SIGNED_URL_TTL_SECONDS", "300"))

# Interview answers --------------------------------------------------------
# Maximum size of the optional browser timing metadata sent with an answer.
MAX_ANSWER_META_KB = int(os.getenv("MAX_ANSWER_META_KB", "20"))

# Background reports (M8.4) ----------------------------------------------------
REPORT_WORKER_ENABLED = _bool("REPORT_WORKER_ENABLED", True)
REPORT_WORKER_POLL_SECONDS = float(os.getenv("REPORT_WORKER_POLL_SECONDS", "2"))


# Production validation ------------------------------------------------------
WEAK_SECRETS = {"change-me", "changeme", "secret", "password", "test", "dev"}
MIN_SECRET_LENGTH = 32


def production_problems(settings: dict) -> list[str]:
    """Return reasons the given settings are unsafe for production.

    Pure function (no environment access) so it can be unit-tested. Messages
    name the setting but never include its value.
    """
    problems: list[str] = []
    for name in settings.get("required_secrets", []):
        value = settings.get(name) or ""
        if len(value) < MIN_SECRET_LENGTH or value.lower() in WEAK_SECRETS:
            problems.append(f"{name} must be at least {MIN_SECRET_LENGTH} random characters.")
    origins = settings.get("CORS_ORIGINS") or []
    if not origins:
        problems.append("CORS_ORIGINS must list the frontend origin(s).")
    for origin in origins:
        if origin == "*" or "localhost" in origin or "127.0.0.1" in origin:
            problems.append("CORS_ORIGINS must not contain '*', localhost or 127.0.0.1 in production.")
            break
        if not origin.startswith("https://"):
            problems.append("CORS_ORIGINS must use https:// in production.")
            break
    if settings.get("ENABLE_DEBUG_ROUTES"):
        problems.append("ENABLE_DEBUG_ROUTES must be false in production.")
    if settings.get("SESSION_COOKIE_SECURE") is False:
        problems.append("SESSION_COOKIE_SECURE must be true in production.")
    return problems


def current_settings() -> dict:
    return {
        "required_secrets": ["JWT_SECRET"],
        "JWT_SECRET": JWT_SECRET,
        "CORS_ORIGINS": CORS_ORIGINS,
        "ENABLE_DEBUG_ROUTES": ENABLE_DEBUG_ROUTES,
    }


def assert_production_ready() -> None:
    """Refuse to start in production with unsafe settings."""
    if not IS_PRODUCTION:
        return
    problems = production_problems(current_settings())
    if problems:
        raise RuntimeError("Unsafe production configuration:\n- " + "\n- ".join(problems))
