from tests.conftest import wait_for_report
"""M6.5 topic engine, M6.6 roadmap, M6.7 question intelligence."""
from collections import Counter
from datetime import datetime, timedelta, timezone

from bson import ObjectId

from app.services.topic_engine import TopicInputs, rank_topics

NOW = datetime.now(timezone.utc)


def entry(score, n=2, gaps=None, days_ago=1, trend="stable"):
    at = NOW - timedelta(days=days_ago)
    return {
        "display_name": "x",
        "rolling_score": score,
        "trend": trend,
        "assessments": [{"interview_id": f"i{k}", "score": score // 10, "at": at} for k in range(n)],
        "recurring_gaps": gaps or [],
        "last_assessed_at": at,
    }


# ---------------------------------------------------------------- topic engine

def test_ranking_is_evidence_based_and_ordered():
    topics = rank_topics(
        TopicInputs(
            required_skills=["Python", "Docker", "Kubernetes"],
            preferred_skills=["AWS"],
            resume_skill_keys={"python"},
            profile_skills={
                "python": entry(85),
                "docker": entry(40, gaps=[{"concept": "layer caching", "count": 3}]),
            },
            claims=[{"project": "Fleet", "text": "Handles 10k vehicles", "status": "needs_clarification"}],
            concepts=Counter({"Back-pressure": 2, "Once only": 1}),
        )
    )
    by_title = {t["title"]: t for t in topics}
    order = [t["title"] for t in topics]
    # Docker: missing required (40) + weak (30) + recurring gap (10)
    assert order[0] == "Docker" and by_title["Docker"]["score"] == 80
    assert {e["type"] for e in by_title["Docker"]["evidence"]} == {"missing_required", "weak", "recurring_gap"}
    assert "layer caching (3×)" in str(by_title["Docker"]["evidence"])
    assert by_title["Kubernetes"]["score"] == 45  # missing required + not assessed
    assert by_title["Project: Fleet"]["kind"] == "project"
    assert by_title["Back-pressure"]["kind"] == "concept"
    assert "Once only" not in by_title  # suggested only once
    # Strong, already-on-resume skill drops out (10 - 25 < 0).
    assert "Python" not in by_title


def test_confirmed_claims_and_stale_skills():
    topics = rank_topics(
        TopicInputs(
            required_skills=["Go"],
            resume_skill_keys={"go"},
            profile_skills={"go": entry(60, days_ago=30)},
            claims=[{"project": "API", "text": "Designed schema", "status": "confirmed"}],
        )
    )
    assert [t["title"] for t in topics] == ["Go"]
    assert any(e["type"] == "stale" for e in topics[0]["evidence"])


# ---------------------------------------------------------------- roadmap API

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


def test_roadmap_built_once_with_single_llm_call(client, register, prepared_job, fake_llm):
    headers = register()
    job_id = prepared_job(headers)
    r = client.get(f"/api/roadmap/{job_id}", headers=headers)
    assert r.status_code == 200, r.text
    roadmap = r.json()
    titles = [i["title"] for i in roadmap["items"]]
    assert titles[:2] == ["Docker", "Kubernetes"]  # missing required skills first
    first = roadmap["items"][0]
    assert first["status"] == "todo" and first["content_source"] == "ai_generated"
    assert first["activities"] and first["practice_questions"]
    assert any(e["type"] == "missing_required" for e in first["why"])
    assert roadmap["progress"] == {"done": 0, "total": len(titles)}
    assert fake_llm.count("RoadmapContent") == 1

    # Unchanged data: served from storage, no new LLM call.
    client.get(f"/api/roadmap/{job_id}", headers=headers)
    assert fake_llm.count("RoadmapContent") == 1

    prompt = next(c["prompt"] for c in fake_llm.calls if c["schema"] == "RoadmapContent")
    assert "<candidate_data>" in prompt and "Do NOT present them as real" in prompt


def test_status_survives_refresh_and_refresh_skips_existing_content(client, register, prepared_job, fake_llm):
    headers = register()
    job_id = prepared_job(headers)
    item_id = client.get(f"/api/roadmap/{job_id}", headers=headers).json()["items"][0]["id"]
    r = client.patch(f"/api/roadmap/{job_id}/items/{item_id}", headers=headers, json={"status": "in_progress"})
    assert r.status_code == 200
    calls = fake_llm.count("RoadmapContent")
    refreshed = client.post(f"/api/roadmap/{job_id}/refresh", headers=headers).json()
    assert next(i for i in refreshed["items"] if i["id"] == item_id)["status"] == "in_progress"
    assert fake_llm.count("RoadmapContent") == calls  # no topic lacked content


def test_users_cannot_set_verified_or_touch_others(client, register, prepared_job):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    job_id = prepared_job(alice)
    item_id = client.get(f"/api/roadmap/{job_id}", headers=alice).json()["items"][0]["id"]
    bad = client.patch(f"/api/roadmap/{job_id}/items/{item_id}", headers=alice, json={"status": "verified"})
    assert bad.status_code == 422
    for method, path, kw in [
        ("get", f"/api/roadmap/{job_id}", {}),
        ("post", f"/api/roadmap/{job_id}/refresh", {}),
        ("patch", f"/api/roadmap/{job_id}/items/{item_id}", {"json": {"status": "done"}}),
        ("get", f"/api/roadmap/{job_id}/focus", {}),
    ]:
        assert getattr(client, method)(path, headers=bob, **kw).status_code == 403
        assert getattr(client, method)(path, **kw).status_code == 401


def test_roadmap_requires_analysis(client, register):
    headers = register()
    job_id = client.post(
        "/api/job/upload", headers=headers, json={"title": "T", "company": "C", "jd_text": "x"}
    ).json()["job_id"]
    r = client.get(f"/api/roadmap/{job_id}", headers=headers)
    assert r.status_code == 404 and "Analyze" in r.json()["detail"]


def test_done_topic_is_reassessed_next_interview(client, register, prepared_job, fake_llm, mongo):
    headers = register()
    job_id = prepared_job(headers)
    roadmap = client.get(f"/api/roadmap/{job_id}", headers=headers).json()
    docker = next(i for i in roadmap["items"] if i["title"] == "Docker")
    client.patch(f"/api/roadmap/{job_id}/items/{docker['id']}", headers=headers, json={"status": "done"})

    # The next interview reassesses the done topic first.
    iid = client.post(f"/api/interview/create/{job_id}", headers=headers).json()["interview_id"]
    state = mongo.interview_sessions.find_one({"_id": ObjectId(iid)})["state"]
    assert state["priority_skills"][0] == "Docker" and state["plan"][0]["topic"] == "Docker"

    def evaluation(prompt):
        low = "Skill being evaluated: Docker" in prompt
        return {"score": 4 if low else 8, "strengths": ["s"], "missing_points": ["m"], "feedback": "f"}

    fake_llm.overrides["Evaluation"] = evaluation
    client.post(f"/api/interview/start/{iid}", headers=headers)
    _complete(client, headers, iid)

    after = client.get(f"/api/roadmap/{job_id}", headers=headers).json()
    docker = next(i for i in after["items"] if i["title"] == "Docker")
    assert docker["status"] == "todo"
    assert any(e["type"] == "reassessed" and "needs more practice" in e["detail"] for e in docker["why"])


def test_done_topic_verified_when_strong(client, register, prepared_job, fake_llm):
    headers = register()
    job_id = prepared_job(headers)
    roadmap = client.get(f"/api/roadmap/{job_id}", headers=headers).json()
    docker = next(i for i in roadmap["items"] if i["title"] == "Docker")
    client.patch(f"/api/roadmap/{job_id}/items/{docker['id']}", headers=headers, json={"status": "done"})
    fake_llm.overrides["Evaluation"] = {"score": 9, "strengths": ["s"], "missing_points": [], "feedback": "f"}
    iid = client.post(f"/api/interview/create/{job_id}", headers=headers).json()["interview_id"]
    client.post(f"/api/interview/start/{iid}", headers=headers)
    _complete(client, headers, iid)
    after = client.get(f"/api/roadmap/{job_id}", headers=headers).json()
    docker = next(i for i in after["items"] if i["title"] == "Docker")
    assert docker["status"] == "verified"
    assert after["progress"]["done"] >= 1


def test_roadmap_adapts_after_interview(client, register, prepared_job, fake_llm):
    headers = register()
    job_id = prepared_job(headers)
    before = client.get(f"/api/roadmap/{job_id}", headers=headers).json()
    fastapi_before = next((i for i in before["items"] if i["title"] == "FastAPI"), None)

    fake_llm.overrides["Evaluation"] = lambda p: {
        "score": 2 if "Skill being evaluated: FastAPI" in p else 9,
        "strengths": ["s"],
        "missing_points": ["Dependency injection"],
        "feedback": "f",
    }
    iid = client.post(f"/api/interview/create/{job_id}", headers=headers).json()["interview_id"]
    client.post(f"/api/interview/start/{iid}", headers=headers)
    _complete(client, headers, iid)

    after = client.get(f"/api/roadmap/{job_id}", headers=headers).json()
    fastapi = next(i for i in after["items"] if i["title"] == "FastAPI")
    assert any(e["type"] == "weak" for e in fastapi["why"])
    if fastapi_before:
        assert fastapi["order"] < fastapi_before["order"]


def test_focus_view_labels_and_history(client, register, prepared_job):
    headers = register()
    job_id = prepared_job(headers)
    iid = client.post(f"/api/interview/create/{job_id}", headers=headers).json()["interview_id"]
    client.post(f"/api/interview/start/{iid}", headers=headers)
    _complete(client, headers, iid)

    focus = client.get(f"/api/roadmap/{job_id}/focus", headers=headers).json()
    assert focus["topics"]
    for topic in focus["topics"]:
        assert topic["why"]
        assert all(q["source"] == "ai_generated" for q in topic["practice_questions"])
    docker = next(t for t in focus["topics"] if t["title"] == "Docker")
    assert docker["history"] and docker["history"][0]["score"] == 7
    assert docker["history"][0]["interview_id"] == iid


def test_focus_history_is_per_user(client, register, prepared_job):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    a_job = prepared_job(alice)
    iid = client.post(f"/api/interview/create/{a_job}", headers=alice).json()["interview_id"]
    client.post(f"/api/interview/start/{iid}", headers=alice)
    _complete(client, alice, iid)

    b_job = prepared_job(bob)
    focus = client.get(f"/api/roadmap/{b_job}/focus", headers=bob).json()
    assert all(t["history"] == [] for t in focus["topics"])
