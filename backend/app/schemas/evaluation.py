from typing import List, Literal, Optional

from pydantic import BaseModel, Field

ClaimAssessment = Literal[
    "supported", "partially_supported", "needs_clarification", "not_addressed"
]

TECHNICAL_RUBRIC = ("correctness", "completeness", "reasoning", "examples", "tradeoffs")
STAR_RUBRIC = ("situation", "task", "action", "result")


class Rubric(BaseModel):
    """0-10 per criterion. Technical questions use the first five keys,
    behavioral questions use STAR. Unused keys are left as None."""

    correctness: Optional[int] = None
    completeness: Optional[int] = None
    reasoning: Optional[int] = None
    examples: Optional[int] = None
    tradeoffs: Optional[int] = None
    situation: Optional[int] = None
    task: Optional[int] = None
    action: Optional[int] = None
    result: Optional[int] = None


class CommunicationFeedback(BaseModel):
    """Delivery feedback (M6). Describes the answer, never the person."""

    structure: Literal["clear", "partially_clear", "unstructured"] = "partially_clear"
    main_point: Literal["early", "late", "never"] = "early"
    addressed_question: Literal["fully", "partially", "no"] = "fully"
    notes: List[str] = Field(default_factory=list)
    tips: List[str] = Field(default_factory=list)


class Evaluation(BaseModel):
    # Original fields (always present; legacy reports rely on them).
    score: int
    strengths: List[str]
    missing_points: List[str]
    feedback: str
    # Kept for legacy consumers. Filled from ``improved_answer`` when empty.
    ideal_answer: str = ""

    # Adaptive interviewer (M4) -- optional.
    follow_up_focus: Optional[str] = None
    claim_assessment: Optional[ClaimAssessment] = None
    confirmed_details: List[str] = Field(default_factory=list)

    # Answer Improvement Engine (M5) -- optional so legacy data validates.
    question_type: Literal["technical", "behavioral"] = "technical"
    score_explanation: str = ""
    rubric: Optional[Rubric] = None
    weak_reasoning: List[str] = Field(default_factory=list)
    improved_answer: str = ""
    concepts_to_learn: List[str] = Field(default_factory=list)
    revision_topics: List[str] = Field(default_factory=list)

    # Communication Coach (M6) -- optional.
    communication: Optional[CommunicationFeedback] = None
