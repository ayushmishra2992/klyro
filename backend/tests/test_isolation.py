"""User B must never read, drive or delete user A's data."""
import pytest

INTERVIEW_ROUTES = [
    ("post", "/api/interview/start/{id}", None),
    ("post", "/api/interview/next/{id}", None),
    ("post", "/api/interview/answer/{id}", {"question_number": 1, "answer": "x"}),
    ("post", "/api/interview/respond/{id}", {"question_number": 1, "answer": "x"}),
    ("get", "/api/interview/report/{id}", None),
    ("delete", "/api/interview/{id}", None),
]


@pytest.mark.parametrize("method,path,body", INTERVIEW_ROUTES)
def test_interview_routes_require_auth(client, method, path, body):
    r = getattr(client, method)(path.format(id="0" * 24), **({"json": body} if body else {}))
    assert r.status_code == 401


def test_create_and_skill_gap_require_auth(client):
    assert client.post(f"/api/interview/create/{'0' * 24}").status_code == 401
    assert client.post(f"/api/job/skill-gap/{'0' * 24}").status_code == 401


@pytest.mark.parametrize("method,path,body", INTERVIEW_ROUTES)
def test_other_user_cannot_touch_interview(client, register, started_interview, method, path, body, mongo):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    interview_id = started_interview(alice)
    client.post(f"/api/interview/next/{interview_id}", headers=alice)

    r = getattr(client, method)(
        path.format(id=interview_id), headers=bob, **({"json": body} if body else {})
    )
    assert r.status_code == 403
    # Alice's interview is untouched.
    doc = mongo.interview_sessions.find_one({})
    assert doc is not None
    assert doc["questions"][0]["answer"] is None


def test_other_user_cannot_use_job(client, register, prepared_job):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    job_id = prepared_job(alice)
    assert client.post(f"/api/job/analyze/{job_id}", headers=bob).status_code == 403
    assert client.post(f"/api/job/skill-gap/{job_id}", headers=bob).status_code == 403
    assert client.get(f"/api/job/skill-gap/{job_id}", headers=bob).status_code == 403
    assert client.post(f"/api/interview/create/{job_id}", headers=bob).status_code == 403


def test_legacy_user_id_query_param_is_ignored(client, register, prepared_job, mongo):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    job_id = prepared_job(bob)
    alice_id = str(mongo.users.find_one({"email": "alice@example.com"})["_id"])
    # Bob tries to create an interview "as" Alice: the token wins.
    r = client.post(f"/api/interview/create/{job_id}", params={"user_id": alice_id}, headers=bob)
    assert r.status_code == 200
    doc = mongo.interview_sessions.find_one({})
    assert doc["user_id"] != alice_id


def test_skill_gap_rejects_foreign_resume_id(client, register, prepared_job, mongo):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    prepared_job(alice)
    bob_job = prepared_job(bob)
    alice_uid = str(mongo.users.find_one({"email": "alice@example.com"})["_id"])
    alice_resume = str(mongo.resumes.find_one({"user_id": alice_uid})["_id"])
    r = client.post(f"/api/job/skill-gap/{bob_job}", params={"resume_id": alice_resume}, headers=bob)
    assert r.status_code == 403


def test_history_and_stats_are_per_user(client, register, started_interview):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    started_interview(alice)
    assert len(client.get("/api/interview/my-interviews", headers=alice).json()) == 1
    assert client.get("/api/interview/my-interviews", headers=bob).json() == []


def test_invalid_object_id_is_400(client, register):
    r = client.post("/api/interview/next/not-an-id", headers=register())
    assert r.status_code == 400
