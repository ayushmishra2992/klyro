from datetime import datetime, timezone

from fastapi import HTTPException  # type: ignore

from app.core.logger import logger
from app.models.interview_session import interview_session_document
from app.repositories.analysis_repository import get_analysis
from app.repositories.interview_repository import (
    delete_interview,
    get_interview_session,
    get_interviews_by_user,
    save_interview_session,
    update_interview_session,
)
from app.repositories.job_analysis_repository import get_job_analysis
from app.repositories.skill_gap_repository import get_skill_gap
from app.schemas.interview_session import InterviewSession
from app.schemas.interview_mode import DEFAULT_FOCUS, DEFAULT_MODE
from app.services import llm_service
from app.services.interview_graph import policy
from app.services.prompts import session_design_prompt
from fastapi.responses import JSONResponse  # type: ignore

from app.services import report_jobs
from app.services.report_service import full_report
from app.services.roadmap_service import done_topics
from app.services.skill_profile_service import priority_skills_for, remove_interview_from_profile


async def get_priority_skills(user_id: str, skill_gap_analysis: dict, job_id: str | None = None) -> list[str]:
    """Topics the next interview should prioritise:

    1. roadmap skills the user marked "done" for this job (to reassess them);
    2. profile skills that need practice (weak, declining, stale or with
       recurring gaps) and are relevant to this job."""
    job_skills = [
        *(skill_gap_analysis.get("missing_skills") or []),
        *(skill_gap_analysis.get("matched_skills") or []),
    ]
    reassess = await done_topics(user_id, job_id) if job_id else []
    practice = await priority_skills_for(user_id, job_skills)
    seen: set[str] = set()
    ordered = []
    for name in [*reassess, *practice]:
        if name.lower() not in seen:
            seen.add(name.lower())
            ordered.append(name)
    return ordered


async def create_interview_session(
    user_id: str,
    job_id: str,
    mode: str = DEFAULT_MODE,
    focus: str = DEFAULT_FOCUS,
):
    resume = await get_analysis(user_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume analysis not found.")

    job = await get_job_analysis(job_id, user_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job analysis not found.")

    skill_gap = await get_skill_gap(user_id, job_id)
    if not skill_gap:
        raise HTTPException(status_code=404, detail="Skill gap analysis not found.")

    prompt = session_design_prompt(resume["analysis"], job["analysis"], skill_gap["analysis"])
    session = await llm_service.invoke_structured(InterviewSession, prompt, purpose="session_design")

    session.estimated_duration = min(max(session.estimated_duration, 5), 8)
    session.total_questions = min(max(session.total_questions, 5), 8)

    priority = await get_priority_skills(user_id, skill_gap["analysis"], job_id)
    state = policy.initial_state(
        session=session.model_dump(),
        skill_gap=skill_gap["analysis"],
        resume_analysis=resume["analysis"],
        mode=mode,
        focus=focus,
        priority_skills=priority,
    )
    state["missing_skills"] = skill_gap["analysis"].get("missing_skills") or []
    state["priority_skills"] = priority

    interview_id = await save_interview_session(
        interview_session_document(
            user_id=user_id,
            job_id=job_id,
            session=session.model_dump(),
            mode=mode,
            focus=focus,
            state=state,
        )
    )
    logger.info("Interview session created | interview_id=%s mode=%s", interview_id, mode)

    return {
        "mode": mode,
        "focus": focus,
        "interview_id": str(interview_id),
        "interview_title": session.interview_title,
        "difficulty": session.difficulty,
        "categories": session.categories,
        "total_questions": session.total_questions,
        "estimated_duration": session.estimated_duration,
        "instructions": session.instructions,
        "status": "created",
    }


async def start_interview(interview_id: str):
    interview = await get_interview_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    if interview["status"] == "completed":
        raise HTTPException(status_code=409, detail="Interview already completed.")
    if interview["status"] == "in_progress":
        raise HTTPException(status_code=409, detail="Interview already started.")

    await update_interview_session(
        interview_id,
        {
            "status": "in_progress",
            # Used by the adaptive interviewer's time limit.
            "started_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        },
    )
    logger.info("Interview started | interview=%s", interview_id)

    updated = await get_interview_session(interview_id)
    return {
        "interview_id": str(updated["_id"]),
        "status": updated["status"],
        "current_question": updated["current_question"],
        "total_questions": updated["session"]["total_questions"],
    }


async def get_interview_history(user_id: str):
    interviews = await get_interviews_by_user(user_id)
    history = []
    for interview in interviews:
        session = interview.get("session") or {}
        report = interview.get("report") or {}
        history.append(
            {
                "interview_id": str(interview["_id"]),
                "job_id": interview.get("job_id"),
                "mode": interview.get("mode"),
                "report_status": report_jobs.report_state(interview),
                "title": session.get("interview_title", "Untitled Interview"),
                "difficulty": session.get("difficulty", "Medium"),
                "score": report.get("overall_score"),
                "status": interview.get("status", "created"),
                "questions": session.get("total_questions", 0),
                "duration": session.get("estimated_duration", 0),
                "categories": session.get("categories", []),
                "instructions": session.get("instructions", []),
                "created_at": interview.get("created_at"),
            }
        )
    return history


async def get_interview_report(interview: dict):
    state = report_jobs.report_state(interview)
    if state == "ready":
        return full_report(interview)
    if state:
        # 202: being generated (pending/running) or failed (owner may retry).
        return JSONResponse(
            status_code=202,
            content={"status": state, "attempts": interview.get("report_attempts", 0)},
        )
    raise HTTPException(status_code=404, detail="Report not available yet.")


async def delete_interview_session(interview_id: str, user_id: str | None = None):
    await delete_interview(interview_id)
    if user_id:
        # Keep the skill profile consistent with the user's remaining data.
        await remove_interview_from_profile(user_id, interview_id)
    return {"success": True, "message": "Interview deleted."}


async def get_dashboard_stats(user_id: str):
    interviews = await get_interviews_by_user(user_id)
    scores = [
        i["report"]["overall_score"]
        for i in interviews
        if i.get("completed")
        and isinstance(i.get("report"), dict)
        and i["report"].get("overall_score") is not None
    ]
    if not scores:
        return {"total_interviews": 0, "average_score": 0, "best_score": 0}
    return {
        "total_interviews": len(scores),
        "average_score": round(sum(scores) / len(scores), 2),
        "best_score": max(scores),
    }
