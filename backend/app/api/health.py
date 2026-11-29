import os

from fastapi import APIRouter  # type: ignore
from fastapi.responses import JSONResponse  # type: ignore

from app.database.database import db

router = APIRouter()


@router.get("/health")
async def health_check():
    """Liveness: the process is up. Deliberately independent of MongoDB, so a
    database blip does not make the platform restart a healthy container."""
    return {"status": "healthy"}


@router.get("/ready")
async def readiness_check():
    """Readiness: can this instance serve traffic? Reports which integrations
    are configured as booleans only -- never values or schema details."""
    try:
        await db.command("ping")
        database = "ok"
    except Exception:
        database = "unreachable"

    body = {
        "status": "ready" if database == "ok" else "not_ready",
        "database": database,
        "ai_configured": bool(os.getenv("OPENROUTER_API_KEY") and os.getenv("PRIMARY_MODEL")),
        "storage_configured": all(
            os.getenv(name) for name in ("CLOUDINARY_CLOUD_NAME", "CLOUDINARY_API_KEY", "CLOUDINARY_API_SECRET")
        ),
    }
    return JSONResponse(status_code=200 if database == "ok" else 503, content=body)
