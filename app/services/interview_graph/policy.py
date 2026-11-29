"""Deterministic interview policy (no I/O, no LLM).

Everything that decides *what happens next* in an interview lives here so it
is predictable, explainable and unit-testable. Only question wording and
answer evaluation are delegated to the LLM.

State shape (stored at ``interview_sessions.state``)::

    {
      "version": 1,
      "mode": "technical",
      "focus": "general",
      "current_topic": str | None,
      "current_difficulty": 1..5,
      "plan": [{"type": "skill"|"project", "topic": str, "claim_id": str|None}],
      "topics_covered": [canonical keys],
      "skills_assessed": {display skill: [scores]},
      "follow_up_depth": int,
      "applied_questions": [question numbers already folded into the state],
      "claims": [{id, project, text, category, source, status, assessment,
                  evidence, evidence_question}],
      "demonstrated_knowledge": [{skill, point, question_number}],
      "strategy_note": str,
      "limits": {max_questions, max_follow_ups_per_topic, max_minutes, min_questions},
    }
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any

from app.services.skills import canonical_skill, display_skill

STATE_VERSION = 1

MODE_CONFIG: dict[str, dict[str, Any]] = {
    # follow_up_below: ask a follow-up when the score is below this value.
    "friendly": {"follow_up_below": 5, "max_depth": 1, "label": "Friendly Interviewer"},
    "technical": {"follow_up_below": 6, "max_depth": 2, "label": "Technical Interviewer"},
    "senior": {"follow_up_below": 7, "max_depth": 2, "label": "Senior Engineer"},
    "pressure": {"follow_up_below": 7, "max_depth": 2, "label": "Pressure Interviewer"},
}

DIFFICULTY_LEVEL = {"easy": 2, "medium": 3, "hard": 4}
LEVEL_LABEL = {1: "Easy", 2: "Easy", 3: "Medium", 4: "Hard", 5: "Hard"}

CLAIM_SKILL = {
    "architecture": "System Design",
    "scale": "System Design",
    "performance": "Performance Optimization",
    "security": "Security",
    "ownership": "Project Ownership",
    "impact": "Project Ownership",
    "other": "Project Experience",
}

MIN_QUESTIONS = 3


def mode_config(mode: str | None) -> dict[str, Any]:
    return MODE_CONFIG.get(mode or "technical", MODE_CONFIG["technical"])


# --------------------------------------------------------------------------
# Initial state
# --------------------------------------------------------------------------

def extract_claims(resume_analysis: dict | None, limit: int = 6) -> list[dict]:
    """Turn resume projects into claim records. Source is always "resume"."""
    claims: list[dict] = []
    projects = (resume_analysis or {}).get("projects_detailed") or []
    for project in projects:
        name = (project.get("name") or "").strip()
        if not name:
            continue
        project_claims = project.get("claims") or []
        if not project_claims:
            # No explicit claim: the project itself is something to discuss.
            summary = project.get("summary") or f"Built {name}"
            project_claims = [{"text": summary, "category": "ownership"}]
        for claim in project_claims:
            text = (claim.get("text") or "").strip()
            if not text:
                continue
            claims.append(
                {
                    "id": f"c{len(claims) + 1}",
                    "project": name,
                    "technologies": project.get("technologies") or [],
                    "contributions": project.get("stated_contributions") or [],
                    "text": text,
                    "category": claim.get("category") or "other",
                    "source": "resume",
                    "status": "unverified",
                    "assessment": None,
                    "evidence": [],
                    "evidence_question": None,
                }
            )
            if len(claims) >= limit:
                return claims
    return claims


def build_plan(
    *,
    missing: list[str],
    matched: list[str],
    claims: list[dict],
    focus: str,
    priority_skills: list[str] | None = None,
) -> list[dict]:
    """Ordered topic queue.

    Priority skills (weak/stale skills from the skill profile) come first,
    then skills the job requires but the resume lacks, then matched skills.
    Project-defense items are interleaved (``general``) or placed first
    (``projects``). Duplicate topics are removed by canonical key.
    """
    skills: list[str] = []
    seen: set[str] = set()
    for name in [*(priority_skills or []), *missing, *matched]:
        key = canonical_skill(name)
        if key and key not in seen:
            seen.add(key)
            skills.append(display_skill(name))

    skill_items = [{"type": "skill", "topic": s, "claim_id": None} for s in skills]

    # At most one claim per project so the interview covers several projects.
    project_items: list[dict] = []
    used_projects: set[str] = set()
    for claim in claims:
        if claim["project"] in used_projects:
            continue
        used_projects.add(claim["project"])
        project_items.append(
            {"type": "project", "topic": f"Project: {claim['project']}", "claim_id": claim["id"]}
        )

    if focus == "projects":
        return project_items[:3] + skill_items + project_items[3:]

    # General: a project deep-dive as the 2nd and 5th primary topics.
    plan = list(skill_items)
    for position, item in zip((1, 4), project_items[:2]):
        plan.insert(min(position, len(plan)), item)
    return plan


def initial_state(
    *,
    session: dict,
    skill_gap: dict | None,
    resume_analysis: dict | None,
    mode: str,
    focus: str,
    priority_skills: list[str] | None = None,
    asked_skills: list[str] | None = None,
) -> dict:
    gap = skill_gap or {}
    claims = extract_claims(resume_analysis)
    plan = build_plan(
        missing=gap.get("missing_skills") or [],
        matched=gap.get("matched_skills") or [],
        claims=claims,
        focus=focus,
        priority_skills=priority_skills,
    )
    level = DIFFICULTY_LEVEL.get(str(session.get("difficulty", "Medium")).lower(), 3)
    total = int(session.get("total_questions") or 5)
    minutes = int(session.get("estimated_duration") or 8)

    covered = [canonical_skill(s) for s in (asked_skills or []) if canonical_skill(s)]

    return {
        "version": STATE_VERSION,
        "mode": mode,
        "focus": focus,
        "current_topic": None,
        "current_difficulty": level,
        "plan": plan,
        "topics_covered": covered,
        "skills_assessed": {},
        "follow_up_depth": 0,
        "applied_questions": [],
        "claims": claims,
        "demonstrated_knowledge": [],
        "strategy_note": "",
        "limits": {
            "max_questions": total,
            "max_follow_ups_per_topic": mode_config(mode)["max_depth"],
            # Generous: real latency (TTS + AI) exceeds the session estimate.
            "max_minutes": max(10, minutes * 2),
            "min_questions": min(MIN_QUESTIONS, total),
        },
    }


# --------------------------------------------------------------------------
# Applying an evaluated answer
# --------------------------------------------------------------------------

def find_claim(state: dict, claim_id: str | None) -> dict | None:
    if not claim_id:
        return None
    return next((c for c in state.get("claims", []) if c["id"] == claim_id), None)


def apply_evaluation(state: dict, question: dict, evaluation: dict) -> dict:
    """Fold one evaluated answer into the state. Idempotent per question."""
    number = question["question_number"]
    if number in state.setdefault("applied_questions", []):
        return state

    score = int(evaluation.get("score", 0))
    skill = display_skill(question.get("skill") or "")
    if skill:
        state.setdefault("skills_assessed", {}).setdefault(skill, []).append(score)

    # Difficulty adapts to demonstrated performance.
    level = int(state.get("current_difficulty", 3))
    if score >= 8:
        level = min(5, level + 1)
    elif score <= 4:
        level = max(1, level - 1)
    state["current_difficulty"] = level

    # Only strengths the evaluator attributed to the answer are recorded.
    for point in (evaluation.get("strengths") or [])[:2]:
        state.setdefault("demonstrated_knowledge", []).append(
            {"skill": skill, "point": point, "question_number": number}
        )

    claim = find_claim(state, question.get("claim_id"))
    assessment = evaluation.get("claim_assessment")
    if claim and assessment:
        claim["assessment"] = {"label": assessment, "source": "ai_inference", "question_number": number}
        details = [d for d in (evaluation.get("confirmed_details") or []) if d]
        if details:
            # Facts the candidate explicitly stated in their own answer.
            claim["evidence"].extend({"text": d, "source": "candidate_confirmed", "question_number": number} for d in details)
        if assessment == "supported":
            claim["status"] = "confirmed"
            claim["evidence_question"] = number
        elif assessment in ("partially_supported", "needs_clarification"):
            claim["status"] = "needs_clarification"
        elif claim["status"] == "unverified":
            claim["status"] = "discussed"

    state["applied_questions"].append(number)
    return state


# --------------------------------------------------------------------------
# Deciding the next step
# --------------------------------------------------------------------------

@dataclass
class Decision:
    route: str  # "follow_up" | "next_topic" | "project_defense" | "finish"
    topic: str | None = None
    skill: str | None = None
    probe: str | None = None
    claim_id: str | None = None
    parent_question: int | None = None
    plan_index: int | None = None
    rationale: str = ""
    reason: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _elapsed_minutes(started_at: Any, now: datetime) -> float | None:
    if not isinstance(started_at, datetime):
        return None
    if started_at.tzinfo is None:
        started_at = started_at.replace(tzinfo=timezone.utc)
    return (now - started_at).total_seconds() / 60


def _skill_rationale(topic: str, missing: set[str], priority: set[str]) -> str:
    key = canonical_skill(topic)
    if key in priority:
        return f"{topic} has been a weaker or less-practiced area in your previous interviews."
    if key in missing:
        return f"The job asks for {topic}, and it isn't on your resume yet."
    return f"The job asks for {topic}, which is on your resume."


def decide(
    state: dict,
    questions: list[dict],
    *,
    now: datetime | None = None,
    started_at: Any = None,
    missing_skills: list[str] | None = None,
    priority_skills: list[str] | None = None,
) -> Decision:
    now = now or datetime.now(timezone.utc)
    limits = state.get("limits", {})
    max_q = int(limits.get("max_questions", 5))
    min_q = int(limits.get("min_questions", MIN_QUESTIONS))
    count = len(questions)

    if count >= max_q:
        return Decision("finish", reason="question limit reached")

    elapsed = _elapsed_minutes(started_at, now)
    if elapsed is not None and elapsed > limits.get("max_minutes", 16) and count >= min_q:
        return Decision("finish", reason="time limit reached")

    cfg = mode_config(state.get("mode"))
    last = questions[-1] if questions else None
    remaining = max_q - count

    # 1) Follow up on a weak or unclear answer (bounded depth).
    if last and last.get("evaluation"):
        ev = last["evaluation"]
        score = int(ev.get("score", 0))
        probe = ev.get("follow_up_focus") or next(iter(ev.get("missing_points") or []), None)
        claim = find_claim(state, last.get("claim_id"))
        claim_unclear = bool(claim and claim.get("status") == "needs_clarification")
        depth = int(state.get("follow_up_depth", 0))
        max_depth = int(limits.get("max_follow_ups_per_topic", cfg["max_depth"]))

        if probe and depth < max_depth and remaining > 1 and (score < cfg["follow_up_below"] or claim_unclear):
            rationale = (
                f"Follow-up: your previous answer didn't fully cover {probe}."
                if not claim_unclear
                else f"Follow-up: clarifying your resume claim about {claim['project']}."
            )
            return Decision(
                "follow_up",
                topic=last.get("topic") or last.get("skill"),
                skill=last.get("skill"),
                probe=probe,
                claim_id=last.get("claim_id"),
                parent_question=last["question_number"],
                rationale=rationale,
                reason=f"score {score} below {cfg['follow_up_below']}" if not claim_unclear else "claim unclear",
            )

    # 2) Next uncovered topic from the plan.
    covered = set(state.get("topics_covered", []))
    missing = {canonical_skill(s) for s in (missing_skills or [])}
    priority = {canonical_skill(s) for s in (priority_skills or [])}

    for index, item in enumerate(state.get("plan", [])):
        key = canonical_skill(item["topic"])
        if key in covered:
            continue
        if item["type"] == "project":
            claim = find_claim(state, item.get("claim_id"))
            if not claim:
                continue
            return Decision(
                "project_defense",
                topic=item["topic"],
                skill=CLAIM_SKILL.get(claim["category"], "Project Experience"),
                claim_id=claim["id"],
                plan_index=index,
                rationale=f"From your resume: {claim['project']} — {claim['text']}",
            )
        return Decision(
            "next_topic",
            topic=item["topic"],
            skill=item["topic"],
            plan_index=index,
            rationale=_skill_rationale(item["topic"], missing, priority),
        )

    return Decision("finish", reason="all planned topics covered")


def record_question(state: dict, decision: Decision) -> dict:
    """Update state after a question for ``decision`` was successfully added."""
    if decision.route == "follow_up":
        state["follow_up_depth"] = int(state.get("follow_up_depth", 0)) + 1
    else:
        state["follow_up_depth"] = 0
        key = canonical_skill(decision.topic or "")
        if key and key not in state.setdefault("topics_covered", []):
            state["topics_covered"].append(key)
    state["current_topic"] = decision.topic
    state["strategy_note"] = decision.reason or decision.route
    return state


def difficulty_label(state: dict) -> str:
    return LEVEL_LABEL.get(int(state.get("current_difficulty", 3)), "Medium")
