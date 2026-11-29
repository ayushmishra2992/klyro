"""Personalized Preparation Roadmap (M6.6) and Question Intelligence (M6.7).

One document per (user, job) in ``roadmaps``::

    {user_id, job_id, role, inputs_revision, stale, generated_at, updated_at,
     prompt_version,
     items: [{id, topic_key, title, kind, order, ranked, why: [evidence],
              activities[], practice_questions[], content_source,
              status: todo|in_progress|done|verified, status_history[], updated_at}],
     next_reassessment: {"type": "next_interview", "topics": [titles]}}

* Topic selection and order: deterministic topic engine (no LLM).
* One LLM call writes activities/practice questions for topics that have
  none yet (first build, or new topics after a re-rank).
* Statuses survive re-ranking. Done items are reassessed by the next
  completed interview for the job: verified, or back to todo with evidence.
"""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException  # type: ignore

from app.core.logger import logger
from app.repositories.roadmap_repository import get_roadmap, mark_roadmaps_stale, save_roadmap
from app.repositories.skill_profile_repository import get_completed_interviews
from app.schemas.roadmap import RoadmapContent
from app.services import llm_service
from app.services.prompts import PROMPT_VERSIONS, roadmap_prompt
from app.services.skills import canonical_skill
from app.services.topic_engine import gather_inputs, rank_topics

KEEP_WHEN_UNRANKED = {"in_progress", "done", "verified"}
VERIFY_AT = 7  # average score (0-10) needed to verify a "done" topic
HISTORY_LIMIT = 5


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _fallback_content(topic: dict) -> dict:
    """Used only if the model omitted a topic: grounded in the evidence."""
    details = [e["detail"] for e in topic["evidence"]]
    return {
        "activities": [f"Address this: {d}" for d in details[:3]],
        "practice_questions": [],
        "content_source": "evidence_only",
    }


async def _generate_content(role: str, topics: list[dict]) -> dict[str, dict]:
    if not topics:
        return {}
    result = await llm_service.invoke_structured(
        RoadmapContent, roadmap_prompt(role=role, topics=topics), purpose="roadmap"
    )
    by_key = {}
    for item in result.items:
        by_key[item.topic_key] = {
            "activities": [a.strip() for a in item.activities if a.strip()][:4],
            "practice_questions": [q.strip() for q in item.practice_questions if q.strip()][:3],
            "content_source": "ai_generated",
        }
    return {t["key"]: by_key.get(t["key"]) or _fallback_content(t) for t in topics}


def _new_item(topic: dict, order: int, content: dict) -> dict:
    return {
        "id": topic["key"],
        "topic_key": topic["key"],
        "title": topic["title"],
        "kind": topic["kind"],
        "order": order,
        "ranked": True,
        "why": topic["evidence"],
        "activities": content["activities"],
        "practice_questions": content["practice_questions"],
        "content_source": content["content_source"],
        "status": "todo",
        "status_history": [],
        "updated_at": _now(),
    }


def _next_reassessment(items: list[dict]) -> dict:
    return {
        "type": "next_interview",
        "topics": [i["title"] for i in items if i["status"] == "done"],
    }


async def _rebuild(user_id: str, job_id: str, existing: dict | None) -> dict:
    inputs = await gather_inputs(user_id, job_id)
    topics = rank_topics(inputs)
    old = {i["id"]: i for i in (existing or {}).get("items", [])}

    missing_content = [t for t in topics if t["key"] not in old or not old[t["key"]].get("activities")]
    content = await _generate_content(inputs.role, missing_content)

    items: list[dict] = []
    for order, topic in enumerate(topics, start=1):
        previous = old.pop(topic["key"], None)
        # Fresh ranking evidence, plus the latest reassessment notes so the
        # user can still see why a "done" topic came back.
        reassessed = [e for e in (previous or {}).get("why", []) if e.get("type") == "reassessed"][-2:]
        if previous and previous.get("activities"):
            previous.update(
                {
                    "title": topic["title"],
                    "kind": topic["kind"],
                    "order": order,
                    "ranked": True,
                    "why": [*topic["evidence"], *reassessed],
                }
            )
            items.append(previous)
        else:
            item = _new_item(topic, order, content[topic["key"]])
            if previous:  # keep user progress even if content had to be regenerated
                item["status"] = previous.get("status", "todo")
                item["status_history"] = previous.get("status_history", [])
            items.append(item)

    # Topics that dropped out of the ranking stay only if the user started them.
    for leftover in old.values():
        if leftover.get("status") in KEEP_WHEN_UNRANKED:
            leftover.update({"ranked": False, "order": len(items) + 1})
            items.append(leftover)

    roadmap = {
        "user_id": user_id,
        "job_id": job_id,
        "role": inputs.role,
        "inputs_revision": inputs.revision,
        "stale": False,
        "generated_at": (existing or {}).get("generated_at") or _now(),
        "updated_at": _now(),
        "prompt_version": PROMPT_VERSIONS["roadmap"],
        "items": items,
        "next_reassessment": _next_reassessment(items),
    }
    await save_roadmap(roadmap)
    logger.info(
        "Roadmap built | job=%s items=%s new_content=%s", job_id, len(items), len(missing_content)
    )
    return roadmap


def public_roadmap(roadmap: dict) -> dict:
    items = sorted(roadmap["items"], key=lambda i: i["order"])
    done = sum(1 for i in items if i["status"] in ("done", "verified"))
    return {
        "job_id": roadmap["job_id"],
        "role": roadmap.get("role"),
        "updated_at": roadmap.get("updated_at"),
        "progress": {"done": done, "total": len(items)},
        "next_reassessment": roadmap.get("next_reassessment"),
        "items": [
            {k: i.get(k) for k in (
                "id", "title", "kind", "order", "ranked", "why", "activities",
                "practice_questions", "content_source", "status", "updated_at",
            )}
            for i in items
        ],
    }


async def get_or_build(user_id: str, job_id: str) -> dict:
    """First request builds the roadmap; later requests re-rank only when the
    underlying data changed (new interview, new analysis, profile update)."""
    existing = await get_roadmap(user_id, job_id)
    if existing is None:
        return await _rebuild(user_id, job_id, None)
    inputs = await gather_inputs(user_id, job_id)
    if existing.get("stale") or existing.get("inputs_revision") != inputs.revision:
        return await _rebuild(user_id, job_id, existing)
    return existing


async def refresh(user_id: str, job_id: str) -> dict:
    return await _rebuild(user_id, job_id, await get_roadmap(user_id, job_id))


async def update_status(user_id: str, job_id: str, item_id: str, status: str) -> dict:
    roadmap = await get_roadmap(user_id, job_id)
    if not roadmap:
        raise HTTPException(status_code=404, detail="Roadmap not found.")
    item = next((i for i in roadmap["items"] if i["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Roadmap item not found.")
    if item["status"] != status:
        item["status_history"].append({"from": item["status"], "to": status, "at": _now(), "by": "user"})
        item["status"] = status
        item["updated_at"] = _now()
    roadmap["next_reassessment"] = _next_reassessment(roadmap["items"])
    roadmap["updated_at"] = _now()
    await save_roadmap(roadmap)
    return roadmap


def _scores_by_topic(interview: dict) -> dict[str, list[int]]:
    scores: dict[str, list[int]] = {}
    for q in interview.get("questions", []):
        ev = q.get("evaluation")
        if not ev:
            continue
        for label in {q.get("skill"), q.get("topic")}:
            key = canonical_skill(label or "")
            if key:
                scores.setdefault(key, []).append(int(ev.get("score", 0)))
    return scores


async def after_interview(interview: dict) -> None:
    """Reassess "done" topics using a completed interview. Never raises."""
    try:
        user_id, job_id = interview["user_id"], interview.get("job_id")
        await mark_roadmaps_stale(user_id)
        roadmap = await get_roadmap(user_id, job_id) if job_id else None
        if not roadmap:
            return
        scores = _scores_by_topic(interview)
        when = _now()
        changed = False
        for item in roadmap["items"]:
            if item["status"] != "done" or item["topic_key"] not in scores:
                continue
            values = scores[item["topic_key"]]
            avg = round(sum(values) / len(values), 1)
            new_status = "verified" if avg >= VERIFY_AT else "todo"
            item["why"] = [
                *item.get("why", []),
                {
                    "type": "reassessed",
                    "detail": f"Reassessed in your interview on {when:%d %b %Y}: averaged {avg}/10"
                    + (" — verified" if new_status == "verified" else " — needs more practice"),
                },
            ]
            item["status_history"].append({"from": "done", "to": new_status, "at": when, "by": "reassessment"})
            item["status"] = new_status
            item["updated_at"] = when
            changed = True
        if changed:
            roadmap["next_reassessment"] = _next_reassessment(roadmap["items"])
            roadmap["updated_at"] = when
            await save_roadmap(roadmap)
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("Roadmap reassessment failed | error=%s", type(exc).__name__)


async def done_topics(user_id: str, job_id: str) -> list[str]:
    """Titles of skill topics the user marked done (to reassess next)."""
    roadmap = await get_roadmap(user_id, job_id)
    return [
        i["title"] for i in (roadmap or {}).get("items", [])
        if i["status"] == "done" and i["kind"] == "skill"
    ]


async def focus_view(user_id: str, job_id: str) -> dict:
    """Question Intelligence: why each topic matters, your own history on it,
    and AI-generated practice questions (never presented as company questions)."""
    roadmap = await get_or_build(user_id, job_id)
    interviews = await get_completed_interviews(user_id)

    history: dict[str, list[dict]] = {}
    for interview in reversed(interviews):  # newest first
        when = interview.get("updated_at") or interview.get("created_at")
        for q in interview.get("questions", []):
            ev = q.get("evaluation")
            if not ev:
                continue
            for label in {q.get("skill"), q.get("topic")}:
                key = canonical_skill(label or "")
                if not key:
                    continue
                bucket = history.setdefault(key, [])
                if len(bucket) < HISTORY_LIMIT and not any(
                    h["interview_id"] == str(interview["_id"]) and h["question_number"] == q["question_number"]
                    for h in bucket
                ):
                    bucket.append(
                        {
                            "interview_id": str(interview["_id"]),
                            "question_number": q["question_number"],
                            "question": q.get("question"),
                            "score": ev.get("score"),
                            "asked_at": when,
                        }
                    )

    topics = []
    for item in sorted(roadmap["items"], key=lambda i: i["order"]):
        if not item.get("ranked", True):
            continue
        topics.append(
            {
                "id": item["id"],
                "title": item["title"],
                "kind": item["kind"],
                "why": item["why"],
                "status": item["status"],
                "history": history.get(item["topic_key"], []),
                "practice_questions": [
                    {"text": text, "source": "ai_generated"} for text in item.get("practice_questions", [])
                ],
            }
        )
    return {"job_id": job_id, "role": roadmap.get("role"), "topics": topics}
