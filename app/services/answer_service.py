from fastapi import HTTPException  # type: ignore

from app.core.logger import logger
from app.repositories.interview_repository import get_interview_session, save_answer


def validate_question_number(interview: dict, question_number: int) -> dict:
    if question_number < 1:
        raise HTTPException(status_code=400, detail="Invalid question number.")
    if question_number > len(interview["questions"]):
        raise HTTPException(status_code=404, detail="Question does not exist.")
    return interview["questions"][question_number - 1]


async def submit_answer(interview_id: str, question_number: int, answer: str, extra: dict | None = None):
    interview = await get_interview_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    if not answer.strip():
        raise HTTPException(status_code=400, detail="Answer cannot be empty.")
    if interview["completed"]:
        raise HTTPException(status_code=409, detail="Interview already completed.")

    question = validate_question_number(interview, question_number)
    if question.get("answer") is not None:
        raise HTTPException(status_code=409, detail="Answer already submitted.")

    # Atomic: only succeeds if the answer slot is still empty.
    if not await save_answer(interview_id, question_number, answer, extra):
        raise HTTPException(status_code=409, detail="Answer already submitted.")

    logger.info("Answer submitted | interview=%s question=%s", interview_id, question_number)
    return {"success": True, "message": "Answer submitted successfully."}
