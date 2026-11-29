from fastapi import HTTPException  # type: ignore

from app.core.logger import logger
from app.models.skill_gap import skill_gap_document
from app.repositories.analysis_repository import get_analysis
from app.repositories.job_analysis_repository import get_job_analysis
from app.repositories.resume_repository import get_resume_by_id, get_resume_by_user
from app.repositories.skill_gap_repository import save_skill_gap
from app.services.recommendation_service import generate_recommendations
from app.services.skills import canonical_skill, unique_skills


def normalize_skills(skills: list[str]) -> list[str]:
    """Deduplicate skills by canonical key, keeping readable display names.

    Previously skills were lower-cased with spaces removed ("restapis"); the
    canonical normalizer also understands aliases ("REST", "RESTful APIs")."""
    return unique_skills(skills)


def compare_skills(resume_skills: list[str], job_skills: list[str]) -> dict:
    resume_keys = {canonical_skill(s) for s in resume_skills}
    job_keys = {canonical_skill(s) for s in job_skills}
    return {
        # Display names come from the job description for matched/missing
        # skills and from the resume for extra skills.
        "matched": [s for s in job_skills if canonical_skill(s) in resume_keys],
        "missing": [s for s in job_skills if canonical_skill(s) not in resume_keys],
        "extra": [s for s in resume_skills if canonical_skill(s) not in job_keys],
    }


def calculate_score(matched, required):
    if len(required) == 0:
        return 0
    return round((len(matched) / len(required)) * 100, 2)


async def resolve_resume_id(user_id: str, resume_id: str | None) -> str:
    """Return a resume id owned by the user (explicit or latest)."""
    if resume_id:
        resume = await get_resume_by_id(resume_id)
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found.")
        if resume.get("user_id") != user_id:
            raise HTTPException(status_code=403, detail="Unauthorized.")
        return resume_id
    resume = await get_resume_by_user(user_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return str(resume["_id"])


async def analyze(user_id: str, job_id: str, resume_id: str | None = None):
    resume_id = await resolve_resume_id(user_id, resume_id)

    resume_analysis = await get_analysis(user_id)
    if not resume_analysis:
        raise HTTPException(status_code=404, detail="Resume analysis not found.")

    job_analysis = await get_job_analysis(job_id, user_id)
    if not job_analysis:
        raise HTTPException(status_code=404, detail="Job analysis not found.")

    resume_skills = normalize_skills(resume_analysis["analysis"]["skills"])
    job_skills = normalize_skills(job_analysis["analysis"]["required_skills"])

    comparison = compare_skills(resume_skills, job_skills)
    score = calculate_score(comparison["matched"], job_skills)
    recommendations = await generate_recommendations(comparison["missing"])

    analysis = {
        "match_score": score,
        "matched_skills": comparison["matched"],
        "missing_skills": comparison["missing"],
        "extra_skills": comparison["extra"],
        "recommendations": recommendations.model_dump(),
    }

    await save_skill_gap(
        skill_gap_document(user_id=user_id, job_id=job_id, resume_id=resume_id, analysis=analysis)
    )
    logger.info("Skill gap generated successfully.")
    return analysis
