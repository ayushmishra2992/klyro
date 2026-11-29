from app.database.database import db


async def get_roadmap(user_id: str, job_id: str):
    return await db.roadmaps.find_one({"user_id": user_id, "job_id": job_id})


async def save_roadmap(roadmap: dict) -> None:
    """Upsert by (user_id, job_id)."""
    doc = {k: v for k, v in roadmap.items() if k != "_id"}
    await db.roadmaps.replace_one(
        {"user_id": doc["user_id"], "job_id": doc["job_id"]},
        doc,
        upsert=True,
    )


async def mark_roadmaps_stale(user_id: str) -> None:
    await db.roadmaps.update_many({"user_id": user_id}, {"$set": {"stale": True}})
