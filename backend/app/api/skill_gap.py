from fastapi import APIRouter, Depends, HTTPException  # type: ignore

from app.core.dependencies import get_current_user
from app.repositories.job_repository import get_owned_job
from app.repositories.skill_gap_repository import get_skill_gap
from app.services.skill_gap_service import analyze
from app.services.rate_limit import limit_user

router = APIRouter()


@router.post("/skill-gap/{job_id}")
async def skill_gap(
    job_id: str,
    resume_id: str | None = None,
    user=Depends(limit_user("ai_analysis")),
):
    # ``user_id`` used to be a query parameter; it is now taken from the token.
    # Older clients that still send it are tolerated (the value is ignored).
    user_id = str(user["_id"])
    await get_owned_job(job_id, user_id)
    return await analyze(user_id=user_id, job_id=job_id, resume_id=resume_id)


@router.get("/skill-gap/{job_id}")
async def latest_skill_gap(job_id: str, user=Depends(get_current_user)):
    user_id = str(user["_id"])
    await get_owned_job(job_id, user_id)
    gap = await get_skill_gap(user_id, job_id)
    if not gap:
        raise HTTPException(status_code=404, detail="Skill gap analysis not found.")
    return gap["analysis"]
