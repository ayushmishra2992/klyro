from tests.conftest import wait_for_report
def _run_to_completion(client, headers, interview_id, answer="My answer"):
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    turns = 0
    while True:
        turns += 1
        assert turns < 20, "interview did not finish"
        r = client.post(
            f"/api/interview/respond/{interview_id}",
            headers=headers,
            json={"question_number": q["question_number"], "answer": answer},
        )
        assert r.status_code == 200, r.text
        body = r.json()
        if body["completed"]:
            # M8.4: the report is generated in the background.
            assert body["report"] is None and body["report_status"] in ("pending", "running", "ready")
            return {**body, "report": wait_for_report(client, headers, interview_id)}
        q = body["next_question"]


def test_full_interview_produces_report(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    body = _run_to_completion(client, headers, interview_id)
    report = body["report"]
    assert report["overall_score"] == 70.0  # every fake evaluation scores 7/10
    assert report["overall_rating"] == "Good"
    assert report["skill_scores"]

    r = client.get(f"/api/interview/report/{interview_id}", headers=headers)
    assert r.status_code == 200
    assert r.json()["overall_score"] == 70.0

    stats = client.get("/api/interview/stats", headers=headers).json()
    assert stats == {"total_interviews": 1, "average_score": 70.0, "best_score": 70.0}

    history = client.get("/api/interview/my-interviews", headers=headers).json()
    assert history[0]["status"] == "completed"
    assert history[0]["score"] == 70.0


def test_next_is_idempotent_until_answered(client, register, started_interview, mongo, fake_llm):
    headers = register()
    interview_id = started_interview(headers)
    first = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    again = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    assert first == again
    assert len(mongo.interview_sessions.find_one({})["questions"]) == 1
    assert fake_llm.count("InterviewQuestion") == 1


def test_double_submit_is_rejected(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    payload = {"question_number": q["question_number"], "answer": "first"}
    assert client.post(f"/api/interview/respond/{interview_id}", headers=headers, json=payload).status_code == 200
    r = client.post(f"/api/interview/respond/{interview_id}", headers=headers, json=payload)
    assert r.status_code == 409


def test_evaluation_failure_can_be_retried(client, register, started_interview, fake_llm, mongo):
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    payload = {"question_number": q["question_number"], "answer": "my answer"}

    fake_llm.failing.add("Evaluation")
    r = client.post(f"/api/interview/respond/{interview_id}", headers=headers, json=payload)
    assert r.status_code == 502
    # The answer was saved but not evaluated.
    stored = mongo.interview_sessions.find_one({})["questions"][0]
    assert stored["answer"] == "my answer"
    assert stored["evaluation"] is None

    fake_llm.failing.clear()
    r = client.post(f"/api/interview/respond/{interview_id}", headers=headers, json=payload)
    assert r.status_code == 200
    assert r.json()["evaluation"]["score"] == 7


def test_report_before_completion_is_404(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    assert client.get(f"/api/interview/report/{interview_id}", headers=headers).status_code == 404


def test_report_is_not_regenerated(client, register, started_interview, fake_llm):
    headers = register()
    interview_id = started_interview(headers)
    _run_to_completion(client, headers, interview_id)
    reports_before = fake_llm.count("InterviewReport")
    r = client.post(f"/api/interview/next/{interview_id}", headers=headers)
    assert r.status_code == 200
    assert r.json()["overall_score"] == 70.0
    assert fake_llm.count("InterviewReport") == reports_before


def test_empty_answer_rejected(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    r = client.post(
        f"/api/interview/respond/{interview_id}",
        headers=headers,
        json={"question_number": q["question_number"], "answer": "   "},
    )
    assert r.status_code == 400


def test_start_twice_conflicts(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    assert client.post(f"/api/interview/start/{interview_id}", headers=headers).status_code == 409


def test_delete_interview(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    assert client.delete(f"/api/interview/{interview_id}", headers=headers).status_code == 200
    assert client.get("/api/interview/my-interviews", headers=headers).json() == []


def test_ai_not_configured_returns_503(client, register, monkeypatch):
    from app.services import llm_service

    monkeypatch.setattr(llm_service, "OPENROUTER_API_KEY", None)
    headers = register()
    r = client.post(
        "/api/job/upload", headers=headers,
        json={"title": "T", "company": "C", "jd_text": "Python"},
    )
    job_id = r.json()["job_id"]
    assert client.post(f"/api/job/analyze/{job_id}", headers=headers).status_code == 503


def test_latest_job_listed_first_and_latest_analysis_used(client, register, fake_llm):
    headers = register()
    for title in ("First", "Second"):
        client.post("/api/job/upload", headers=headers, json={"title": title, "company": "C", "jd_text": "x"})
    jobs = client.get("/api/job/my-jobs", headers=headers).json()
    assert [j["title"] for j in jobs] == ["Second", "First"]
