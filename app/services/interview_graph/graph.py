"""LangGraph workflow for one interview turn.

    START ─┬─> evaluate ─┐
           └─────────────┴─> sync_state ─> decide ─┬─> ask_question ─> END
                                                   └─> report ───────> END

* ``evaluate``     -- LLM call #1: evaluate the submitted answer (skipped when
                      only the next question is requested).
* ``sync_state``   -- deterministic: build state for legacy sessions and fold
                      every evaluated-but-unapplied answer into it (idempotent).
* ``decide``       -- deterministic policy: follow-up / next topic / project
                      defense / finish (see ``policy.decide``).
* ``ask_question`` -- LLM call #2: phrase the question, then append it
                      atomically (concurrent requests cannot add two).
* ``report``       -- final report (idempotent).

Interview state is persisted in ``interview_sessions.state`` rather than a
LangGraph checkpointer, so MongoDB stays the single source of truth.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, TypedDict

from fastapi import HTTPException  # type: ignore
from langgraph.graph import END, START, StateGraph

from app.core.logger import logger
from app.repositories.analysis_repository import get_analysis
from app.repositories.interview_repository import (
    append_question,
    get_interview_session,
    update_interview_session,
)
from app.repositories.skill_gap_repository import get_skill_gap
from app.schemas.interview_mode import DEFAULT_FOCUS, DEFAULT_MODE
from app.schemas.question import InterviewQuestion
from app.services import llm_service
from app.services.evaluation_service import evaluate_answer
from app.services.interview_graph import policy
from app.services.prompts import adaptive_question_prompt
from app.core.ids import to_object_id
from app.services import report_jobs

RECENT_TURNS = 3


class TurnState(TypedDict, total=False):
    interview_id: str
    evaluate_question: int | None
    evaluation: dict | None
    decision: dict | None
    result: dict | None


def public_question(question: dict) -> dict:
    """Question fields safe to send to the client."""
    return {
        "question_number": question["question_number"],
        "skill": question["skill"],
        "difficulty": question["difficulty"],
        "question": question["question"],
        "kind": question.get("kind"),
        "rationale": question.get("rationale"),
        "topic": question.get("topic"),
    }


async def _load(interview_id: str) -> dict:
    interview = await get_interview_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return interview


async def build_state_for(interview: dict, priority_skills: list[str] | None = None) -> dict:
    """Create interview state from stored analyses (new or legacy sessions)."""
    gap = await get_skill_gap(interview["user_id"], interview["job_id"])
    resume = await get_analysis(interview["user_id"])
    gap_analysis = (gap or {}).get("analysis") or {}
    state = policy.initial_state(
        session=interview.get("session") or {},
        skill_gap=gap_analysis,
        resume_analysis=(resume or {}).get("analysis"),
        mode=interview.get("mode") or DEFAULT_MODE,
        focus=interview.get("focus") or DEFAULT_FOCUS,
        priority_skills=priority_skills,
        asked_skills=[q.get("skill") for q in interview.get("questions", []) if q.get("skill")],
    )
    state["missing_skills"] = gap_analysis.get("missing_skills") or []
    state["priority_skills"] = priority_skills or []
    return state


# ---------------------------------------------------------------- nodes

async def evaluate_node(s: TurnState) -> dict:
    evaluation = await evaluate_answer(s["interview_id"], s["evaluate_question"])
    return {"evaluation": evaluation}


async def sync_state_node(s: TurnState) -> dict:
    interview = await _load(s["interview_id"])
    state = interview.get("state")
    if not state or not state.get("version"):
        state = await build_state_for(interview)
    for question in interview.get("questions", []):
        if question.get("evaluation"):
            policy.apply_evaluation(state, question, question["evaluation"])
    await update_interview_session(s["interview_id"], {"state": state})
    return {}


async def decide_node(s: TurnState) -> dict:
    interview = await _load(s["interview_id"])
    state = interview["state"]
    decision = policy.decide(
        state,
        interview.get("questions", []),
        started_at=interview.get("started_at"),
        missing_skills=state.get("missing_skills"),
        priority_skills=state.get("priority_skills"),
    )
    logger.info(
        "Interview decision | interview=%s route=%s reason=%s",
        s["interview_id"], decision.route, decision.reason,
    )
    return {"decision": decision.to_dict()}


async def ask_question_node(s: TurnState) -> dict:
    interview = await _load(s["interview_id"])
    state = interview["state"]
    decision = policy.Decision(**s["decision"])
    questions = interview.get("questions", [])
    number = len(questions) + 1
    claim = policy.find_claim(state, decision.claim_id)

    recent = [q for q in questions if q.get("answer")][-RECENT_TURNS:]
    covered_display = [q.get("topic") or q.get("skill") for q in questions if q.get("kind") != "follow_up"]

    prompt = adaptive_question_prompt(
        mode=state.get("mode", DEFAULT_MODE),
        kind=decision.route,
        role=(interview.get("session") or {}).get("interview_title", "Software Engineer"),
        difficulty_level=int(state.get("current_difficulty", 3)),
        topic=decision.topic or decision.skill or "General",
        probe=decision.probe,
        claim=claim,
        recent=recent,
        covered_topics=[t for t in covered_display if t],
        number=number,
    )
    generated = await llm_service.invoke_structured(InterviewQuestion, prompt, purpose="question")

    document = {
        "question_number": number,
        "skill": decision.skill or decision.topic or "General",
        "topic": decision.topic,
        "kind": decision.route,
        "parent_question": decision.parent_question,
        "claim_id": decision.claim_id,
        "rationale": decision.rationale,
        "difficulty": policy.difficulty_label(state),
        "difficulty_level": int(state.get("current_difficulty", 3)),
        "question": generated.question.strip(),
        "answer": None,
        "evaluation": None,
        "created_at": datetime.now(timezone.utc),
    }

    if not await append_question(s["interview_id"], document, expected_count=len(questions)):
        # A concurrent request already added the next question; return it and
        # leave the state untouched (that request records its own decision).
        latest = await _load(s["interview_id"])
        return {"result": public_question(latest["questions"][-1])}

    policy.record_question(state, decision)
    await update_interview_session(
        s["interview_id"],
        {"state": state, "current_question": number, "updated_at": datetime.now(timezone.utc)},
    )
    logger.info(
        "Question generated | interview=%s number=%s kind=%s",
        s["interview_id"], number, decision.route,
    )
    return {"result": public_question(document)}


async def report_node(s: TurnState) -> dict:
    # M8.4: the report is generated by the background worker, not in this
    # request. Queueing is idempotent.
    await report_jobs.enqueue(to_object_id(s["interview_id"], "interview ID"))
    interview = await _load(s["interview_id"])
    return {"result": {"completed": True, "report_status": report_jobs.report_state(interview) or "pending"}}


# ---------------------------------------------------------------- graph

def _route_start(s: TurnState) -> str:
    return "evaluate" if s.get("evaluate_question") else "sync_state"


def _route_decision(s: TurnState) -> str:
    return "report" if (s.get("decision") or {}).get("route") == "finish" else "ask_question"


def _build():
    graph = StateGraph(TurnState)
    graph.add_node("evaluate", evaluate_node)
    graph.add_node("sync_state", sync_state_node)
    graph.add_node("decide", decide_node)
    graph.add_node("ask_question", ask_question_node)
    graph.add_node("report", report_node)

    graph.add_conditional_edges(START, _route_start, {"evaluate": "evaluate", "sync_state": "sync_state"})
    graph.add_edge("evaluate", "sync_state")
    graph.add_edge("sync_state", "decide")
    graph.add_conditional_edges("decide", _route_decision, {"ask_question": "ask_question", "report": "report"})
    graph.add_edge("ask_question", END)
    graph.add_edge("report", END)
    return graph.compile()


interview_turn_graph = _build()


async def run_turn(interview_id: str, evaluate_question: int | None = None) -> dict[str, Any]:
    """Run one turn. Returns {"evaluation": dict|None, "result": question|report}."""
    final = await interview_turn_graph.ainvoke(
        {"interview_id": interview_id, "evaluate_question": evaluate_question}
    )
    return {"evaluation": final.get("evaluation"), "result": final["result"]}
