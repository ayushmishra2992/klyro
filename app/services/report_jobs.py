"""Background report generation (M8.4).

The final interview turn no longer waits for the report. It enqueues a job
on the interview document itself; a worker running inside each API process
claims jobs atomically from MongoDB and runs generate_report (LLM report ->
skill profile -> roadmap reassessment, each idempotent).

Job fields on ``interview_sessions`` (absent on older documents):

    report_status: "pending" | "running" | "ready" | "failed"
    report_attempts, report_requested_at, report_next_attempt_at,
    report_lease_until, report_error (exception type only)

Safety:
* Claiming is a single ``find_one_and_update``, so two workers (or two
  instances) can never run the same job at once.
* A ``running`` job whose lease expired (process crashed) is claimed again.
* After MAX_ATTEMPTS failures the job becomes ``failed``; the owner can retry.
"""
from __future__ import annotations

import asyncio
import os
from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument  # type: ignore

from app.core.logger import logger
from app.database.database import db

LEASE_SECONDS = int(os.getenv("REPORT_JOB_LEASE_SECONDS", "120"))
MAX_ATTEMPTS = int(os.getenv("REPORT_JOB_MAX_ATTEMPTS", "3"))
BACKOFF_SECONDS = float(os.getenv("REPORT_JOB_BACKOFF_SECONDS", "5"))

IN_FLIGHT = ("pending", "running", "failed")


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def enqueue(interview_id) -> bool:
    """Mark an interview complete and queue its report. Idempotent: only an
    interview without a report and without an active job is queued."""
    now = _now()
    result = await db.interview_sessions.update_one(
        {
            "_id": interview_id,
            "report": {"$exists": False},
            "report_status": {"$nin": ["pending", "running", "ready"]},
        },
        {
            "$set": {
                "completed": True,
                "status": "completed",
                "report_status": "pending",
                "report_attempts": 0,
                "report_requested_at": now,
                "report_next_attempt_at": now,
                "updated_at": now,
            },
            "$unset": {"report_error": "", "report_lease_until": ""},
        },
    )
    if result.modified_count:
        logger.info("Report queued | interview=%s", interview_id)
    return bool(result.modified_count)


async def claim(now: datetime | None = None) -> dict | None:
    now = now or _now()
    return await db.interview_sessions.find_one_and_update(
        {
            "$or": [
                {"report_status": "pending", "report_next_attempt_at": {"$lte": now}},
                {"report_status": "running", "report_lease_until": {"$lt": now}},
            ]
        },
        {
            "$set": {"report_status": "running", "report_lease_until": now + timedelta(seconds=LEASE_SECONDS)},
            "$inc": {"report_attempts": 1},
        },
        sort=[("report_requested_at", 1)],
        return_document=ReturnDocument.AFTER,
        projection={"_id": 1, "report_attempts": 1},
    )


async def _process(job: dict) -> None:
    from app.services.report_service import generate_report

    interview_id = job["_id"]
    try:
        await generate_report(str(interview_id))
    except Exception as exc:
        attempts = int(job.get("report_attempts", 1))
        failed = attempts >= MAX_ATTEMPTS
        await db.interview_sessions.update_one(
            {"_id": interview_id, "report_status": "running"},
            {
                "$set": {
                    "report_status": "failed" if failed else "pending",
                    "report_error": type(exc).__name__,
                    "report_next_attempt_at": _now() + timedelta(seconds=BACKOFF_SECONDS * (2 ** (attempts - 1))),
                },
                "$unset": {"report_lease_until": ""},
            },
        )
        logger.warning(
            "Report job %s | interview=%s attempt=%s error=%s",
            "failed" if failed else "will retry", interview_id, attempts, type(exc).__name__,
        )
        return

    await db.interview_sessions.update_one(
        {"_id": interview_id},
        {"$set": {"report_status": "ready"}, "$unset": {"report_lease_until": "", "report_error": ""}},
    )
    logger.info("Report ready | interview=%s", interview_id)


async def run_pending_once(limit: int = 10) -> int:
    """Process up to ``limit`` available jobs. Returns how many ran."""
    processed = 0
    while processed < limit:
        job = await claim()
        if not job:
            break
        await _process(job)
        processed += 1
    return processed


async def retry(interview_id) -> bool:
    """Owner-requested retry of a failed job."""
    result = await db.interview_sessions.update_one(
        {"_id": interview_id, "report_status": "failed"},
        {"$set": {"report_status": "pending", "report_attempts": 0, "report_next_attempt_at": _now()},
         "$unset": {"report_error": ""}},
    )
    return bool(result.modified_count)


async def worker_loop(stop: asyncio.Event, poll_seconds: float) -> None:
    logger.info("Report worker started | poll=%ss", poll_seconds)
    while not stop.is_set():
        try:
            if await run_pending_once() == 0:
                try:
                    await asyncio.wait_for(stop.wait(), timeout=poll_seconds)
                except asyncio.TimeoutError:
                    pass
        except Exception as exc:  # never let the loop die
            logger.warning("Report worker error | %s", type(exc).__name__)
            await asyncio.sleep(poll_seconds)
    logger.info("Report worker stopped")


def report_state(interview: dict) -> str | None:
    """'ready' when a report can be shown; otherwise the job status, or None
    for interviews that have no report and no job (still in progress)."""
    status = interview.get("report_status")
    if status in IN_FLIGHT:
        return status
    if interview.get("report"):
        return "ready"  # finished job, or a legacy report written synchronously
    return None
