import asyncio
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI  # type: ignore
from fastapi.middleware.cors import CORSMiddleware  # type: ignore

from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.interview import router as interview_router
from app.api.job import router as job_router
from app.api.job_analysis import router as job_analysis_router
from app.api.resume import router as resume_router
from app.api.resume_analysis import router as analysis_router
from app.api.roadmap import router as roadmap_router
from app.api.skill_gap import router as skill_gap_router
from app.api.skills import router as skills_router
from app.api.user import router as user_router
from app.core.config import (
    APP_NAME,
    CORS_ORIGINS,
    ENABLE_API_DOCS,
    ENABLE_DEBUG_ROUTES,
    ENSURE_INDEXES,
    IS_PRODUCTION,
    MAX_JSON_KB,
    MAX_REQUEST_MB,
    REPORT_WORKER_ENABLED,
    REPORT_WORKER_POLL_SECONDS,
    assert_production_ready,
)
from app.core.middleware import (
    BodySizeLimitMiddleware,
    RequestContextMiddleware,
    SecurityHeadersMiddleware,
)
from app.database.indexes import ensure_indexes
from app.services import report_jobs
from app.services.rate_limit import global_limit

# Refuse to start in production with unsafe settings (weak secrets, open CORS...).
assert_production_ready()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if ENSURE_INDEXES:
        await ensure_indexes()
    stop = asyncio.Event()
    worker = None
    if REPORT_WORKER_ENABLED:
        # M8.4: background report generation (safe with several instances).
        worker = asyncio.create_task(report_jobs.worker_loop(stop, REPORT_WORKER_POLL_SECONDS))
    try:
        yield
    finally:
        stop.set()
        if worker:
            await asyncio.wait_for(worker, timeout=30)


app = FastAPI(
    title=APP_NAME,
    lifespan=lifespan,
    # App-wide per-IP safety net (rate_limit.global_limit; health exempt).
    dependencies=[Depends(global_limit)],
    # Interactive docs are off in production unless ENABLE_API_DOCS=true.
    docs_url="/docs" if ENABLE_API_DOCS else None,
    redoc_url="/redoc" if ENABLE_API_DOCS else None,
    openapi_url="/openapi.json" if ENABLE_API_DOCS else None,
)

# Middleware runs outermost-last-added: request context -> security headers ->
# CORS -> body size limit -> routes.
app.add_middleware(
    BodySizeLimitMiddleware,
    max_bytes=int(MAX_REQUEST_MB * 1024 * 1024),
    max_json_bytes=MAX_JSON_KB * 1024,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-CSRF-Token", "X-Request-ID"],
    expose_headers=["X-Request-ID", "Retry-After"],
)
app.add_middleware(SecurityHeadersMiddleware, hsts=IS_PRODUCTION)
app.add_middleware(RequestContextMiddleware)

app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api/auth", tags=["Auth"])
app.include_router(user_router, prefix="/api/users", tags=["Users"])
app.include_router(resume_router, prefix="/api/resume", tags=["Resume"])
app.include_router(analysis_router, prefix="/api/resume", tags=["Resume Analysis"])
app.include_router(job_router, prefix="/api/job", tags=["Job Description"])
app.include_router(job_analysis_router, prefix="/api/job", tags=["Job Analysis"])
app.include_router(skill_gap_router, prefix="/api/job", tags=["Skill Gap"])
app.include_router(interview_router, prefix="/api/interview", tags=["Interview"])
app.include_router(skills_router, prefix="/api/skills", tags=["Skills"])
app.include_router(roadmap_router, prefix="/api/roadmap", tags=["Roadmap"])

if ENABLE_DEBUG_ROUTES:
    from app.api.test_llm import router as test_llm_router

    app.include_router(test_llm_router, prefix="/api/test_llm", tags=["Testing"])

# Error code guide:
# 400 invalid request | 401 unauthenticated | 403 not owner | 404 not found
# 409 conflict/duplicate | 413 too large | 502 AI provider failed
# 503 dependency not configured/unavailable
