import os

from fastapi import HTTPException  # type: ignore
from tenacity import (
    retry,
    retry_if_not_exception_type,
    stop_after_attempt,
    wait_exponential,
)


def retry_llm():
    """Retry transient failures of a pure LLM call.

    HTTP errors raised deliberately by our own code (404, 409, ...) are never
    retried. Only apply this decorator to functions that do not write to the
    database, so a retry can never duplicate a write.
    """
    return retry(
        stop=stop_after_attempt(int(os.getenv("LLM_RETRY_ATTEMPTS", "3"))),
        wait=wait_exponential(
            multiplier=float(os.getenv("LLM_RETRY_MULTIPLIER", "1")),
            min=float(os.getenv("LLM_RETRY_MIN_WAIT", "2")),
            max=float(os.getenv("LLM_RETRY_MAX_WAIT", "8")),
        ),
        retry=retry_if_not_exception_type(HTTPException),
        reraise=True,
    )
