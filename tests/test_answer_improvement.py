from tests.conftest import wait_for_report
from app.services.answer_improvement import (
    MAX_IMPROVED_WORDS,
    clean_rubric,
    finalize_evaluation,
    ground_improved_answer,
)


def test_technical_rubric_drops_star_keys_and_clamps():
    rubric = clean_rubric({"correctness": 12, "reasoning": -3, "situation": 5}, "technical")
    assert rubric == {"correctness": 10, "reasoning": 0}


def test_behavioral_rubric_uses_star_only():
    rubric = clean_rubric({"situation": 6, "task": 7, "action": 8, "result": 4, "correctness": 9}, "behavioral")
    assert rubric == {"situation": 6, "task": 7, "action": 8, "result": 4}


def test_fabricated_numbers_are_removed_from_improved_answer():
    original = "I built a cache with Redis and it made the API faster, about 40% faster."
    improved = (
        "I added a Redis cache in front of the API. "
        "This cut latency by 40%. "
        "It served 2 million users across 12 regions."
    )
    text, adjusted = ground_improved_answer(original, improved)
    assert adjusted is True
    assert "40%" in text
    assert "2 million" not in text and "12 regions" not in text


def test_grounded_answer_is_unchanged():
    original = "We used Postgres and indexes on user id."
    improved = "We used PostgreSQL with an index on the user ID column to speed up lookups."
    assert ground_improved_answer(original, improved) == (improved, False)


def test_improved_answer_is_length_capped():
    text, adjusted = ground_improved_answer("x", "word " * (MAX_IMPROVED_WORDS + 50))
    assert adjusted
    assert len(text.split()) == MAX_IMPROVED_WORDS


def test_finalize_fills_legacy_ideal_answer_and_dedupes():
    data = finalize_evaluation(
        {
            "score": 14,
            "strengths": [],
            "missing_points": [],
            "feedback": "",
            "ideal_answer": "",
            "improved_answer": "A clearer version.",
            "concepts_to_learn": ["Caching", "caching", " "],
            "question_type": "technical",
            "rubric": {"correctness": 7},
        },
        "my answer",
    )
    assert data["score"] == 10
    assert data["ideal_answer"] == "A clearer version."
    assert data["concepts_to_learn"] == ["Caching"]
    assert data["version"] == 2


def test_evaluation_v2_through_api(client, register, started_interview, fake_llm, mongo):
    def evaluation(prompt):
        return {
            "score": 6,
            "strengths": ["Named the right tool"],
            "missing_points": ["Eviction policy"],
            "feedback": "Explain trade-offs.",
            "question_type": "technical",
            "score_explanation": "Correct idea but no trade-offs.",
            "rubric": {"correctness": 7, "completeness": 5, "reasoning": 5, "examples": 6, "tradeoffs": 3, "task": 9},
            "weak_reasoning": ["Assumed the cache is always fresh"],
            "improved_answer": "I used Redis as a cache. It handled 5000 requests per second.",
            "concepts_to_learn": ["Cache invalidation"],
            "revision_topics": ["Caching strategies"],
        }

    fake_llm.overrides["Evaluation"] = evaluation
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    body = client.post(
        f"/api/interview/respond/{interview_id}",
        headers=headers,
        json={"question_number": q["question_number"], "answer": "I used Redis as a cache"},
    ).json()

    ev = body["evaluation"]
    assert ev["version"] == 2
    assert ev["score_explanation"] == "Correct idea but no trade-offs."
    assert ev["rubric"] == {"correctness": 7, "completeness": 5, "reasoning": 5, "examples": 6, "tradeoffs": 3}
    # "5000 requests per second" was never said by the candidate.
    assert ev["improved_answer"] == "I used Redis as a cache."
    assert ev["grounding_adjusted"] is True
    assert ev["ideal_answer"] == "I used Redis as a cache."
    assert ev["concepts_to_learn"] == ["Cache invalidation"]

    prompt = next(c["prompt"] for c in fake_llm.calls if c["schema"] == "Evaluation")
    assert "Use ONLY facts, numbers" in prompt
    assert "must not be presented as the candidate's knowledge" in prompt


def test_report_includes_per_question_detail(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    while True:
        body = client.post(
            f"/api/interview/respond/{interview_id}",
            headers=headers,
            json={"question_number": q["question_number"], "answer": "answer"},
        ).json()
        if body["completed"]:
            break
        q = body["next_question"]
    report = wait_for_report(client, headers, interview_id)
    assert len(report["questions"]) == report["total_questions"]
    first = report["questions"][0]
    assert first["answer"] == "answer"
    assert first["evaluation"]["score"] == 7
    assert first["rationale"]
    assert "project_claims" in report
