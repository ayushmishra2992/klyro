"""Documents written by the original NextRoundAI code must keep working."""
from datetime import datetime, timezone


def _user_id(mongo, email):
    return str(mongo.users.find_one({"email": email})["_id"])


def _legacy_completed_interview(user_id):
    """Exact shape produced by the original code (no Klyro-only fields)."""
    now = datetime.now(timezone.utc)
    return {
        "user_id": user_id,
        "job_id": "6a3d4f5298ca79d902ca2e86",
        "session": {
            "interview_title": "Legacy Interview",
            "difficulty": "Medium",
            "estimated_duration": 5,
            "total_questions": 2,
            "categories": ["Technical"],
            "instructions": ["a", "b", "c"],
        },
        "status": "completed",
        "current_question": 2,
        "overall_score": 12,
        "completed": True,
        "questions": [
            {
                "question_number": n,
                "skill": "python",
                "difficulty": "Medium",
                "question": f"Legacy Q{n}?",
                "answer": "legacy answer",
                "evaluation": {
                    "score": 6,
                    "strengths": ["s"],
                    "missing_points": ["m"],
                    "feedback": "f",
                    "ideal_answer": "i",
                },
                "created_at": now,
            }
            for n in (1, 2)
        ],
        "report": {
            "overall_score": 60.0,
            "overall_rating": "Average",
            "strengths": ["s"],
            "improvement_areas": ["i"],
            "hiring_recommendation": "Borderline",
            "final_feedback": "ok",
            "total_questions": 2,
            "duration": 5,
            "skill_scores": [{"name": "python", "score": 60}],
        },
        "created_at": now,
        "updated_at": now,
    }


def test_legacy_interview_history_report_stats(client, register, mongo):
    headers = register("legacy@example.com")
    uid = _user_id(mongo, "legacy@example.com")
    inserted = mongo.interview_sessions.insert_one(_legacy_completed_interview(uid)).inserted_id

    history = client.get("/api/interview/my-interviews", headers=headers).json()
    assert history[0]["title"] == "Legacy Interview"
    assert history[0]["score"] == 60.0

    report = client.get(f"/api/interview/report/{inserted}", headers=headers).json()
    assert report["hiring_recommendation"] == "Borderline"

    stats = client.get("/api/interview/stats", headers=headers).json()
    assert stats["best_score"] == 60.0


def test_legacy_created_interview_without_report_in_stats(client, register, mongo):
    headers = register("legacy2@example.com")
    uid = _user_id(mongo, "legacy2@example.com")
    doc = _legacy_completed_interview(uid)
    doc.update({"status": "created", "completed": False, "questions": []})
    doc.pop("report")
    mongo.interview_sessions.insert_one(doc)
    stats = client.get("/api/interview/stats", headers=headers).json()
    assert stats["total_interviews"] == 0
    history = client.get("/api/interview/my-interviews", headers=headers).json()
    assert history[0]["score"] is None


def test_legacy_in_progress_interview_with_dangling_question_resumes(client, register, mongo, fake_llm):
    """Original code could leave an unanswered question; /next must return it."""
    headers = register("legacy3@example.com")
    uid = _user_id(mongo, "legacy3@example.com")
    doc = _legacy_completed_interview(uid)
    doc.update({"status": "in_progress", "completed": False, "overall_score": 6})
    doc.pop("report")
    doc["questions"][1]["answer"] = None
    doc["questions"][1]["evaluation"] = None
    interview_id = mongo.interview_sessions.insert_one(doc).inserted_id

    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    assert q["question_number"] == 2
    assert q["question"] == "Legacy Q2?"
    assert fake_llm.count("InterviewQuestion") == 0
