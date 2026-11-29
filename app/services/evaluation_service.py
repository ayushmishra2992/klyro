from fastapi import HTTPException  # type: ignore

from app.core.logger import logger
from app.repositories.interview_repository import (
    get_interview_session,
    save_evaluation,
    update_interview_session,
)
from app.schemas.evaluation import Evaluation
from app.services import llm_service
from app.services.answer_improvement import finalize_evaluation
from app.services.communication import compute_metrics, metrics_for_prompt
from app.services.prompts import PROMPT_VERSIONS, evaluation_prompt
from app.services.answer_service import validate_question_number


def _response(question_number: int, evaluation: dict) -> dict:
    return {"question_number": question_number, **evaluation}


async def evaluate_answer(interview_id: str, question_number: int):
    interview = await get_interview_session(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    question = validate_question_number(interview, question_number)

    if question.get("evaluation") is not None:
        return _response(question_number, question["evaluation"])

    if question.get("answer") is None:
        raise HTTPException(status_code=400, detail="Answer not submitted.")

    claim = None
    if question.get("claim_id"):
        claim = next(
            (c for c in (interview.get("state") or {}).get("claims", []) if c.get("id") == question["claim_id"]),
            None,
        )

    # Communication Coach: deterministic delivery metrics (approximate).
    metrics = compute_metrics(question["answer"], question.get("answer_meta"))

    prompt = evaluation_prompt(
        question=question["question"],
        answer=question["answer"],
        skill=question["skill"],
        kind=question.get("kind"),
        claim=claim,
        delivery=metrics_for_prompt(metrics),
    )
    evaluation = await llm_service.invoke_structured(Evaluation, prompt, purpose="evaluation")
    # v2 rules: rubric matches question type, improved answer stays grounded
    # in the candidate's own words, concepts to learn kept separate.
    data = finalize_evaluation(evaluation.model_dump(), question["answer"])
    data["prompt_version"] = PROMPT_VERSIONS["evaluation"]
    data["communication_metrics"] = metrics

    await save_evaluation(interview_id, question_number, data)

    # Recompute the running total from stored state (avoids stale reads).
    fresh = await get_interview_session(interview_id)
    overall_score = sum(
        q["evaluation"]["score"] for q in fresh["questions"] if q.get("evaluation")
    )
    await update_interview_session(interview_id, {"overall_score": overall_score})

    logger.info(
        "Question evaluated | interview=%s question=%s score=%s",
        interview_id, question_number, data["score"],
    )
    return _response(question_number, data)
