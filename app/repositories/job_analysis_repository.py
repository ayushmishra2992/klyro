from app.database.database import db


async def save_job_analysis(data: dict):
    result = await db.job_analysis.insert_one(data)
    return result.inserted_id


async def get_job_analysis(job_id: str, user_id: str | None = None):
    """Return the most recent analysis for a job (optionally scoped to a user)."""
    query: dict = {"job_id": job_id}
    if user_id is not None:
        query["user_id"] = user_id
    return await db.job_analysis.find_one(query, sort=[("created_at", -1)])
