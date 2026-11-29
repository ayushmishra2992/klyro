from typing import Any, Dict, Optional, Union

from fastapi import APIRouter, Body, Depends, HTTPException  # type: ignore

from app.schemas.interview_mode import CreateInterviewRequest

from app.core.dependencies import get_current_user
from app.repositories.interview_repository import get_owned_interview
from app.repositories.job_repository import get_owned_job
from app.schemas.answer import AnswerRequest
from app.schemas.response import (
    InterviewQuestionResponse,
    InterviewSessionResponse,
    InterviewTurnResponse,
    StartInterviewResponse,
    SubmitAnswerResponse,
)
from app.services.answer_meta import sanitize_answer_meta
from app.services import report_jobs
from app.services.answer_service import submit_answer
from app.services.interview_engine_service import interview_turn
from app.services.interview_session_service import (
    create_interview_session,
    delete_interview_session,
    get_dashboard_stats,
    get_interview_history,
    get_interview_report,
    start_interview,
)
from app.services.question_service import generate_next_question
from app.services.rate_limit import limit_user

router = APIRouter()

# Every route requires authentication. The user id always comes from the JWT.
# A legacy ``user_id`` query parameter sent by older clients is ignored.


@router.post("/create/{job_id}", response_model=InterviewSessionResponse)
async def create_interview(
    job_id: str,
    options: Optional[CreateInterviewRequest] = Body(default=None),
    user=Depends(limit_user("ai_analysis")),
):
    # The body is optional so older clients (no body) keep working.
    options = options or CreateInterviewRequest()
    user_id = str(user["_id"])
    await get_owned_job(job_id, user_id)
    return await create_interview_session(
        user_id=user_id, job_id=job_id, mode=options.mode, focus=options.focus
    )


@router.post("/start/{interview_id}", response_model=StartInterviewResponse)
async def start(interview_id: str, user=Depends(get_current_user)):
    await get_owned_interview(interview_id, str(user["_id"]))
    return await start_interview(interview_id)


@router.post(
    "/next/{interview_id}",
    response_model=Union[InterviewQuestionResponse, Dict[str, Any]],
)
async def next_question(interview_id: str, user=Depends(limit_user("interview_turn"))):
    # Returns the current question, or the final report once complete.
    await get_owned_interview(interview_id, str(user["_id"]))
    return await generate_next_question(interview_id)


@router.post("/answer/{interview_id}", response_model=SubmitAnswerResponse)
async def answer(interview_id: str, request: AnswerRequest, user=Depends(limit_user("interview_turn"))):
    await get_owned_interview(interview_id, str(user["_id"]))
    meta = sanitize_answer_meta(request.answer_meta)
    return await submit_answer(
        interview_id,
        request.question_number,
        request.answer,
        {"answer_meta": meta} if meta else None,
    )


# The frontend only calls this endpoint during an interview: it saves the
# answer, evaluates it, and generates the next question or the report.
@router.post("/respond/{interview_id}", response_model=InterviewTurnResponse)
async def respond(interview_id: str, request: AnswerRequest, user=Depends(limit_user("interview_turn"))):
    await get_owned_interview(interview_id, str(user["_id"]))
    return await interview_turn(
        interview_id,
        request.question_number,
        request.answer,
        answer_meta=sanitize_answer_meta(request.answer_meta),
    )


@router.get("/my-interviews")
async def my_interviews(user=Depends(get_current_user)):
    return await get_interview_history(str(user["_id"]))


@router.get("/stats")
async def stats(user=Depends(get_current_user)):
    return await get_dashboard_stats(str(user["_id"]))


@router.get("/report/{interview_id}")
async def report(interview_id: str, user=Depends(get_current_user)):
    interview = await get_owned_interview(interview_id, str(user["_id"]))
    return await get_interview_report(interview)


@router.post("/{interview_id}/report/retry", status_code=202)
async def retry_report(interview_id: str, user=Depends(get_current_user)):
    """Re-queue a report whose generation failed (owner only)."""
    interview = await get_owned_interview(interview_id, str(user["_id"]))
    if not await report_jobs.retry(interview["_id"]):
        raise HTTPException(status_code=409, detail="This report is not in a failed state.")
    return {"status": "pending"}


@router.delete("/{interview_id}")
async def delete(interview_id: str, user=Depends(get_current_user)):
    await get_owned_interview(interview_id, str(user["_id"]))
    return await delete_interview_session(interview_id, str(user["_id"]))
