"""Resume file storage on Cloudinary.

New uploads are stored as **authenticated** (private) raw files. They have no
public URL; the owner gets a short-lived signed download link from
``GET /api/resume/file``. Resumes uploaded by the original NextRoundAI code
are public ``upload``-type files and keep working until migrated with
``scripts/migrate_resumes_private.py``.
"""
import io
import os
import re
import time

import cloudinary  # type: ignore
import cloudinary.uploader  # type: ignore
import cloudinary.utils  # type: ignore
from dotenv import load_dotenv
from fastapi import HTTPException  # type: ignore

from app.core.config import CLOUDINARY_FOLDER, SIGNED_URL_TTL_SECONDS

load_dotenv()

PRIVATE_TYPE = "authenticated"
RESOURCE_TYPE = "raw"

_configured = False


def _configure() -> None:
    """Configure Cloudinary lazily so the API can boot without it."""
    global _configured
    if _configured:
        return
    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
    api_key = os.getenv("CLOUDINARY_API_KEY")
    api_secret = os.getenv("CLOUDINARY_API_SECRET")
    if not (cloud_name and api_key and api_secret):
        raise HTTPException(status_code=503, detail="File storage is not configured.")
    cloudinary.config(cloud_name=cloud_name, api_key=api_key, api_secret=api_secret, secure=True)
    _configured = True


def upload_resume(content: bytes, filename: str) -> dict:
    """Upload PDF bytes as a private file. Returns the storage descriptor
    saved on the resume document (no public URL)."""
    _configure()
    result = cloudinary.uploader.upload(
        io.BytesIO(content),
        resource_type=RESOURCE_TYPE,
        type=PRIVATE_TYPE,
        folder=CLOUDINARY_FOLDER,
        filename_override=filename,
        use_filename=True,
        unique_filename=True,
    )
    return {
        "provider": "cloudinary",
        "public_id": result["public_id"],
        "resource_type": result.get("resource_type", RESOURCE_TYPE),
        "type": result.get("type", PRIVATE_TYPE),
        "format": result.get("format") or "",
    }


def signed_resume_url(storage: dict, ttl_seconds: int | None = None) -> tuple[str, int]:
    """Short-lived signed download URL for a private file.

    Returns (url, expires_at_unix). Signing is local; no network call."""
    _configure()
    expires_at = int(time.time()) + int(ttl_seconds or SIGNED_URL_TTL_SECONDS)
    url = cloudinary.utils.private_download_url(
        storage["public_id"],
        storage.get("format") or "",
        resource_type=storage.get("resource_type", RESOURCE_TYPE),
        type=storage.get("type", PRIVATE_TYPE),
        expires_at=expires_at,
        attachment=False,
    )
    return url, expires_at


_PUBLIC_RAW_URL = re.compile(r"/raw/upload/(?:v\d+/)?(?P<public_id>[^?#]+)$")
_CLOUD_NAME = re.compile(r"^https?://res\.cloudinary\.com/(?P<cloud>[^/]+)/")


def cloud_name_from_url(url: str | None) -> str | None:
    """Cloud (account) name in a Cloudinary delivery URL, or None."""
    match = _CLOUD_NAME.match(url or "")
    return match.group("cloud") if match else None


def public_id_from_url(url: str | None) -> str | None:
    """Extract the public id from a legacy public raw delivery URL.

    https://res.cloudinary.com/<cloud>/raw/upload/v123/nextround/resumes/cv.pdf
    -> "nextround/resumes/cv.pdf" (raw public ids include the extension)."""
    if not url:
        return None
    match = _PUBLIC_RAW_URL.search(url)
    return match.group("public_id") if match else None


def make_private(public_id: str) -> dict:
    """Switch a legacy public raw file to authenticated delivery (same id).

    After this the old public URL stops working."""
    _configure()
    result = cloudinary.uploader.rename(
        public_id,
        public_id,
        resource_type=RESOURCE_TYPE,
        type="upload",
        to_type=PRIVATE_TYPE,
        overwrite=False,
    )
    return {
        "provider": "cloudinary",
        "public_id": result.get("public_id", public_id),
        "resource_type": RESOURCE_TYPE,
        "type": PRIVATE_TYPE,
        "format": result.get("format") or "",
    }
