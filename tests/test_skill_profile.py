from tests.conftest import wait_for_report
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bson import ObjectId

from app.services.skill_profile_service import (
    empty_profile,
    fold_interview,
    profile_view,
    recommendations,
)

BACKEND = Path(__file__).resolve().parents[1]


def interview(scores_by_skill, when=None, gaps=None):
    questions = []
    for n, (skill, score) in enumerate(scores_by_skill, start=1):
        questions.append(
            {
                "question_number": n,
                "skill": skill,
                "answer": "a",
                "evaluation": {"score": score, "missing_points": gaps or ["Trade-offs"]},
            }
        )
    return {
        "_id": ObjectId(),
        "user_id": "u1",
        "questions": questions,
        "updated_at": when or datetime.now(timezone.utc),
    }


def test_fold_is_idempotent_and_uses_canonical_keys():
    profile = empty_profile("u1")
    doc = interview([("Node.js", 6), ("nodejs", 8)])
    assert fold_interview(profile, doc) is True
    assert fold_interview(profile, doc) is False
    assert list(profile["skills"]) == ["nodejs"]
    entry = profile["skills"]["nodejs"]
    assert entry["display_name"] == "Node.js"
    assert len(entry["assessments"]) == 2
    assert entry["rolling_score"] == 70.0  # one interview averaging 7/10


def test_trend_improving_and_declining():
    up = empty_profile("u1")
    for s in (3, 4, 8, 9):
        fold_interview(up, interview([("Docker", s)]))
    assert up["skills"]["docker"]["trend"] == "improving"

    down = empty_profile("u1")
    for s in (9, 8, 4):
        fold_interview(down, interview([("Docker", s)]))
    assert down["skills"]["docker"]["trend"] == "declining"


def test_recurring_gaps_and_classification():
    profile = empty_profile("u1")
    old = datetime.now(timezone.utc) - timedelta(days=30)
    fold_interview(profile, interview([("Kubernetes", 3)], when=old, gaps=["Pod scheduling"]))
    fold_interview(profile, interview([("Kubernetes", 4)], when=old, gaps=["pod scheduling"]))
    fold_interview(profile, interview([("Python", 9)]))

    view = profile_view(profile)
    by_name = {s["name"]: s for s in view["skills"]}
    k8s = by_name["Kubernetes"]
    assert k8s["weak"] and k8s["stale"] and k8s["needs_practice"]
    assert k8s["recurring_gaps"] == [{"concept": "pod scheduling", "count": 2}]
    assert by_name["Python"]["strong"] and not by_name["Python"]["needs_practice"]
    assert view["summary"]["weak"] == ["Kubernetes"]
    assert view["skills"][0]["name"] == "Kubernetes"  # weakest first

    # A strong skill with a recurring gap shows the gap but is not flagged.
    strong = empty_profile("u1")
    fold_interview(strong, interview([("Go", 9)], gaps=["Generics"]))
    fold_interview(strong, interview([("Go", 9)], gaps=["Generics"]))
    go = profile_view(strong)["skills"][0]
    assert go["strong"] and go["recurring_gaps"] and not go["needs_practice"]

    recs = recommendations(profile)
    assert recs[0]["skill"] == "Kubernetes"
    assert any("repeatedly missed: pod scheduling" in r for r in recs[0]["reasons"])
    assert "not practiced" in " ".join(recs[0]["reasons"])


def _complete(client, headers, interview_id):
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    while True:
        body = client.post(
            f"/api/interview/respond/{interview_id}",
            headers=headers,
            json={"question_number": q["question_number"], "answer": "answer"},
        ).json()
        if body["completed"]:
            return wait_for_report(client, headers, interview_id)
        q = body["next_question"]


def test_profile_updates_after_interview_and_is_per_user(client, register, started_interview, mongo):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    interview_id = started_interview(alice)
    _complete(client, alice, interview_id)

    profile = client.get("/api/skills/profile", headers=alice).json()
    assert profile["interviews_count"] == 1
    assert {s["name"] for s in profile["skills"]} >= {"Docker", "Kubernetes"}
    assert all(s["rolling_score"] == 70.0 for s in profile["skills"])

    # Generating/reading the report again does not double count.
    client.get(f"/api/interview/report/{interview_id}", headers=alice)
    client.post(f"/api/interview/next/{interview_id}", headers=alice)
    stored = mongo.skill_profiles.find_one({})
    assert stored["processed_interviews"] == [interview_id]

    assert client.get("/api/skills/profile", headers=bob).json()["skills"] == []
    assert client.get("/api/skills/profile").status_code == 401
    # Only scores and short gap labels are stored, never answer text.
    assert "answer" not in str(stored["skills"])


def test_profile_accumulates_across_interviews_stored_in_mongo(client, register, prepared_job, mongo):
    """Regression: stored (naive) and new (aware) timestamps must compare."""
    headers = register()
    job_id = prepared_job(headers)
    for _ in range(2):
        iid = client.post(f"/api/interview/create/{job_id}", headers=headers).json()["interview_id"]
        client.post(f"/api/interview/start/{iid}", headers=headers)
        _complete(client, headers, iid)
    stored = mongo.skill_profiles.find_one({})
    assert len(stored["processed_interviews"]) == 2
    profile = client.get("/api/skills/profile", headers=headers).json()
    assert profile["interviews_count"] == 2
    assert all(s["assessments"] == 2 for s in profile["skills"])
    assert all(len(s["history"]) == 2 for s in profile["skills"])


def test_deleting_interview_removes_its_assessments(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    _complete(client, headers, interview_id)
    assert client.get("/api/skills/profile", headers=headers).json()["skills"]
    client.delete(f"/api/interview/{interview_id}", headers=headers)
    profile = client.get("/api/skills/profile", headers=headers).json()
    assert profile["skills"] == [] and profile["interviews_count"] == 0


def test_weak_skill_is_prioritised_in_next_interview(client, register, prepared_job, fake_llm, mongo):
    headers = register()
    job_id = prepared_job(headers)

    def evaluation(prompt):
        weak = "Skill being evaluated: FastAPI" in prompt
        return {
            "score": 3 if weak else 9,
            "strengths": ["s"],
            "missing_points": ["Dependency injection"] if weak else [],
            "feedback": "f",
        }

    fake_llm.overrides["Evaluation"] = evaluation
    first = client.post(f"/api/interview/create/{job_id}", headers=headers).json()["interview_id"]
    client.post(f"/api/interview/start/{first}", headers=headers)
    _complete(client, headers, first)

    recs = client.get("/api/skills/recommendations", headers=headers).json()["recommendations"]
    assert recs[0]["skill"] == "FastAPI"

    second = client.post(f"/api/interview/create/{job_id}", headers=headers).json()["interview_id"]
    doc = mongo.interview_sessions.find_one({"_id": ObjectId(second)})
    assert doc["state"]["priority_skills"] == ["FastAPI"]
    assert doc["state"]["plan"][0]["topic"] == "FastAPI"
    client.post(f"/api/interview/start/{second}", headers=headers)
    q = client.post(f"/api/interview/next/{second}", headers=headers).json()
    assert q["skill"] == "FastAPI"
    assert "weaker or less-practiced" in q["rationale"]


def _run_backfill(*args):
    env = {**os.environ, "ENSURE_INDEXES": "false"}
    return subprocess.run(
        [sys.executable, "-m", "scripts.backfill_skill_profiles", *args],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _snapshot(mongo):
    """Every document in every collection, for a strict no-write check."""
    return {name: list(mongo[name].find().sort("_id", 1)) for name in sorted(mongo.list_collection_names())}


def test_backfill_dry_run_then_apply(client, register, mongo):
    register("legacy@example.com")
    uid = str(mongo.users.find_one({"email": "legacy@example.com"})["_id"])
    doc = interview([("Python", 6), ("Docker", 4)])
    doc.update({"user_id": uid, "completed": True, "created_at": datetime.now(timezone.utc)})
    mongo.interview_sessions.insert_one(doc)

    before = _snapshot(mongo)
    dry = _run_backfill()
    assert dry.returncode == 0, dry.stderr
    from urllib.parse import urlsplit

    parts = urlsplit(os.environ["MONGO_URI"])  # set by conftest from TEST_MONGO_URI
    assert f"Target: {parts.scheme}://{parts.hostname}:{parts.port}  database=klyro_test" in dry.stdout
    assert "[dry-run] database=klyro_test users=1 completed_interviews=1 interviews_to_add=1" in dry.stdout
    assert "create 1 profile(s), update 0 profile(s), add 2 skill assessment(s)" in dry.stdout
    assert "user #1: create profile, +1 interview(s); skills: Docker (1), Python (1)" in dry.stdout
    # Dry run wrote nothing anywhere, and printed no personal identifiers.
    assert _snapshot(mongo) == before
    assert uid not in dry.stdout and "legacy@example.com" not in dry.stdout

    # --apply without the exact database name is refused and writes nothing.
    for args in (["--apply"], ["--apply", "--confirm-db", "nextround"]):
        refused = _run_backfill(*args)
        assert refused.returncode == 2
        assert "Nothing was changed" in refused.stderr
        assert _snapshot(mongo) == before

    applied = _run_backfill("--apply", "--confirm-db", "klyro_test")
    assert applied.returncode == 0, applied.stderr
    assert "interviews_added=1" in applied.stdout
    profile = mongo.skill_profiles.find_one({"user_id": uid})
    assert set(profile["skills"]) == {"python", "docker"}
    # Only skill_profiles changed.
    after = _snapshot(mongo)
    def others(snapshot):
        return {k: v for k, v in snapshot.items() if k != "skill_profiles"}

    assert others(after) == others(before)

    again = _run_backfill("--apply", "--confirm-db", "klyro_test")
    assert "interviews_added=0" in again.stdout
    assert len(mongo.skill_profiles.find_one({"user_id": uid})["processed_interviews"]) == 1

    # A dry run against an existing, up-to-date profile proposes nothing.
    assert "interviews_to_add=0" in _run_backfill().stdout
