from bson import ObjectId  # type: ignore
from bson.errors import InvalidId  # type: ignore

from app.database.database import db


async def get_user_by_email(email: str):
    return await db.users.find_one({"email": email})


async def get_user_by_id(user_id: str):
    try:
        object_id = ObjectId(user_id)
    except (InvalidId, TypeError):
        return None
    return await db.users.find_one({"_id": object_id})


async def create_user(user_data: dict):
    result = await db.users.insert_one(user_data)
    return result.inserted_id
