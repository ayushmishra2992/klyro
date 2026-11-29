from fastapi import HTTPException  # type: ignore

from app.core.logger import logger
from app.repositories.interview_repository import get_interview_session, save_report
from app.schemas.interview_report import InterviewReport
from app.services import llm_service
from app.services.prompts import report_prompt
from app.services.communication import summarise as summarise_communication
from app.services.skill_profile_service import update_skill_profile


def project_claims_summary(interview: dict) -> list[dict]:
    """Resume claims discussed in the interview, with explicit provenance:

    * ``text`` / ``source: resume``      -- what the resume says (unverified)
    * ``evidence`` (candidate_confirmed) -- what the candidate said themselves
    * ``assessment`` (ai_inference)      -- the AI's reading of that evidence
    """
    state = interview.get("state") or {}
    discussed = {q.get("claim_id") for q in interview.get("questions", []) if q.get("claim_id")}
    return [
        {
            "project": c["project"],
            "claim": c["text"],
            "category": c.get("category"),
            "source": c.get("source", "resume"),
            "status": c.get("status", "unverified"),
            "evidence": c.get("evidence") or [],
            "assessment": c.get("assessment"),
        }
        for c in state.get("claims", [])
        if c.get("id") in discussed
    ]


async def generate_report(interview_id: str):
    interview = await get_interview_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    # Idempotent: never regenerate (or re-bill) an existing report, but still
    # run the follow-up steps -- a retry after a crash between saving the
    # report and updating the profile must finish the job.
    if interview.get("report"):
        await _after_report(interview_id)
        return interview["report"]

    total_questions = len(interview["questions"])
    if total_questions == 0:
        raise HTTPException(status_code=400, detail="Interview contains no questions.")

    overall_score = round((interview["overall_score"] / (total_questions * 10)) * 100, 2)

    evaluation_summary = ""
    for question in interview["questions"]:
        evaluation = question.get("evaluation")
        if evaluation is None:
            continue
        evaluation_summary += f"""
Skill:
{question["skill"]}

Score:
{evaluation["score"]}/10

Strengths:
{", ".join(evaluation["strengths"])}

Missing Points:
{", ".join(evaluation["missing_points"])}

Feedback:
{evaluation["feedback"]}

---------------------------------------
"""

    prompt = report_prompt(overall_score=overall_score, evaluation_summary=evaluation_summary)
    logger.info("Generating final report | interview=%s", interview_id)
    report = await llm_service.invoke_structured(InterviewReport, prompt, purpose="report")

    report_data = report.model_dump()
    report_data["overall_score"] = overall_score
    report_data["total_questions"] = total_questions
    report_data["duration"] = interview["session"]["estimated_duration"]
    report_data["mode"] = interview.get("mode")
    report_data["project_claims"] = project_claims_summary(interview)
    report_data["skill_scores"] = [
        {"name": q["skill"], "score": q["evaluation"]["score"] * 10}
        for q in interview["questions"]
        if q.get("evaluation")
    ]

    await save_report(interview_id, report_data)
    logger.info("Final report saved | interview=%s", interview_id)
    await _after_report(interview_id)
    return report_data


async def _after_report(interview_id: str) -> None:
    """Skill profile + roadmap reassessment. Both are idempotent per interview."""
    completed = await get_interview_session(interview_id)
    if completed:
        await update_skill_profile(completed)
        # Reassess roadmap topics the user marked done (never raises).
        from app.services.roadmap_service import after_interview

        await after_interview(completed)


def report_questions(interview: dict) -> list[dict]:
    """Per-question detail for the report page, built from the interview
    document (not duplicated into the stored report)."""
    return [
        {
            "question_number": q["question_number"],
            "skill": q.get("skill"),
            "topic": q.get("topic"),
            "kind": q.get("kind"),
            "rationale": q.get("rationale"),
            "difficulty": q.get("difficulty"),
            "question": q.get("question"),
            "answer": q.get("answer"),
            "answer_meta": q.get("answer_meta"),
            "evaluation": q.get("evaluation"),
        }
        for q in interview.get("questions", [])
    ]


def full_report(interview: dict) -> dict:
    """Stored report plus per-question detail and claim provenance."""
    report = dict(interview["report"])
    report["questions"] = report_questions(interview)
    report.setdefault("project_claims", project_claims_summary(interview))
    report.setdefault("mode", interview.get("mode"))
    # Derived on read so older reports get it too (no duplicated storage).
    report["communication_summary"] = summarise_communication(interview.get("questions", []))
    return report
