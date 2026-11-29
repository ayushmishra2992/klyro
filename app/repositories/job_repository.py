from fastapi import HTTPException  # type: ignore

from app.core.ids import to_object_id
from app.database.database import db


async def create_job_description(data: dict):
    result = await db.job_descriptions.insert_one(data)
    return result.inserted_id


async def get_job_description_by_id(job_id: str):
    return await db.job_descriptions.find_one(
        {"_id": to_object_id(job_id, "job ID")}
    )


async def get_owned_job(job_id: str, user_id: str):
    """Fetch a job description and verify it belongs to ``user_id``."""
    job = await get_job_description_by_id(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized.")
    return job


async def get_jobs_by_user(user_id: str):
    """Return the user's job descriptions, newest first."""
    jobs = []
    cursor = db.job_descriptions.find({"user_id": user_id}).sort("created_at", -1)
    async for job in cursor:
        job["_id"] = str(job["_id"])
        jobs.append(job)
    return jobs
