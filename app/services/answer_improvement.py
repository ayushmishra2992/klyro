"""Deterministic post-processing for evaluation v2 (Answer Improvement Engine).

The prompt asks the model to build the improved answer only from what the
candidate said. These checks enforce the most important parts of that rule
without another LLM call:

* rubric keys match the question type (technical vs STAR) and are 0-10;
* sentences in the improved answer that introduce numbers the candidate
  never mentioned (fabricated metrics/experience) are removed;
* the improved answer is length-capped;
* concepts to learn are kept separate from the improved answer.
"""
import re

from app.schemas.evaluation import STAR_RUBRIC, TECHNICAL_RUBRIC

EVALUATION_VERSION = 2
MAX_IMPROVED_WORDS = 180

_NUMBER = re.compile(r"\b\d+(?:[.,]\d+)?%?")
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def _clamp(value, low=0, high=10):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return None


def clean_rubric(rubric: dict | None, question_type: str) -> dict | None:
    if not rubric:
        return None
    keys = STAR_RUBRIC if question_type == "behavioral" else TECHNICAL_RUBRIC
    cleaned = {k: _clamp(rubric.get(k)) for k in keys if rubric.get(k) is not None}
    cleaned = {k: v for k, v in cleaned.items() if v is not None}
    return cleaned or None


def ground_improved_answer(original: str, improved: str) -> tuple[str, bool]:
    """Remove sentences that introduce numbers absent from the candidate's
    answer, then cap the length. Returns (text, adjusted)."""
    if not improved:
        return "", False
    original_numbers = {n.rstrip("%").replace(",", ".") for n in _NUMBER.findall(original or "")}
    kept: list[str] = []
    adjusted = False
    for sentence in _SENTENCE.split(improved.strip()):
        numbers = {n.rstrip("%").replace(",", ".") for n in _NUMBER.findall(sentence)}
        if numbers - original_numbers:
            adjusted = True
            continue
        kept.append(sentence)
    text = " ".join(kept).strip()

    words = text.split()
    if len(words) > MAX_IMPROVED_WORDS:
        text = " ".join(words[:MAX_IMPROVED_WORDS]).rstrip(",;:") + "…"
        adjusted = True
    return text, adjusted


def _dedupe(items: list[str], exclude: set[str] | None = None) -> list[str]:
    seen = {e.lower() for e in (exclude or set())}
    out: list[str] = []
    for item in items or []:
        text = (item or "").strip()
        if text and text.lower() not in seen:
            seen.add(text.lower())
            out.append(text)
    return out


def finalize_evaluation(data: dict, candidate_answer: str) -> dict:
    """Apply v2 rules to a raw evaluation dict (mutates and returns it)."""
    data["score"] = _clamp(data.get("score")) or 0
    qtype = data.get("question_type") or "technical"
    data["question_type"] = qtype
    data["rubric"] = clean_rubric(data.get("rubric"), qtype)

    improved, adjusted = ground_improved_answer(candidate_answer, data.get("improved_answer") or "")
    data["improved_answer"] = improved
    data["grounding_adjusted"] = adjusted
    if not data.get("ideal_answer") and improved:
        # Legacy consumers read ``ideal_answer``.
        data["ideal_answer"] = improved

    data["concepts_to_learn"] = _dedupe(data.get("concepts_to_learn") or [])[:6]
    data["revision_topics"] = _dedupe(data.get("revision_topics") or [])[:6]
    data["weak_reasoning"] = _dedupe(data.get("weak_reasoning") or [])[:5]
    data["version"] = EVALUATION_VERSION
    return data
