"""M8.4 background report generation."""
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from bson import ObjectId

from tests.conftest import wait_for_report

BACKEND = Path(__file__).resolve().parents[1]


def _finish_questions(client, headers, interview_id):
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    while True:
        data = client.post(
            f"/api/interview/respond/{interview_id}",
            headers=headers,
            json={"question_number": q["question_number"], "answer": "answer"},
        ).json()
        if data["completed"]:
            return data
        q = data["next_question"]


def test_last_answer_returns_without_report(client, register, started_interview, mongo):
    headers = register()
    interview_id = started_interview(headers)
    data = _finish_questions(client, headers, interview_id)
    assert data["completed"] is True and data["report"] is None
    assert data["report_status"] in ("pending", "running", "ready")
    # Answers are closed as soon as the interview is complete.
    r = client.post(f"/api/interview/respond/{interview_id}", headers=headers, json={"question_number": 1, "answer": "x"})
    assert r.status_code == 409
    report = wait_for_report(client, headers, interview_id)
    assert report["overall_score"] == 70.0
    doc = mongo.interview_sessions.find_one({"_id": ObjectId(interview_id)})
    assert doc["report_status"] == "ready" and "report_lease_until" not in doc


def test_exactly_one_report_call_despite_polling(client, register, started_interview, fake_llm):
    headers = register()
    interview_id = started_interview(headers)
    _finish_questions(client, headers, interview_id)
    for _ in range(3):
        wait_for_report(client, headers, interview_id)
        client.post(f"/api/interview/next/{interview_id}", headers=headers)
    assert fake_llm.count("InterviewReport") == 1


def test_failures_retry_then_fail_then_manual_retry(client, register, started_interview, fake_llm, mongo):
    headers = register()
    other = register("other@example.com", name="Other")
    interview_id = started_interview(headers)
    fake_llm.failing.add("InterviewReport")
    _finish_questions(client, headers, interview_id)

    failed = wait_for_report(client, headers, interview_id)
    assert failed == {"status": "failed", "attempts": 3}
    doc = mongo.interview_sessions.find_one({"_id": ObjectId(interview_id)})
    assert doc["report_error"] == "HTTPException"  # type only, no message text
    history = client.get("/api/interview/my-interviews", headers=headers).json()
    assert history[0]["report_status"] == "failed"

    assert client.post(f"/api/interview/{interview_id}/report/retry", headers=other).status_code == 403
    fake_llm.failing.clear()
    r = client.post(f"/api/interview/{interview_id}/report/retry", headers=headers)
    assert r.status_code == 202
    assert wait_for_report(client, headers, interview_id)["overall_score"] == 70.0
    # Retrying a finished report is refused.
    assert client.post(f"/api/interview/{interview_id}/report/retry", headers=headers).status_code == 409


def test_expired_lease_is_recovered(client, register, started_interview, mongo, fake_llm):
    """Simulates a crash mid-job: status 'running' with an expired lease."""
    headers = register()
    interview_id = started_interview(headers)
    _finish_questions(client, headers, interview_id)
    wait_for_report(client, headers, interview_id)
    oid = ObjectId(interview_id)
    mongo.interview_sessions.update_one(
        {"_id": oid},
        {
            "$unset": {"report": ""},
            "$set": {
                "report_status": "running",
                "report_attempts": 1,
                "report_lease_until": datetime.now(timezone.utc) - timedelta(minutes=5),
            },
        },
    )
    assert client.get(f"/api/interview/report/{interview_id}", headers=headers).status_code in (200, 202)
    assert wait_for_report(client, headers, interview_id)["overall_score"] == 70.0
    assert mongo.interview_sessions.find_one({"_id": oid})["report_status"] == "ready"


def test_report_poll_is_owner_only(client, register, started_interview):
    headers = register()
    other = register("other@example.com", name="Other")
    interview_id = started_interview(headers)
    _finish_questions(client, headers, interview_id)
    assert client.get(f"/api/interview/report/{interview_id}", headers=other).status_code == 403


def test_legacy_reports_without_job_fields_still_load(client, register, mongo):
    headers = register()
    uid = str(mongo.users.find_one({})["_id"])
    oid = mongo.interview_sessions.insert_one(
        {
            "user_id": uid, "job_id": "j", "session": {"interview_title": "Old", "total_questions": 1},
            "status": "completed", "completed": True, "questions": [], "overall_score": 0,
            "report": {"overall_score": 55.0, "overall_rating": "Average", "strengths": [], "improvement_areas": [],
                       "hiring_recommendation": "Borderline", "final_feedback": "ok", "total_questions": 1,
                       "duration": 5, "skill_scores": []},
            "created_at": datetime.now(timezone.utc),
        }
    ).inserted_id
    r = client.get(f"/api/interview/report/{oid}", headers=headers)
    assert r.status_code == 200 and r.json()["overall_score"] == 55.0


CLAIM_RACE = r"""
import asyncio, os
from datetime import datetime, timezone
from app.database.database import db
from app.services import report_jobs, report_service

calls = []
async def fake_generate(interview_id):
    calls.append(interview_id)
    await asyncio.sleep(0.2)
report_service.generate_report = fake_generate

async def main():
    await db.interview_sessions.delete_many({})
    now = datetime.now(timezone.utc)
    await db.interview_sessions.insert_one({"report_status": "pending", "report_attempts": 0,
                                            "report_requested_at": now, "report_next_attempt_at": now})
    results = await asyncio.gather(*[report_jobs.run_pending_once() for _ in range(5)])
    doc = await db.interview_sessions.find_one({})
    print("CALLS", len(calls), "PROCESSED", sum(results), "STATUS", doc["report_status"])
    await db.client.drop_database(os.environ["MONGO_DB_NAME"])
asyncio.run(main())
"""


def test_concurrent_workers_never_run_the_same_job():
    env = {**os.environ, "MONGO_DB_NAME": "klyro_jobs_race_test", "ENSURE_INDEXES": "false"}
    r = subprocess.run([sys.executable, "-c", CLAIM_RACE], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    assert "CALLS 1 PROCESSED 1 STATUS ready" in r.stdout
