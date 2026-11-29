from typing import Any, Optional

from pydantic import BaseModel


class AnswerRequest(BaseModel):
    question_number: int
    answer: str
    # Optional browser timing metadata (M6). Validated leniently by
    # ``services.answer_meta.sanitize_answer_meta``: invalid metadata is
    # dropped rather than rejecting the answer.
    answer_meta: Optional[Any] = None
