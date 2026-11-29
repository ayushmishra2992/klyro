from app.database.database import db


async def create_resume(resume_data: dict):
    result = await db.resumes.insert_one(resume_data)
    return result.inserted_id


async def get_resume_by_user(user_id: str):
    """Return the user's most recently uploaded resume."""
    return await db.resumes.find_one(
        {"user_id": user_id},
        sort=[("created_at", -1)],
    )


async def get_resume_by_id(resume_id: str):
    from app.core.ids import to_object_id

    return await db.resumes.find_one({"_id": to_object_id(resume_id, "resume ID")})
