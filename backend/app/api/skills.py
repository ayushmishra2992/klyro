from fastapi import APIRouter, Depends  # type: ignore

from app.core.dependencies import get_current_user
from app.repositories.skill_profile_repository import get_skill_profile
from app.services.skill_profile_service import profile_view, recommendations

router = APIRouter()


@router.get("/profile")
async def skill_profile(user=Depends(get_current_user)):
    """The signed-in user's skill profile (strong / weak / improving / stale)."""
    return profile_view(await get_skill_profile(str(user["_id"])))


@router.get("/recommendations")
async def skill_recommendations(user=Depends(get_current_user)):
    """Evidence-based practice recommendations from past assessments."""
    return {"recommendations": recommendations(await get_skill_profile(str(user["_id"])))}
