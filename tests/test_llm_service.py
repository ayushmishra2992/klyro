"""Unit tests for the single LLM entry point (no network)."""
import asyncio

import pytest
from fastapi import HTTPException
from pydantic import BaseModel

from app.services import llm_service


class Out(BaseModel):
    value: int


def run(coro):
    return asyncio.run(coro)


@pytest.fixture
def models(monkeypatch):
    monkeypatch.setattr(llm_service, "MODELS", ["m1", "m2"])
    monkeypatch.setattr(llm_service, "OPENROUTER_API_KEY", "k")


def test_uses_primary_model_first(monkeypatch, models):
    calls = []

    async def fake(model, schema, prompt):
        calls.append(model)
        return {"value": 1}

    monkeypatch.setattr(llm_service, "_call_model", fake)
    assert run(llm_service.invoke_structured(Out, "p")).value == 1
    assert calls == ["m1"]


def test_falls_back_to_next_model(monkeypatch, models):
    calls = []

    async def fake(model, schema, prompt):
        calls.append(model)
        if model == "m1":
            raise ConnectionError("down")
        return Out(value=2)

    monkeypatch.setattr(llm_service, "_call_model", fake)
    assert run(llm_service.invoke_structured(Out, "p")).value == 2
    assert calls == ["m1", "m2"]


def test_malformed_output_gets_one_repair_retry_on_same_model(monkeypatch, models):
    prompts = []

    async def fake(model, schema, prompt):
        prompts.append((model, prompt))
        if len(prompts) == 1:
            return {"value": "not-a-number"}
        return {"value": 3}

    monkeypatch.setattr(llm_service, "_call_model", fake)
    assert run(llm_service.invoke_structured(Out, "p")).value == 3
    assert [m for m, _ in prompts] == ["m1", "m1"]
    assert prompts[1][1].endswith(llm_service.REPAIR_SUFFIX)


def test_none_output_is_treated_as_malformed(monkeypatch, models):
    results = iter([None, {"value": 4}])

    async def fake(model, schema, prompt):
        return next(results)

    monkeypatch.setattr(llm_service, "_call_model", fake)
    assert run(llm_service.invoke_structured(Out, "p")).value == 4


def test_timeout_moves_to_next_model(monkeypatch, models):
    monkeypatch.setattr(llm_service, "LLM_TIMEOUT_SECONDS", 0.05)

    async def fake(model, schema, prompt):
        if model == "m1":
            await asyncio.sleep(1)
        return {"value": 5}

    monkeypatch.setattr(llm_service, "_call_model", fake)
    assert run(llm_service.invoke_structured(Out, "p")).value == 5


def test_all_models_failing_returns_502_after_retries(monkeypatch, models):
    calls = []

    async def fake(model, schema, prompt):
        calls.append(model)
        raise ConnectionError("down")

    monkeypatch.setattr(llm_service, "_call_model", fake)
    with pytest.raises(HTTPException) as exc:
        run(llm_service.invoke_structured(Out, "p"))
    assert exc.value.status_code == 502
    # 3 chain attempts x 2 models
    assert len(calls) == 6


def test_not_configured_returns_503(monkeypatch):
    monkeypatch.setattr(llm_service, "OPENROUTER_API_KEY", None)
    with pytest.raises(HTTPException) as exc:
        run(llm_service.invoke_structured(Out, "p"))
    assert exc.value.status_code == 503


def test_failure_logs_do_not_contain_prompt(monkeypatch, models, caplog):
    async def fake(model, schema, prompt):
        raise ConnectionError("down")

    monkeypatch.setattr(llm_service, "_call_model", fake)
    secret = "CANDIDATE-PRIVATE-ANSWER-123"
    with pytest.raises(HTTPException):
        run(llm_service.invoke_structured(Out, f"answer: {secret}", purpose="evaluation"))
    assert secret not in caplog.text
    assert "purpose=evaluation" in caplog.text
