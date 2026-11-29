from datetime import datetime, timezone


def interview_session_document(
    user_id: str,
    job_id: str,
    session: dict,
    mode: str = "technical",
    focus: str = "general",
    state: dict | None = None,
):
    """New interview document.

    ``mode``, ``focus`` and ``state`` were added by Klyro (adaptive
    interviewer). Documents created by the original code lack them; the
    interview graph builds a state lazily for those.
    """
    now = datetime.now(timezone.utc)
    return {
        "user_id": user_id,
        "job_id": job_id,
        "session": session,
        "mode": mode,
        "focus": focus,
        "state": state,
        "status": "created",
        "current_question": 0,
        "overall_score": 0,
        "completed": False,
        "questions": [],
        "created_at": now,
        "updated_at": now,
    }
