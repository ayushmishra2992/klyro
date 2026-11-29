from fastapi import APIRouter  # type: ignore
from pydantic import BaseModel

from app.services import llm_service

# Only mounted when ENABLE_DEBUG_ROUTES=true (see app/main.py).
router = APIRouter()


class Ping(BaseModel):
    reply: str


@router.get("/test")
async def test_llm():
    result = await llm_service.invoke_structured(
        Ping, "Reply with the single word: pong", purpose="debug_ping"
    )
    return {"ok": True, "reply": result.reply}
