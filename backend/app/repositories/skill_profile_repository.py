from pymongo.errors import DuplicateKeyError  # type: ignore

from app.database.database import db


async def get_skill_profile(user_id: str):
    return await db.skill_profiles.find_one({"user_id": user_id})


async def save_skill_profile(profile: dict, expected_revision: int | None) -> bool:
    """Optimistic-concurrency write.

    ``expected_revision`` is the revision that was read (None if no profile
    existed). Returns False if another writer got there first.
    """
    if expected_revision is None:
        try:
            await db.skill_profiles.insert_one(profile)
            return True
        except DuplicateKeyError:
            return False
    result = await db.skill_profiles.replace_one(
        {"user_id": profile["user_id"], "revision": expected_revision},
        profile,
    )
    return result.modified_count == 1


async def get_completed_interviews(user_id: str | None = None):
    query: dict = {"completed": True}
    if user_id:
        query["user_id"] = user_id
    cursor = db.interview_sessions.find(query).sort("created_at", 1)
    return await cursor.to_list(length=None)
