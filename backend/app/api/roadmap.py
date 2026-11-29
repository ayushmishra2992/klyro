from fastapi import APIRouter, Depends  # type: ignore

from app.core.dependencies import get_current_user
from app.repositories.job_repository import get_owned_job
from app.schemas.roadmap import RoadmapStatusUpdate
from app.services import roadmap_service
from app.services.rate_limit import limit_user

router = APIRouter()

# Every route is scoped to the signed-in user and a job they own.


@router.get("/{job_id}")
async def get_roadmap(job_id: str, user=Depends(limit_user("roadmap_read"))):
    """Build on first request; re-rank automatically when the data changed."""
    user_id = str(user["_id"])
    await get_owned_job(job_id, user_id)
    return roadmap_service.public_roadmap(await roadmap_service.get_or_build(user_id, job_id))


@router.post("/{job_id}/refresh")
async def refresh_roadmap(job_id: str, user=Depends(limit_user("roadmap_refresh"))):
    """Re-rank now. The LLM is called only for topics without content."""
    user_id = str(user["_id"])
    await get_owned_job(job_id, user_id)
    return roadmap_service.public_roadmap(await roadmap_service.refresh(user_id, job_id))


@router.patch("/{job_id}/items/{item_id}")
async def update_item(job_id: str, item_id: str, body: RoadmapStatusUpdate, user=Depends(get_current_user)):
    user_id = str(user["_id"])
    await get_owned_job(job_id, user_id)
    roadmap = await roadmap_service.update_status(user_id, job_id, item_id, body.status)
    return roadmap_service.public_roadmap(roadmap)


@router.get("/{job_id}/focus")
async def interview_focus(job_id: str, user=Depends(limit_user("roadmap_read"))):
    """Question Intelligence: topics, why they matter, your history, and
    AI-generated practice questions (labelled; never company-specific)."""
    user_id = str(user["_id"])
    await get_owned_job(job_id, user_id)
    return await roadmap_service.focus_view(user_id, job_id)
