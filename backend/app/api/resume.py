import re
from pathlib import PureWindowsPath

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile  # type: ignore
from fastapi.concurrency import run_in_threadpool  # type: ignore

from app.core.config import MAX_RESUME_MB
from app.core.dependencies import get_current_user
from app.models.resume import resume_document
from app.repositories.resume_repository import create_resume, get_resume_by_user
from app.services.cloudinary_service import signed_resume_url, upload_resume
from app.services.pdf_parser import extract_text_from_pdf_bytes

# Flow: verify JWT -> validate (extension, content type, size, %PDF magic)
# -> extract text in memory -> upload bytes to Cloudinary -> store in MongoDB.
# No temporary file is written to disk.
from app.services.rate_limit import limit_user

router = APIRouter()

ALLOWED_CONTENT_TYPES = {"application/pdf", "application/x-pdf"}


def safe_filename(name: str | None) -> str:
    """Strip any directory components and unusual characters."""
    base = PureWindowsPath(name or "").name  # handles both / and \ separators
    base = re.sub(r"[^\w.\- ]", "_", base).strip(" .")
    return base[:120] or "resume.pdf"


@router.post("/upload")
async def upload_resume_route(
    file: UploadFile = File(...),
    user=Depends(limit_user("resume_upload")),
):
    filename = safe_filename(file.filename)

    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type.")

    max_bytes = int(MAX_RESUME_MB * 1024 * 1024)
    content = await file.read(max_bytes + 1)

    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File is too large. Maximum size is {MAX_RESUME_MB:g} MB.",
        )

    if not content.startswith(b"%PDF-"):
        raise HTTPException(status_code=400, detail="File is not a valid PDF.")

    try:
        parsed_text = await run_in_threadpool(extract_text_from_pdf_bytes, content)
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read this PDF.")

    if not parsed_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No text found in this PDF. Scanned/image-only resumes are not supported.",
        )

    # Stored privately: no public URL is created.
    storage = await run_in_threadpool(upload_resume, content, filename)

    resume_id = await create_resume(
        resume_document(str(user["_id"]), filename, None, parsed_text, storage=storage)
    )

    # ``file_url`` is kept in the response for older clients; it is null for
    # private files. Use GET /api/resume/file for a signed link.
    return {"success": True, "resume_id": str(resume_id), "file_url": None}


@router.get("/my-resume")
async def get_resume(user=Depends(get_current_user)):
    """Resume metadata only: the extracted text and storage details stay on
    the server."""
    resume = await get_resume_by_user(str(user["_id"]))
    if not resume:
        return None
    return {
        "_id": str(resume["_id"]),
        "file_name": resume.get("file_name"),
        "created_at": resume.get("created_at"),
        "private": bool(resume.get("storage")),
    }


@router.get("/file")
async def get_resume_file(user=Depends(limit_user("resume_file"))):
    """Short-lived link to the signed-in user's latest resume file."""
    resume = await get_resume_by_user(str(user["_id"]))
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    storage = resume.get("storage")
    if storage:
        url, expires_at = signed_resume_url(storage)
        return {"url": url, "expires_at": expires_at, "private": True}

    if resume.get("file_url"):
        # Legacy public file uploaded before private storage existed.
        return {"url": resume["file_url"], "expires_at": None, "private": False}

    raise HTTPException(status_code=404, detail="Resume file not available.")
