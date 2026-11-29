"""Additive, non-destructive index creation run at application startup.

Index creation never deletes data. If an index cannot be created (for
example, a unique index on existing duplicate data) a warning is logged and
startup continues.
"""
from pymongo import ASCENDING, DESCENDING  # type: ignore

from app.core.logger import logger
from app.database.database import db

INDEXES = [
    ("users", [("email", ASCENDING)], {"unique": True, "name": "email_unique"}),
    ("resumes", [("user_id", ASCENDING), ("created_at", DESCENDING)], {"name": "user_recent"}),
    ("resume_profiles", [("user_id", ASCENDING)], {"name": "user"}),
    ("job_descriptions", [("user_id", ASCENDING), ("created_at", DESCENDING)], {"name": "user_recent"}),
    ("job_analysis", [("job_id", ASCENDING), ("created_at", DESCENDING)], {"name": "job_recent"}),
    (
        "skill_gap_analysis",
        [("user_id", ASCENDING), ("job_id", ASCENDING), ("created_at", DESCENDING)],
        {"name": "user_job_recent"},
    ),
    ("interview_sessions", [("user_id", ASCENDING), ("created_at", DESCENDING)], {"name": "user_recent"}),
    (
        "interview_sessions",
        [("report_status", ASCENDING), ("report_next_attempt_at", ASCENDING)],
        {"name": "report_jobs", "partialFilterExpression": {"report_status": {"$in": ["pending", "running"]}}},
    ),
    ("skill_profiles", [("user_id", ASCENDING)], {"unique": True, "name": "user_unique"}),
    # Rate-limit counters delete themselves once their window has passed.
    ("rate_limits", [("expires_at", ASCENDING)], {"expireAfterSeconds": 0, "name": "ttl"}),
    ("roadmaps", [("user_id", ASCENDING), ("job_id", ASCENDING)], {"unique": True, "name": "user_job_unique"}),
]


async def ensure_indexes() -> None:
    for collection, keys, options in INDEXES:
        try:
            await db[collection].create_index(keys, **options)
        except Exception as exc:  # pragma: no cover - depends on existing data
            logger.warning(
                "Could not create index %s on %s: %s",
                options.get("name"), collection, type(exc).__name__,
            )
