"""Single entry point for all LLM calls (OpenRouter via LangChain).

Every service calls :func:`invoke_structured` instead of building its own
model-fallback loop. Responsibilities:

* model fallback (PRIMARY_MODEL -> FALLBACK_MODEL_1 -> FALLBACK_MODEL_2)
* a per-call timeout (LLM_TIMEOUT_SECONDS)
* one "repair" retry on the same model when the output is malformed
* retry of the whole chain on transient failures (tenacity, see core/retry)
* Pydantic validation of the result
* structured logging of purpose / model / latency only -- never prompts,
  answers or other personal data

Tests replace :func:`_call_model` with a deterministic fake so automated
tests never reach the network.
"""
import asyncio
import os
import time

from dotenv import load_dotenv
from fastapi import HTTPException  # type: ignore
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from app.core.logger import logger
from app.core.retry import retry_llm

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "45"))

MODELS = [
    os.getenv("PRIMARY_MODEL"),
    os.getenv("FALLBACK_MODEL_1"),
    os.getenv("FALLBACK_MODEL_2"),
]
MODELS = [m for m in MODELS if m]

REPAIR_SUFFIX = (
    "\n\nIMPORTANT: Your previous response could not be parsed. Respond ONLY with "
    "a value that matches the requested structured schema exactly. Every required "
    "field must be present with the correct type."
)


class LLMUnavailableError(RuntimeError):
    """Every configured model failed for this request."""


class MalformedOutputError(ValueError):
    """The model returned output that does not satisfy the schema."""


def get_llm(model: str):
    return ChatOpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url=OPENROUTER_BASE_URL,
        model=model,
        temperature=0,
        timeout=LLM_TIMEOUT_SECONDS,
        max_retries=0,  # retries are handled here, not inside the client
    )


async def _call_model(model: str, schema, prompt):
    structured = get_llm(model).with_structured_output(schema)
    return await structured.ainvoke(prompt)


def _validate(schema, result):
    if result is None:
        raise MalformedOutputError("Model returned no structured output.")
    if isinstance(result, schema):
        return result
    if isinstance(result, BaseModel):
        return schema.model_validate(result.model_dump())
    return schema.model_validate(result)


def _is_malformed(exc: Exception) -> bool:
    name = type(exc).__name__
    return isinstance(exc, (MalformedOutputError, ValidationError)) or name in {
        "OutputParserException",
        "JSONDecodeError",
    }


async def _attempt(model: str, schema, prompt):
    result = await asyncio.wait_for(
        _call_model(model, schema, prompt), timeout=LLM_TIMEOUT_SECONDS
    )
    return _validate(schema, result)


@retry_llm()
async def _invoke_chain(schema, prompt, purpose: str):
    last_error: Exception | None = None
    for model in MODELS:
        start = time.perf_counter()
        try:
            try:
                result = await _attempt(model, schema, prompt)
            except Exception as exc:
                if not _is_malformed(exc):
                    raise
                logger.warning(
                    "LLM malformed output, repairing | purpose=%s model=%s", purpose, model
                )
                result = await _attempt(model, schema, f"{prompt}{REPAIR_SUFFIX}")
            logger.info(
                "LLM ok | purpose=%s model=%s latency=%.2fs",
                purpose, model, time.perf_counter() - start,
            )
            return result
        except Exception as exc:
            last_error = exc
            reason = "timeout" if isinstance(exc, asyncio.TimeoutError) else type(exc).__name__
            logger.warning(
                "LLM failed | purpose=%s model=%s error=%s latency=%.2fs",
                purpose, model, reason, time.perf_counter() - start,
            )
    raise LLMUnavailableError(type(last_error).__name__ if last_error else "No models configured.")


async def invoke_structured(schema, prompt, *, purpose: str = "llm"):
    """Call the configured models in order and return a validated ``schema``
    instance.

    Raises HTTP 503 when no provider is configured and HTTP 502 when every
    model fails (after retries)."""
    if not OPENROUTER_API_KEY or not MODELS:
        raise HTTPException(status_code=503, detail="AI provider is not configured.")
    # Per-user daily AI budget (no-op outside user requests).
    from app.services.rate_limit import consume_ai_budget

    await consume_ai_budget()
    try:
        return await _invoke_chain(schema, prompt, purpose)
    except LLMUnavailableError:
        raise HTTPException(
            status_code=502,
            detail="The AI service is temporarily unavailable. Please try again.",
        )
