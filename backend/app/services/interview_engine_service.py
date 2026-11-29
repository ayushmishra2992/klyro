from fastapi import HTTPException  # type: ignore

from app.repositories.interview_repository import get_interview_session
from app.services.answer_service import submit_answer, validate_question_number
from app.services.evaluation_service import evaluate_answer
from app.services.interview_graph.graph import public_question, run_turn


async def interview_turn(
    interview_id: str,
    question_number: int,
    answer: str,
    answer_meta: dict | None = None,
):
    """Save the answer, then run the adaptive turn graph:
    evaluate -> update state -> decide -> next question or report.

    Retries are safe: if a previous attempt saved the answer but the AI failed
    (evaluation or next-question generation), the same request resumes the
    turn instead of returning 409.
    """
    interview = await get_interview_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    question = validate_question_number(interview, question_number)
    is_last = question_number == len(interview["questions"])

    if question.get("answer") is None:
        await submit_answer(
            interview_id,
            question_number,
            answer,
            {"answer_meta": answer_meta} if answer_meta else None,
        )
    elif question.get("evaluation") is not None and not is_last:
        # A later question already exists: this answer was fully processed.
        raise HTTPException(status_code=409, detail="Answer already submitted.")
    elif interview.get("report") or interview.get("report_status"):
        raise HTTPException(status_code=409, detail="Interview already completed.")

    outcome = await run_turn(interview_id, evaluate_question=question_number)
    evaluation = outcome["evaluation"] or await evaluate_answer(interview_id, question_number)
    result = outcome["result"]

    if result.get("completed"):
        # The report is generated in the background; poll GET /report.
        return {
            "evaluation": evaluation,
            "completed": True,
            "report": None,
            "report_status": result.get("report_status", "pending"),
        }

    return {"evaluation": evaluation, "completed": False, "next_question": result}


__all__ = ["interview_turn", "public_question"]
