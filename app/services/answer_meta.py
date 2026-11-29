"""Validation for the optional browser timing metadata sent with an answer.

The browser's speech recognition gives text only, so the client timestamps
transcript changes itself. Values are approximate. Invalid or oversized
metadata is dropped (never fails the answer); lists are capped.
"""
import json
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, ValidationError

from app.core.config import MAX_ANSWER_META_KB
from app.core.logger import logger

MAX_SEGMENTS = 200
MAX_PAUSES = 100
MAX_MS = 30 * 60 * 1000  # 30 minutes


class Pause(BaseModel):
    at_ms: int = Field(ge=0, le=MAX_MS)
    length_ms: int = Field(ge=0, le=MAX_MS)


class Segment(BaseModel):
    t_ms: int = Field(ge=0, le=MAX_MS)
    text: str = Field(max_length=500)


class AnswerMeta(BaseModel):
    mode: Literal["voice", "typed"]
    latency_ms: Optional[int] = Field(default=None, ge=0, le=MAX_MS)
    duration_ms: int = Field(ge=0, le=MAX_MS)
    word_count: Optional[int] = Field(default=None, ge=0, le=20000)
    pauses: List[Pause] = Field(default_factory=list)
    segments: List[Segment] = Field(default_factory=list)


def sanitize_answer_meta(raw) -> dict | None:
    """Return validated metadata, or None if absent/invalid/too large."""
    if raw is None:
        return None
    try:
        size = len(json.dumps(raw))
    except (TypeError, ValueError):
        return None
    if size > MAX_ANSWER_META_KB * 1024:
        logger.info("answer_meta dropped: %s bytes over limit", size)
        return None
    if isinstance(raw, dict):
        raw = {
            **raw,
            "segments": (raw.get("segments") or [])[:MAX_SEGMENTS],
            "pauses": (raw.get("pauses") or [])[:MAX_PAUSES],
        }
    try:
        meta = AnswerMeta.model_validate(raw)
    except ValidationError:
        logger.info("answer_meta dropped: invalid")
        return None
    data = meta.model_dump()
    data["segments"].sort(key=lambda s: s["t_ms"])
    data["pauses"].sort(key=lambda p: p["at_ms"])
    return data
