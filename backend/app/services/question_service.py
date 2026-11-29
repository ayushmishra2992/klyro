from fastapi import HTTPException  # type: ignore

from app.repositories.interview_repository import get_interview_session
from app.services import report_jobs
from app.services.interview_graph.graph import public_question, run_turn

__all__ = ["generate_next_question", "public_question"]


async def generate_next_question(interview_id: str):
    """Return the current unanswered question, generate the next one, or
    produce the final report when the interview is complete.

    Idempotent: calling it again before the current question is answered
    returns the same question instead of appending a new one. If the last
    answer was saved but never evaluated (e.g. the AI call failed), it is
    evaluated first so the interview can continue.
    """
    interview = await get_interview_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    state = report_jobs.report_state(interview)
    if state == "ready":
        return interview["report"]
    if state:  # pending / running / failed
        return {"completed": True, "report_status": state}

    questions = interview.get("questions", [])
    last = questions[-1] if questions else None

    if last and last.get("answer") is None:
        return public_question(last)

    pending = last["question_number"] if last and last.get("evaluation") is None else None
    outcome = await run_turn(interview_id, evaluate_question=pending)
    return outcome["result"]
