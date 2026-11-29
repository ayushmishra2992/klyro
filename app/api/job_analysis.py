from fastapi import APIRouter, Depends  # type: ignore

from app.core.dependencies import get_current_user
from app.models.job_analysis import job_analysis_document
from app.repositories.job_analysis_repository import save_job_analysis
from app.repositories.job_repository import get_owned_job
from app.services.job_analyzer import analyze_job_description
from app.services.rate_limit import limit_user

router = APIRouter()


@router.post("/analyze/{job_id}")
async def analyze_job(job_id: str, user=Depends(limit_user("ai_analysis"))):
    user_id = str(user["_id"])
    job = await get_owned_job(job_id, user_id)

    analysis = await analyze_job_description(job["jd_text"])

    analysis_id = await save_job_analysis(
        job_analysis_document(user_id, job_id, analysis.model_dump())
    )
    return {"analysis_id": str(analysis_id), "analysis": analysis}
