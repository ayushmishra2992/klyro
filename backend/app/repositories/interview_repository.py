from fastapi import HTTPException  # type: ignore

from app.core.ids import to_object_id
from app.database.database import db


async def save_interview_session(session: dict):
    result = await db.interview_sessions.insert_one(session)
    return result.inserted_id


async def get_interview_session(interview_id: str):
    return await db.interview_sessions.find_one(
        {"_id": to_object_id(interview_id, "interview ID")}
    )


async def get_owned_interview(interview_id: str, user_id: str):
    """Fetch an interview and verify it belongs to ``user_id``."""
    interview = await get_interview_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if interview.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Unauthorized.")
    return interview


async def update_interview_session(interview_id: str, data: dict):
    return await db.interview_sessions.update_one(
        {"_id": to_object_id(interview_id, "interview ID")},
        {"$set": data},
    )


async def append_question(interview_id: str, question: dict, expected_count: int) -> bool:
    """Append a question only if the interview still has ``expected_count``
    questions. Returns False when a concurrent request already appended one,
    which keeps question generation idempotent."""
    result = await db.interview_sessions.update_one(
        {
            "_id": to_object_id(interview_id, "interview ID"),
            "questions": {"$size": expected_count},
        },
        {"$push": {"questions": question}},
    )
    return result.modified_count == 1


async def save_answer(interview_id: str, question_number: int, answer: str, extra: dict | None = None) -> bool:
    """Atomically store an answer. Returns False if it was already answered."""
    index = question_number - 1
    update = {f"questions.{index}.answer": answer}
    for key, value in (extra or {}).items():
        update[f"questions.{index}.{key}"] = value
    result = await db.interview_sessions.update_one(
        {
            "_id": to_object_id(interview_id, "interview ID"),
            f"questions.{index}.answer": None,
        },
        {"$set": update},
    )
    return result.modified_count == 1


async def save_evaluation(interview_id: str, question_number: int, evaluation: dict):
    return await db.interview_sessions.update_one(
        {"_id": to_object_id(interview_id, "interview ID")},
        {"$set": {f"questions.{question_number - 1}.evaluation": evaluation}},
    )


async def save_report(interview_id: str, report: dict):
    return await db.interview_sessions.update_one(
        {"_id": to_object_id(interview_id, "interview ID")},
        {"$set": {"report": report, "completed": True, "status": "completed"}},
    )


async def get_interviews_by_user(user_id: str):
    cursor = db.interview_sessions.find({"user_id": user_id}).sort("created_at", -1)
    return await cursor.to_list(length=None)


async def delete_interview(interview_id: str):
    return await db.interview_sessions.delete_one(
        {"_id": to_object_id(interview_id, "interview ID")}
    )
