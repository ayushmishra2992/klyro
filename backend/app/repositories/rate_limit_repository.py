from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument  # type: ignore
from pymongo.errors import DuplicateKeyError  # type: ignore

from app.database.database import db


async def hit(key: str, window_seconds: int, now: datetime | None = None) -> tuple[int, int]:
    """Atomically count one event in the current fixed window.

    Returns (count_in_window, seconds_until_window_resets). Counter documents
    expire automatically via the TTL index on ``expires_at``.
    """
    now = now or datetime.now(timezone.utc)
    epoch = int(now.timestamp())
    bucket = epoch // window_seconds
    reset_in = (bucket + 1) * window_seconds - epoch
    doc_id = f"{key}|{window_seconds}|{bucket}"
    expires_at = now + timedelta(seconds=reset_in + 60)

    for _ in range(2):
        try:
            doc = await db.rate_limits.find_one_and_update(
                {"_id": doc_id},
                {"$inc": {"count": 1}, "$setOnInsert": {"expires_at": expires_at}},
                upsert=True,
                return_document=ReturnDocument.AFTER,
            )
            return int(doc["count"]), reset_in
        except DuplicateKeyError:  # concurrent upsert of the same window; retry once
            continue
    doc = await db.rate_limits.find_one({"_id": doc_id})
    return int((doc or {}).get("count", 1)), reset_in


async def peek(key: str, window_seconds: int, now: datetime | None = None) -> tuple[int, int]:
    """Current count in the window without incrementing it."""
    now = now or datetime.now(timezone.utc)
    epoch = int(now.timestamp())
    bucket = epoch // window_seconds
    doc = await db.rate_limits.find_one({"_id": f"{key}|{window_seconds}|{bucket}"})
    return int((doc or {}).get("count", 0)), (bucket + 1) * window_seconds - epoch
