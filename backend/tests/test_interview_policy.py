"""Unit tests for the deterministic adaptive-interview policy."""
from datetime import datetime, timedelta, timezone

from app.services.interview_graph import policy

SESSION = {"difficulty": "Medium", "total_questions": 6, "estimated_duration": 6}
GAP = {"missing_skills": ["Docker", "Kubernetes"], "matched_skills": ["Python", "FastAPI"]}
RESUME = {
    "projects_detailed": [
        {
            "name": "Fleet Manager",
            "summary": "Fleet tracking app",
            "technologies": ["Next.js", "Express", "PostgreSQL"],
            "stated_contributions": ["Built the REST API"],
            "claims": [
                {"text": "Handles 10k vehicles in real time", "category": "scale"},
                {"text": "Designed the database schema", "category": "architecture"},
            ],
        },
        {"name": "Chat App", "summary": "Realtime chat", "claims": []},
    ]
}


def make_state(mode="technical", focus="general", **kw):
    return policy.initial_state(
        session=SESSION, skill_gap=GAP, resume_analysis=RESUME, mode=mode, focus=focus, **kw
    )


def q(n, skill="Docker", score=None, kind="next_topic", claim_id=None, missing=None, follow=None, topic=None):
    ev = None
    if score is not None:
        ev = {
            "score": score,
            "strengths": ["s"],
            "missing_points": missing if missing is not None else ["layer caching"],
            "feedback": "f",
            "ideal_answer": "i",
            "follow_up_focus": follow,
        }
    return {
        "question_number": n,
        "skill": skill,
        "topic": topic or skill,
        "kind": kind,
        "claim_id": claim_id,
        "answer": "a" if score is not None else None,
        "evaluation": ev,
    }


def test_initial_difficulty_and_limits():
    state = make_state()
    assert state["current_difficulty"] == 3
    assert state["limits"]["max_questions"] == 6
    assert state["limits"]["max_follow_ups_per_topic"] == 2
    assert make_state(mode="friendly")["limits"]["max_follow_ups_per_topic"] == 1


def test_claims_come_from_resume_and_are_unverified():
    claims = make_state()["claims"]
    assert [c["text"] for c in claims] == [
        "Handles 10k vehicles in real time",
        "Designed the database schema",
        "Realtime chat",
    ]
    assert {c["source"] for c in claims} == {"resume"}
    assert {c["status"] for c in claims} == {"unverified"}


def test_plan_general_interleaves_one_claim_per_project():
    plan = make_state()["plan"]
    types = [p["type"] for p in plan]
    assert types[1] == "project" and types[4] == "project"
    assert [p["topic"] for p in plan if p["type"] == "project"] == [
        "Project: Fleet Manager",
        "Project: Chat App",
    ]
    skill_topics = [p["topic"] for p in plan if p["type"] == "skill"]
    assert skill_topics == ["Docker", "Kubernetes", "Python", "FastAPI"]


def test_plan_projects_focus_starts_with_projects():
    plan = make_state(focus="projects")["plan"]
    assert [p["type"] for p in plan[:2]] == ["project", "project"]


def test_priority_skills_go_first_without_duplicates():
    plan = make_state(priority_skills=["python", "Go"])["plan"]
    skills = [p["topic"] for p in plan if p["type"] == "skill"]
    assert skills == ["Python", "Go", "Docker", "Kubernetes", "FastAPI"]


def test_difficulty_adapts_to_scores():
    state = make_state()
    policy.apply_evaluation(state, q(1, score=9), q(1, score=9)["evaluation"])
    assert state["current_difficulty"] == 4
    policy.apply_evaluation(state, q(2, score=3), q(2, score=3)["evaluation"])
    assert state["current_difficulty"] == 3


def test_apply_evaluation_is_idempotent():
    state = make_state()
    question = q(1, score=9)
    policy.apply_evaluation(state, question, question["evaluation"])
    policy.apply_evaluation(state, question, question["evaluation"])
    assert state["skills_assessed"] == {"Docker": [9]}
    assert state["current_difficulty"] == 4


def test_claim_provenance_after_supported_answer():
    state = make_state()
    question = q(1, skill="System Design", score=8, kind="project_defense", claim_id="c1")
    question["evaluation"].update(
        {"claim_assessment": "supported", "confirmed_details": ["Used WebSockets for live positions"]}
    )
    policy.apply_evaluation(state, question, question["evaluation"])
    claim = policy.find_claim(state, "c1")
    assert claim["source"] == "resume"  # where the claim came from never changes
    assert claim["status"] == "confirmed"
    assert claim["assessment"] == {"label": "supported", "source": "ai_inference", "question_number": 1}
    assert claim["evidence"] == [
        {"text": "Used WebSockets for live positions", "source": "candidate_confirmed", "question_number": 1}
    ]


def test_unclear_claim_is_marked_for_clarification():
    state = make_state()
    question = q(1, score=7, kind="project_defense", claim_id="c1")
    question["evaluation"]["claim_assessment"] = "needs_clarification"
    policy.apply_evaluation(state, question, question["evaluation"])
    assert policy.find_claim(state, "c1")["status"] == "needs_clarification"


def test_first_decision_is_first_plan_item():
    decision = policy.decide(make_state(), [], missing_skills=GAP["missing_skills"])
    assert decision.route == "next_topic"
    assert decision.topic == "Docker"
    assert "isn't on your resume" in decision.rationale


def test_weak_answer_triggers_follow_up_on_missing_point():
    state = make_state()
    questions = [q(1, score=4, follow="multi-stage builds")]
    decision = policy.decide(state, questions)
    assert decision.route == "follow_up"
    assert decision.probe == "multi-stage builds"
    assert decision.parent_question == 1
    assert decision.topic == "Docker"


def test_strong_answer_moves_to_next_topic():
    state = make_state()
    policy.record_question(state, policy.Decision("next_topic", topic="Docker"))
    decision = policy.decide(state, [q(1, score=9)])
    assert decision.route == "project_defense"
    assert decision.claim_id == "c1"
    assert decision.rationale.startswith("From your resume: Fleet Manager")


def test_follow_up_depth_is_capped():
    state = make_state()
    policy.record_question(state, policy.Decision("next_topic", topic="Docker"))
    policy.record_question(state, policy.Decision("follow_up", topic="Docker"))
    policy.record_question(state, policy.Decision("follow_up", topic="Docker"))
    decision = policy.decide(state, [q(1, score=2), q(2, score=2), q(3, score=2)])
    assert decision.route != "follow_up"


def test_mode_changes_follow_up_threshold():
    questions = [q(1, score=6)]
    assert policy.decide(make_state(mode="friendly"), questions).route != "follow_up"
    assert policy.decide(make_state(mode="senior"), questions).route == "follow_up"


def test_no_follow_up_when_only_one_question_left():
    state = make_state()
    questions = [q(i, skill=f"S{i}", score=9) for i in range(1, 5)] + [q(5, score=2)]
    assert policy.decide(state, questions).route != "follow_up"


def test_finishes_at_question_limit():
    questions = [q(i, score=7) for i in range(1, 7)]
    assert policy.decide(make_state(), questions).route == "finish"


def test_time_limit_finishes_after_minimum_questions():
    state = make_state()
    started = datetime.now(timezone.utc) - timedelta(minutes=60)
    few = [q(1, score=9)]
    assert policy.decide(state, few, started_at=started).route != "finish"
    enough = [q(i, skill=f"S{i}", score=9) for i in range(1, 4)]
    assert policy.decide(state, enough, started_at=started).route == "finish"


def test_covered_topics_are_not_repeated():
    state = make_state()
    for topic in ["Docker", "Project: Fleet Manager", "Kubernetes", "Python", "Project: Chat App", "FastAPI"]:
        policy.record_question(state, policy.Decision("next_topic", topic=topic))
    assert policy.decide(state, [q(1, score=9)]).route == "finish"


def test_legacy_asked_skills_count_as_covered():
    state = make_state(asked_skills=["docker", "kubernetes"])
    decision = policy.decide(state, [])
    assert decision.route == "project_defense" or decision.topic not in ("Docker", "Kubernetes")
