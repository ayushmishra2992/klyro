from tests.conftest import wait_for_report
"""M6.2 answer timing metadata + M6.3 Communication Coach."""
from app.services.answer_meta import sanitize_answer_meta
from app.services.communication import compute_metrics, count_fillers, summarise

VOICE_META = {
    "mode": "voice",
    "latency_ms": 2000,
    "duration_ms": 62000,
    "word_count": 120,
    "pauses": [{"at_ms": 10000, "length_ms": 3500}, {"at_ms": 30000, "length_ms": 2100}],
    "segments": [{"t_ms": 2000, "text": "So basically"}, {"t_ms": 4000, "text": "we used um WebSockets"}],
}


# ---------------------------------------------------------------- answer_meta

def test_valid_meta_is_kept_and_sorted():
    meta = sanitize_answer_meta({**VOICE_META, "segments": list(reversed(VOICE_META["segments"]))})
    assert meta["mode"] == "voice"
    assert [s["t_ms"] for s in meta["segments"]] == [2000, 4000]


def test_invalid_meta_is_dropped_not_rejected():
    assert sanitize_answer_meta(None) is None
    assert sanitize_answer_meta("nonsense") is None
    assert sanitize_answer_meta({**VOICE_META, "mode": "video"}) is None
    assert sanitize_answer_meta({**VOICE_META, "duration_ms": -5}) is None


def test_meta_lists_are_capped_and_size_limited():
    many = {**VOICE_META, "segments": [{"t_ms": i, "text": "w"} for i in range(500)]}
    assert len(sanitize_answer_meta(many)["segments"]) == 200
    huge = {**VOICE_META, "segments": [{"t_ms": 1, "text": "x" * 400}] * 150}
    assert sanitize_answer_meta(huge) is None  # over MAX_ANSWER_META_KB


# ---------------------------------------------------------------- metrics

def test_fillers_counted_as_lower_bound_without_like():
    assert count_fillers("Um, I like Go. Basically, um, you know, it is fast.") == {
        "um": 2,
        "basically": 1,
        "you know": 1,
    }


def test_voice_metrics():
    answer = "word " * 120
    m = compute_metrics(answer, VOICE_META)
    assert m["duration_seconds"] == 62.0
    assert m["time_to_first_word_seconds"] == 2.0
    assert m["words_per_minute"] == 120  # 120 words over 60s of speaking
    assert m["long_pauses"] == 1 and m["longest_pause_seconds"] == 3.5
    assert m["length"] == "ok" and m["approximate"] is True


def test_long_and_short_answers():
    long_meta = {**VOICE_META, "latency_ms": 0, "duration_ms": 150000, "pauses": []}
    assert compute_metrics("a b c", long_meta)["length"] == "long"
    short_meta = {**VOICE_META, "latency_ms": 0, "duration_ms": 12000, "pauses": []}
    assert compute_metrics("a b c", short_meta)["length"] == "short"


def test_no_wpm_for_tiny_or_typed_answers():
    assert compute_metrics("hi", {"mode": "voice", "latency_ms": 0, "duration_ms": 3000, "pauses": []})["words_per_minute"] is None
    typed = compute_metrics("word " * 10, {"mode": "typed", "duration_ms": 90000, "pauses": [], "segments": []})
    assert typed["words_per_minute"] is None and typed["length"] == "short"


def test_legacy_answer_without_meta():
    m = compute_metrics("word " * 100, None)
    assert m["duration_seconds"] is None and m["length"] == "ok"


# ---------------------------------------------------------------- through the API

def _respond(client, headers, interview_id, number, answer, meta=None):
    body = {"question_number": number, "answer": answer}
    if meta is not None:
        body["answer_meta"] = meta
    return client.post(f"/api/interview/respond/{interview_id}", headers=headers, json=body)


def test_meta_is_stored_with_the_answer_and_feeds_the_evaluator(client, register, started_interview, fake_llm, mongo):
    def evaluation(prompt):
        return {
            "score": 7,
            "strengths": ["s"],
            "missing_points": [],
            "feedback": "f",
            "communication": {
                "structure": "partially_clear",
                "main_point": "late",
                "addressed_question": "fully",
                "notes": ["Took about 40 seconds before the main idea."],
                "tips": ["Lead with the answer."],
            },
        }

    fake_llm.overrides["Evaluation"] = evaluation
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    r = _respond(client, headers, interview_id, q["question_number"], "So basically we used um WebSockets", VOICE_META)
    assert r.status_code == 200, r.text

    stored = mongo.interview_sessions.find_one({})["questions"][0]
    assert stored["answer_meta"]["latency_ms"] == 2000
    ev = stored["evaluation"]
    assert ev["communication"]["main_point"] == "late"
    assert ev["communication_metrics"]["long_pauses"] == 1
    assert ev["communication_metrics"]["fillers"] == {"um": 1, "basically": 1}

    prompt = next(c["prompt"] for c in fake_llm.calls if c["schema"] == "Evaluation")
    assert "Measured delivery (approximate, from the browser)" in prompt
    assert "long_pauses=1" in prompt
    assert "NEVER infer or comment on confidence, nervousness, honesty, personality" in prompt


def test_invalid_meta_does_not_block_the_answer(client, register, started_interview, mongo):
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    r = _respond(client, headers, interview_id, q["question_number"], "an answer", {"mode": "video", "duration_ms": -1})
    assert r.status_code == 200
    assert "answer_meta" not in mongo.interview_sessions.find_one({})["questions"][0]


def test_old_clients_without_meta_still_work(client, register, started_interview, mongo):
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    assert _respond(client, headers, interview_id, q["question_number"], "word " * 50).status_code == 200
    metrics = mongo.interview_sessions.find_one({})["questions"][0]["evaluation"]["communication_metrics"]
    assert metrics["duration_seconds"] is None and metrics["length"] == "ok"


def test_report_has_communication_summary_and_timing(client, register, started_interview):
    headers = register()
    interview_id = started_interview(headers)
    q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
    while True:
        body = _respond(client, headers, interview_id, q["question_number"], "word " * 120, VOICE_META).json()
        if body["completed"]:
            break
        q = body["next_question"]
    report = wait_for_report(client, headers, interview_id)
    summary = report["communication_summary"]
    assert summary["voice_answers"] == report["total_questions"]
    assert summary["average_wpm"] == 120
    assert summary["long_pauses"] == report["total_questions"]
    assert report["questions"][0]["answer_meta"]["segments"]


def test_summary_is_none_for_legacy_reports():
    assert summarise([{"evaluation": {"score": 5}}]) is None
