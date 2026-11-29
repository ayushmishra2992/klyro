"""Topic engine (M6.5): deterministic, evidence-based topic ranking.

Shared by the Preparation Roadmap (M6.6) and Question Intelligence (M6.7).
No LLM is involved: every topic carries the evidence that put it on the list,
and that evidence is shown to the user verbatim.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone

from fastapi import HTTPException  # type: ignore

from app.repositories.analysis_repository import get_analysis
from app.repositories.job_analysis_repository import get_job_analysis
from app.repositories.skill_gap_repository import get_skill_gap
from app.repositories.skill_profile_repository import get_completed_interviews, get_skill_profile
from app.services.interview_graph.policy import extract_claims
from app.services.skill_profile_service import classify
from app.services.skills import canonical_skill, display_skill

MAX_TOPICS = 10

# Weights -------------------------------------------------------------------
W_MISSING_REQUIRED = 40
W_REQUIRED = 10
W_MISSING_PREFERRED = 15
W_PREFERRED = 5
W_WEAK = 30
W_DECLINING = 20
W_STALE = 10
W_RECURRING_GAP = 10
W_NOT_ASSESSED = 5
W_STRONG = -25
W_CLAIM_UNVERIFIED = 20
W_CLAIM_UNCLEAR = 35
W_CONCEPT_BASE = 15
W_CONCEPT_PER_REPEAT = 5


@dataclass
class TopicInputs:
    role: str = "Software Engineer"
    required_skills: list[str] = field(default_factory=list)
    preferred_skills: list[str] = field(default_factory=list)
    resume_skill_keys: set[str] = field(default_factory=set)
    profile_skills: dict = field(default_factory=dict)  # key -> profile entry
    claims: list[dict] = field(default_factory=list)
    concepts: Counter = field(default_factory=Counter)
    revision: str = ""


def _evidence(kind: str, detail: str) -> dict:
    return {"type": kind, "detail": detail}


def rank_topics(inputs: TopicInputs, now: datetime | None = None, limit: int = MAX_TOPICS) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    topics: dict[str, dict] = {}

    def topic(key: str, title: str, kind: str) -> dict:
        return topics.setdefault(key, {"key": key, "title": title, "kind": kind, "score": 0, "evidence": []})

    def add(t: dict, weight: int, kind: str, detail: str) -> None:
        t["score"] += weight
        t["evidence"].append(_evidence(kind, detail))

    required = {canonical_skill(s): display_skill(s) for s in inputs.required_skills if canonical_skill(s)}
    preferred = {
        canonical_skill(s): display_skill(s)
        for s in inputs.preferred_skills
        if canonical_skill(s) and canonical_skill(s) not in required
    }

    # Job skills ------------------------------------------------------------
    for key, title in {**required, **preferred}.items():
        t = topic(key, title, "skill")
        on_resume = key in inputs.resume_skill_keys
        if key in required:
            if on_resume:
                add(t, W_REQUIRED, "required", "Required by the job description")
            else:
                add(t, W_MISSING_REQUIRED, "missing_required", "Required by the job description and not on your resume")
        else:
            if on_resume:
                add(t, W_PREFERRED, "preferred", "Listed as preferred in the job description")
            else:
                add(t, W_MISSING_PREFERRED, "missing_preferred", "Preferred by the job description and not on your resume")

        entry = inputs.profile_skills.get(key)
        if not entry:
            if key in required:
                add(t, W_NOT_ASSESSED, "not_assessed", "Not assessed in an interview yet")
            continue
        flags = classify(entry, now)
        score = round(entry.get("rolling_score", 0))
        n = len(entry.get("assessments", []))
        if flags["weak"]:
            add(t, W_WEAK, "weak", f"Average {score}/100 across {n} interview answer(s)")
        if flags["declining"]:
            add(t, W_DECLINING, "declining", "Your recent scores are lower than earlier ones")
        if flags["stale"]:
            add(t, W_STALE, "stale", "Not practiced in over 14 days")
        for gap in (entry.get("recurring_gaps") or [])[:2]:
            add(t, W_RECURRING_GAP, "recurring_gap", f"Repeatedly missed: {gap['concept']} ({gap['count']}×)")
        if flags["strong"]:
            add(t, W_STRONG, "strong", f"Already strong: average {score}/100")

    # Resume claims (project defense) ---------------------------------------
    for claim in inputs.claims:
        status = claim.get("status", "unverified")
        if status == "confirmed":
            continue
        title = f"Project: {claim['project']}"
        t = topic(canonical_skill(title), title, "project")
        if status == "needs_clarification":
            add(t, W_CLAIM_UNCLEAR, "claim_unclear", f"Your last answer about “{claim['text']}” needed more detail")
        else:
            add(t, W_CLAIM_UNVERIFIED, "claim_unverified", f"Resume claim not yet discussed: “{claim['text']}”")

    # Concepts the evaluator repeatedly suggested learning ------------------
    for concept, count in inputs.concepts.most_common():
        if count < 2:
            break
        key = canonical_skill(concept)
        if not key or key in topics:
            continue
        t = topic(key, display_skill(concept), "concept")
        add(
            t,
            W_CONCEPT_BASE + W_CONCEPT_PER_REPEAT * count,
            "suggested_concept",
            f"Suggested as a concept to learn in {count} of your answers",
        )

    ranked = [t for t in topics.values() if t["score"] > 0]
    ranked.sort(key=lambda t: (-t["score"], t["title"].lower()))
    return ranked[:limit]


async def gather_inputs(user_id: str, job_id: str) -> TopicInputs:
    resume = await get_analysis(user_id)
    job = await get_job_analysis(job_id, user_id)
    if not resume or not job:
        raise HTTPException(
            status_code=404,
            detail="Analyze your resume and this job description first.",
        )
    gap = await get_skill_gap(user_id, job_id)
    profile = await get_skill_profile(user_id)
    interviews = await get_completed_interviews(user_id)

    # Claim status from the latest completed interview for this job.
    claims = extract_claims(resume["analysis"])
    latest_for_job = next((i for i in reversed(interviews) if i.get("job_id") == job_id), None)
    if latest_for_job:
        seen = {
            (c["project"], c["text"]): c.get("status", "unverified")
            for c in (latest_for_job.get("state") or {}).get("claims", [])
        }
        for c in claims:
            c["status"] = seen.get((c["project"], c["text"]), c["status"])

    concepts: Counter = Counter()
    for interview in interviews:
        for q in interview.get("questions", []):
            for concept in (q.get("evaluation") or {}).get("concepts_to_learn") or []:
                concepts[concept.strip()] += 1

    analysis = job["analysis"]
    revision = "|".join(
        [
            str((profile or {}).get("revision", 0)),
            str((gap or {}).get("_id", "")),
            str(job.get("_id", "")),
            str(resume.get("created_at", "")),
            str(sum(1 for i in interviews if i.get("job_id") == job_id)),
        ]
    )
    return TopicInputs(
        role=analysis.get("title") or "Software Engineer",
        required_skills=analysis.get("required_skills") or [],
        preferred_skills=analysis.get("preferred_skills") or [],
        resume_skill_keys={canonical_skill(s) for s in resume["analysis"].get("skills") or []},
        profile_skills=(profile or {}).get("skills") or {},
        claims=claims,
        concepts=concepts,
        revision=revision,
    )
