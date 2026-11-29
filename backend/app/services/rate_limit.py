"""Rate limiting (M8.3): MongoDB fixed-window counters shared by all instances.

* Keys never contain raw IPs or emails -- only short SHA-256 hashes.
* Exceeded limits raise HTTP 429 with a Retry-After header.
* ``RATE_LIMITS_ENABLED=false`` turns enforcement off (used by the general
  test suite; dedicated tests turn it back on).
"""
from __future__ import annotations

import hashlib
import os
from contextvars import ContextVar

from fastapi import Depends, HTTPException, Request  # type: ignore

from app.core.logger import logger
from app.repositories.rate_limit_repository import hit, peek

MINUTE, HOUR, DAY = 60, 3600, 86400


def _enabled() -> bool:
    return os.getenv("RATE_LIMITS_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


# rule name -> [(limit, window_seconds), ...]
RULES: dict[str, list[tuple[int, int]]] = {
    "login_ip_email": [(5, MINUTE)],
    "login_ip": [(30, HOUR)],
    "signup_ip": [(5, HOUR)],
    "resume_upload": [(10, HOUR)],
    "resume_file": [(30, MINUTE)],
    "ai_analysis": [(10, MINUTE), (60, DAY)],
    "interview_turn": [(30, MINUTE)],
    "roadmap_read": [(60, MINUTE)],
    "roadmap_refresh": [(10, HOUR)],
    "global_ip": [(_int_env("RATE_LIMIT_GLOBAL_PER_MINUTE", 300), MINUTE)],
}

LOGIN_FAILURES_LIMIT = 10
LOGIN_FAILURE_WINDOW = 15 * MINUTE

# Set by the auth dependency so the LLM layer can apply the per-user budget.
current_user_id: ContextVar[str | None] = ContextVar("current_user_id", default=None)


def fingerprint(value: str) -> str:
    """Short, non-reversible identifier for an IP address or email."""
    return hashlib.sha256(value.strip().lower().encode("utf-8")).hexdigest()[:24]


def client_ip(request: Request) -> str:
    # Behind a proxy, uvicorn --proxy-headers rewrites request.client from
    # X-Forwarded-For, but only for proxies listed in FORWARDED_ALLOW_IPS.
    return request.client.host if request.client else "unknown"


def _too_many(retry_after: int, detail: str | None = None) -> HTTPException:
    seconds = max(1, int(retry_after))
    return HTTPException(
        status_code=429,
        detail=detail or f"Too many requests. Please try again in {seconds} seconds.",
        headers={"Retry-After": str(seconds)},
    )


async def enforce(rule: str, subject: str) -> None:
    """Count one request for ``subject`` under ``rule``; raise 429 if over."""
    if not _enabled():
        return
    for limit, window in RULES[rule]:
        count, reset_in = await hit(f"{rule}:{subject}", window)
        if count > limit:
            logger.info("rate limited | rule=%s window=%ss", rule, window)
            raise _too_many(reset_in)


def limit_user(rule: str):
    """Dependency: per-user limit (requires an authenticated user)."""
    from app.core.dependencies import get_current_user

    async def dependency(user=Depends(get_current_user)):
        await enforce(rule, f"u:{user['_id']}")
        return user

    return dependency


def limit_ip(rule: str):
    """Dependency: per-client-IP limit (for anonymous routes)."""

    async def dependency(request: Request):
        await enforce(rule, f"ip:{fingerprint(client_ip(request))}")

    return dependency


async def global_limit(request: Request) -> None:
    """App-wide safety net per client IP (health checks are exempt).

    Also clears the per-request user context first: app-level dependencies
    run before route dependencies, so a value from an earlier request on the
    same keep-alive connection can never leak into this one."""
    current_user_id.set(None)
    if request.url.path in ("/api/health", "/api/ready"):
        return
    await enforce("global_ip", f"ip:{fingerprint(client_ip(request))}")


# ---------------------------------------------------------------- login

async def check_login_allowed(request: Request, email: str) -> None:
    """Per IP+email and per IP limits, plus a cool-down after repeated
    failures on one email. The cool-down message is identical whether or not
    the account exists, so it cannot be used to discover accounts."""
    if not _enabled():
        return
    ip = fingerprint(client_ip(request))
    who = fingerprint(email)
    failures, reset_in = await peek(f"login_fail:e:{who}", LOGIN_FAILURE_WINDOW)
    if failures >= LOGIN_FAILURES_LIMIT:
        raise _too_many(reset_in, f"Too many sign-in attempts. Please try again in {max(1, reset_in) // 60 + 1} minutes.")
    await enforce("login_ip_email", f"ip:{ip}:e:{who}")
    await enforce("login_ip", f"ip:{ip}")


async def record_login_failure(email: str) -> None:
    if _enabled():
        await hit(f"login_fail:e:{fingerprint(email)}", LOGIN_FAILURE_WINDOW)


# ---------------------------------------------------------------- AI budget

async def consume_ai_budget() -> None:
    """Per-user daily cap on LLM calls (backstop against credit abuse).

    Applies only inside user requests; background jobs (no user context) are
    not counted here."""
    user_id = current_user_id.get()
    if not user_id or not _enabled():
        return
    limit = _int_env("AI_DAILY_CALL_LIMIT", 300)
    count, reset_in = await hit(f"ai_daily:u:{user_id}", DAY)
    if count > limit:
        raise _too_many(reset_in, "You've reached today's AI usage limit. Please try again tomorrow.")
