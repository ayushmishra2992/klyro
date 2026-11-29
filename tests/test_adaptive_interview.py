from tests.conftest import wait_for_report
"""End-to-end adaptive interviewer behaviour through the API (fake LLM)."""
import re

RESUME_WITH_PROJECTS = {
    "name": "Jane Doe",
    "email": "jane@example.com",
    "phone": "000",
    "skills": ["Python", "FastAPI", "MongoDB"],
    "projects": ["Fleet Manager"],
    "experience": [{"company": "Acme", "role": "Developer"}],
    "education": {"degree": "BSc", "college": "Uni", "cgpa": "8.0"},
    "projects_detailed": [
        {
            "name": "Fleet Manager",
            "summary": "Fleet tracking web app",
            "technologies": ["Next.js", "Express", "PostgreSQL"],
            "stated_contributions": ["Built the backend API"],
            "claims": [{"text": "Handles 10k vehicles in real time", "category": "scale"}],
        }
    ],
}


def _create(client, headers, job_id, **body):
    r = client.post(f"/api/interview/create/{job_id}", headers=headers, json=body or None)
    assert r.status_code == 200, r.text
    interview_id = r.json()["interview_id"]
    client.post(f"/api/interview/start/{interview_id}", headers=headers)
    return r.json(), interview_id


def _answer(client, headers, interview_id, number, text="answer"):
    r = client.post(
        f"/api/interview/respond/{interview_id}",
        headers=headers,
        json={"question_number": number, "answer": text},
    )
    assert r.status_code == 200, r.text
    return r.json()


def _scores(fake_llm, scores):
    it = iter(scores)

    def evaluation(prompt):
        return {
            "score": next(it, 7),
            "strengths": ["Clear"],
            "missing_points": ["Trade-offs"],
            "feedback": "ok",
            "ideal_answer": "better",
            "follow_up_focus": "trade-offs of the approach",
        }

    fake_llm.overrides["Evaluation"] = evaluation


def test_create_accepts_mode_and_defaults_for_old_clients(client, register, prepared_job, mongo):
    headers = register()
    job_id = prepared_job(headers)
    body, _ = _create(client, headers, job_id)
    assert body["mode"] == "technical" and body["focus"] == "general"
    body, _ = _create(client, headers, job_id, mode="senior", focus="projects")
    assert body["mode"] == "senior"
    stored = mongo.interview_sessions.find_one({"mode": "senior"})
    assert stored["state"]["version"] == 1
    assert stored["state"]["limits"]["max_questions"] == 5


def test_invalid_mode_rejected(client, register, prepared_job):
    headers = register()
    job_id = prepared_job(headers)
    r = client.post(f"/api/interview/create/{job_id}", headers=headers, json={"mode": "evil"})
    assert r.status_code == 422


def test_weak_answer_gets_follow_up_then_moves_on(client, register, prepared_job, fake_llm, mongo):
    headers = register()
    job_id = prepared_job(headers)
    _scores(fake_llm, [3, 3, 3, 9, 9, 9])
    _, interview_id = _create(client, headers, job_id)

    first = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    assert first["kind"] == "next_topic"
    assert first["rationale"]

    second = _answer(client, headers, interview_id, 1)["next_question"]
    assert second["kind"] == "follow_up"
    assert second["topic"] == first["topic"]
    assert "trade-offs of the approach" in second["rationale"]

    third = _answer(client, headers, interview_id, 2)["next_question"]
    assert third["kind"] == "follow_up"  # technical mode allows 2 follow-ups

    fourth = _answer(client, headers, interview_id, 3)["next_question"]
    assert fourth["kind"] == "next_topic"
    assert fourth["topic"] != first["topic"]

    doc = mongo.interview_sessions.find_one({})
    assert doc["questions"][1]["parent_question"] == 1
    # Three low scores lowered the difficulty from Medium (3) to 1.
    assert doc["questions"][3]["difficulty_level"] == 1


def test_strong_answers_raise_difficulty(client, register, prepared_job, fake_llm, mongo):
    headers = register()
    job_id = prepared_job(headers)
    _scores(fake_llm, [9, 9, 9])
    _, interview_id = _create(client, headers, job_id)
    client.post(f"/api/interview/next/{interview_id}", headers=headers)
    _answer(client, headers, interview_id, 1)
    _answer(client, headers, interview_id, 2)
    levels = [q["difficulty_level"] for q in mongo.interview_sessions.find_one({})["questions"]]
    assert levels == [3, 4, 5]


def test_no_topic_is_repeated_and_limit_respected(client, register, prepared_job, fake_llm, mongo):
    headers = register()
    job_id = prepared_job(headers)
    _scores(fake_llm, [9] * 10)
    _, interview_id = _create(client, headers, job_id)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    while True:
        body = _answer(client, headers, interview_id, q["question_number"])
        if body["completed"]:
            break
        q = body["next_question"]
    doc = mongo.interview_sessions.find_one({})
    primary = [x["topic"] for x in doc["questions"] if x["kind"] != "follow_up"]
    assert len(primary) == len(set(primary))
    assert len(doc["questions"]) <= doc["state"]["limits"]["max_questions"]


def test_question_prompt_has_context_and_guardrails(client, register, prepared_job, fake_llm):
    headers = register()
    job_id = prepared_job(headers)
    _scores(fake_llm, [3])
    _, interview_id = _create(client, headers, job_id, mode="pressure")
    client.post(f"/api/interview/next/{interview_id}", headers=headers)
    _answer(client, headers, interview_id, 1, text="Docker images are layered")
    prompt = [c["prompt"] for c in fake_llm.calls if c["schema"] == "InterviewQuestion"][-1]
    assert "never insult" in prompt
    assert "<candidate_answer>\nDocker images are layered\n</candidate_answer>" in prompt
    assert "Never invent or assume anything the candidate has not said" in prompt
    assert "Question type: follow_up" in prompt


def test_project_defense_and_claim_provenance(client, register, prepared_job, fake_llm, mongo):
    fake_llm.overrides["ResumeAnalysis"] = RESUME_WITH_PROJECTS
    headers = register()
    job_id = prepared_job(headers)

    def evaluation(prompt):
        data = {
            "score": 8,
            "strengths": ["Specific"],
            "missing_points": [],
            "feedback": "ok",
            "ideal_answer": "i",
        }
        if "resume claim" in prompt:
            data.update(
                {
                    "claim_assessment": "supported",
                    "confirmed_details": ["Positions were pushed over WebSockets"],
                }
            )
        return data

    fake_llm.overrides["Evaluation"] = evaluation
    _, interview_id = _create(client, headers, job_id, focus="projects")

    first = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    assert first["kind"] == "project_defense"
    assert first["rationale"].startswith("From your resume: Fleet Manager")
    assert first["skill"] == "System Design"

    q_prompt = [c["prompt"] for c in fake_llm.calls if c["schema"] == "InterviewQuestion"][-1]
    assert "NOT yet verified" in q_prompt
    assert "Never imply the claim is false" in q_prompt

    q = first
    while True:
        body = _answer(client, headers, interview_id, q["question_number"], text="We used WebSockets")
        if body["completed"]:
            report = wait_for_report(client, headers, interview_id)
            break
        q = body["next_question"]

    eval_prompt = next(c["prompt"] for c in fake_llm.calls if c["schema"] == "Evaluation")
    assert "NOT a judgement of honesty" in eval_prompt

    claims = report["project_claims"]
    assert len(claims) == 1
    claim = claims[0]
    assert claim["source"] == "resume"
    assert claim["status"] == "confirmed"
    assert claim["evidence"][0]["source"] == "candidate_confirmed"
    assert claim["assessment"]["source"] == "ai_inference"
    assert report["mode"] == "technical"


def test_next_question_failure_can_be_retried(client, register, prepared_job, fake_llm, mongo):
    headers = register()
    job_id = prepared_job(headers)
    _, interview_id = _create(client, headers, job_id)
    client.post(f"/api/interview/next/{interview_id}", headers=headers)

    fake_llm.failing.add("InterviewQuestion")
    r = client.post(
        f"/api/interview/respond/{interview_id}",
        headers=headers,
        json={"question_number": 1, "answer": "a"},
    )
    assert r.status_code == 502
    doc = mongo.interview_sessions.find_one({})
    assert doc["questions"][0]["evaluation"] is not None
    assert len(doc["questions"]) == 1

    fake_llm.failing.clear()
    body = _answer(client, headers, interview_id, 1)
    assert body["next_question"]["question_number"] == 2
    # The evaluation was applied to the state exactly once.
    state = mongo.interview_sessions.find_one({})["state"]
    assert state["applied_questions"] == [1]


def test_legacy_session_without_state_runs_adaptively(client, register, prepared_job, mongo):
    headers = register()
    job_id = prepared_job(headers)
    _, interview_id = _create(client, headers, job_id)
    # Simulate a document created by the original code.
    mongo.interview_sessions.update_one({}, {"$unset": {"state": "", "mode": "", "focus": ""}})
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    assert q["question_number"] == 1
    body = _answer(client, headers, interview_id, 1)
    assert body["next_question"]["question_number"] == 2
    assert mongo.interview_sessions.find_one({})["state"]["mode"] == "technical"


def test_rationale_never_contains_answer_text(client, register, prepared_job, fake_llm):
    headers = register()
    job_id = prepared_job(headers)
    _scores(fake_llm, [3])
    _, interview_id = _create(client, headers, job_id)
    client.post(f"/api/interview/next/{interview_id}", headers=headers)
    body = _answer(client, headers, interview_id, 1, text="SECRET-ANSWER-TEXT")
    assert not re.search("SECRET-ANSWER-TEXT", body["next_question"]["rationale"])
