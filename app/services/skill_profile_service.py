"""Persistent skill tracking (Feature 4).

One document per user in ``skill_profiles``::

    {
      user_id, revision, updated_at,
      processed_interviews: [interview ids already folded in],
      skills: {
        "<canonical key>": {
          display_name,
          assessments: [{interview_id, question_number, score (0-10), at, gaps}],
          rolling_score (0-100), trend, last_assessed_at,
          recurring_gaps: [{concept, count}],
        }
      }
    }

The profile is *derived* from evaluations already stored in
``interview_sessions`` (only scores and short gap labels are copied, never
answers or feedback text). Updating is idempotent per interview, and the
whole profile can be rebuilt from interviews at any time (see
``scripts/backfill_skill_profiles.py``).
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from app.core.logger import logger
from app.repositories.skill_profile_repository import get_skill_profile, save_skill_profile
from app.services.skills import canonical_skill, display_skill

ALPHA = 0.5  # weight of the newest interview in the rolling score
STALE_DAYS = 14
STRONG_AT = 75
WEAK_BELOW = 50
TREND_DELTA = 10  # points (0-100) between recent and earlier averages
MAX_ASSESSMENTS = 50


def _utc(value: Any) -> datetime | None:
    if not isinstance(value, datetime):
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def empty_profile(user_id: str) -> dict:
    return {
        "user_id": user_id,
        "revision": 0,
        "processed_interviews": [],
        "skills": {},
        "updated_at": None,
    }


def _interview_points(assessments: list[dict]) -> list[float]:
    """Average score (0-100) per interview, oldest first."""
    order: list[str] = []
    buckets: dict[str, list[int]] = {}
    for a in assessments:
        iid = a["interview_id"]
        if iid not in buckets:
            order.append(iid)
            buckets[iid] = []
        buckets[iid].append(a["score"])
    return [sum(buckets[i]) / len(buckets[i]) * 10 for i in order]


def summarise_skill(entry: dict) -> dict:
    points = _interview_points(entry["assessments"])
    rolling = None
    for p in points:
        rolling = p if rolling is None else ALPHA * p + (1 - ALPHA) * rolling
    entry["rolling_score"] = round(rolling or 0, 1)

    if len(points) < 2:
        trend = "new"
    else:
        recent = points[-2:] if len(points) >= 4 else points[-1:]
        earlier = points[:-len(recent)][-2:]
        delta = sum(recent) / len(recent) - sum(earlier) / len(earlier)
        trend = "improving" if delta >= TREND_DELTA else "declining" if delta <= -TREND_DELTA else "stable"
    entry["trend"] = trend

    gaps = Counter(g.lower() for a in entry["assessments"] for g in a.get("gaps", []))
    entry["recurring_gaps"] = [
        {"concept": concept, "count": count} for concept, count in gaps.most_common(5) if count >= 2
    ]
    # MongoDB returns naive datetimes while new assessments are timezone-aware;
    # normalise both to UTC before comparing.
    entry["last_assessed_at"] = max(
        (t for t in (_utc(a.get("at")) for a in entry["assessments"]) if t), default=None
    )
    return entry


def fold_interview(profile: dict, interview: dict) -> bool:
    """Add one completed interview to the profile. Returns False if it was
    already processed (idempotent)."""
    interview_id = str(interview["_id"])
    if interview_id in profile["processed_interviews"]:
        return False

    at = _utc(interview.get("updated_at")) or _utc(interview.get("created_at")) or datetime.now(timezone.utc)
    touched: set[str] = set()
    for question in interview.get("questions", []):
        evaluation = question.get("evaluation")
        skill = question.get("skill")
        if not evaluation or not skill:
            continue
        key = canonical_skill(skill)
        if not key:
            continue
        entry = profile["skills"].setdefault(
            key, {"display_name": display_skill(skill), "assessments": []}
        )
        entry["assessments"].append(
            {
                "interview_id": interview_id,
                "question_number": question["question_number"],
                "score": int(evaluation.get("score", 0)),
                "at": at,
                # Short labels only (no answer text).
                "gaps": [str(g)[:80] for g in (evaluation.get("missing_points") or [])[:3]],
            }
        )
        entry["assessments"] = entry["assessments"][-MAX_ASSESSMENTS:]
        touched.add(key)

    for key in touched:
        summarise_skill(profile["skills"][key])

    profile["processed_interviews"].append(interview_id)
    return True


async def update_skill_profile(interview: dict) -> bool:
    """Fold a completed interview into its owner's profile (idempotent,
    safe under concurrent updates). Returns True if the interview was added.
    Failures are logged, never raised, so a profile problem can never block
    the interview report."""
    user_id = interview["user_id"]
    for _ in range(3):
        try:
            stored = await get_skill_profile(user_id)
            profile = stored or empty_profile(user_id)
            profile.pop("_id", None)
            revision = stored.get("revision", 0) if stored else None
            if not fold_interview(profile, interview):
                return False
            profile["revision"] = (revision or 0) + 1
            profile["updated_at"] = datetime.now(timezone.utc)
            if await save_skill_profile(profile, revision):
                return True
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Skill profile update failed | user=%s error=%s", user_id, type(exc).__name__)
            return False
    logger.warning("Skill profile update gave up after concurrent writes | user=%s", user_id)
    return False


async def remove_interview_from_profile(user_id: str, interview_id: str) -> None:
    """Drop a deleted interview's assessments so the profile never keeps
    data the user removed."""
    for _ in range(3):
        stored = await get_skill_profile(user_id)
        if not stored or interview_id not in stored.get("processed_interviews", []):
            return
        profile = dict(stored)
        profile.pop("_id", None)
        revision = stored.get("revision", 0)
        profile["processed_interviews"] = [i for i in profile["processed_interviews"] if i != interview_id]
        skills = {}
        for key, entry in profile["skills"].items():
            remaining = [a for a in entry["assessments"] if a["interview_id"] != interview_id]
            if remaining:
                entry["assessments"] = remaining
                skills[key] = summarise_skill(entry)
        profile["skills"] = skills
        profile["revision"] = revision + 1
        profile["updated_at"] = datetime.now(timezone.utc)
        if await save_skill_profile(profile, revision):
            return


# ---------------------------------------------------------------- reading

def classify(entry: dict, now: datetime) -> dict:
    last = _utc(entry.get("last_assessed_at"))
    stale = bool(last and now - last > timedelta(days=STALE_DAYS))
    score = entry.get("rolling_score", 0)
    strong = score >= STRONG_AT
    weak = score < WEAK_BELOW
    return {
        "strong": strong,
        "weak": weak,
        "improving": entry.get("trend") == "improving",
        "declining": entry.get("trend") == "declining",
        "stale": stale,
        # A recurring gap only flags a skill that is not already strong; the
        # gap itself is still shown on the skill.
        "needs_practice": weak
        or entry.get("trend") == "declining"
        or stale
        or (bool(entry.get("recurring_gaps")) and not strong),
    }


def profile_view(profile: dict | None, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    skills = []
    for key, entry in ((profile or {}).get("skills") or {}).items():
        flags = classify(entry, now)
        skills.append(
            {
                "key": key,
                "name": entry["display_name"],
                "rolling_score": entry.get("rolling_score", 0),
                "trend": entry.get("trend", "new"),
                "assessments": len(entry.get("assessments", [])),
                "history": [round(p) for p in _interview_points(entry.get("assessments", []))][-8:],
                "last_assessed_at": entry.get("last_assessed_at"),
                "recurring_gaps": entry.get("recurring_gaps", []),
                **flags,
            }
        )
    skills.sort(key=lambda s: (s["rolling_score"], s["name"]))

    def names(flag: str) -> list[str]:
        return [s["name"] for s in skills if s[flag]]

    return {
        "skills": skills,
        "interviews_count": len((profile or {}).get("processed_interviews", [])),
        "updated_at": (profile or {}).get("updated_at"),
        "summary": {
            "strong": names("strong"),
            "weak": names("weak"),
            "improving": names("improving"),
            "declining": names("declining"),
            "stale": names("stale"),
            "needs_practice": names("needs_practice"),
        },
    }


def recommendations(profile: dict | None, now: datetime | None = None, limit: int = 5) -> list[dict]:
    """Deterministic, evidence-based practice recommendations."""
    view = profile_view(profile, now)
    out = []
    for s in view["skills"]:  # already sorted weakest first
        if not s["needs_practice"]:
            continue
        reasons = []
        if s["weak"]:
            reasons.append(f"average score {s['rolling_score']:.0f}/100")
        if s["declining"]:
            reasons.append("scores are declining")
        if s["stale"]:
            reasons.append(f"not practiced in over {STALE_DAYS} days")
        if s["recurring_gaps"]:
            gaps = ", ".join(g["concept"] for g in s["recurring_gaps"][:2])
            reasons.append(f"repeatedly missed: {gaps}")
        out.append(
            {
                "skill": s["name"],
                "reasons": reasons,
                "recurring_gaps": [g["concept"] for g in s["recurring_gaps"]],
                "action": f"Run an interview focused on {s['name']}"
                + (f" and review {s['recurring_gaps'][0]['concept']}" if s["recurring_gaps"] else ""),
            }
        )
        if len(out) >= limit:
            break
    return out


async def priority_skills_for(user_id: str, job_skills: list[str], limit: int = 3) -> list[str]:
    """Weak / declining / stale skills that are relevant to this job."""
    profile = await get_skill_profile(user_id)
    if not profile:
        return []
    relevant = {canonical_skill(s) for s in job_skills}
    view = profile_view(profile)
    return [s["name"] for s in view["skills"] if s["needs_practice"] and s["key"] in relevant][:limit]
