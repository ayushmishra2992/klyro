from pydantic import BaseModel
from typing import List, Dict, Any
from typing import Optional


# ---------------------------------
# Generic API Response
# ---------------------------------

class ApiResponse(BaseModel):
    success: bool
    message: str


# ---------------------------------
# Interview Create Response
# ---------------------------------

class InterviewSessionResponse(BaseModel):

    interview_id: str
    interview_title: str
    difficulty: str
    categories: List[str]
    total_questions: int
    estimated_duration: int
    instructions: List[str]
    status: str
    mode: Optional[str] = None
    focus: Optional[str] = None

# ---------------------------------
# Start Interview Response
# ---------------------------------

class StartInterviewResponse(BaseModel):

    interview_id: str

    status: str

    current_question: int

    total_questions: int
    

# ---------------------------------
# Question Response
# ---------------------------------

class InterviewQuestionResponse(BaseModel):

    question_number: int

    skill: str

    difficulty: str

    question: str

    # Adaptive interviewer metadata (absent for legacy questions)
    kind: Optional[str] = None

    rationale: Optional[str] = None

    topic: Optional[str] = None


# ---------------------------------
# Answer Response
# ---------------------------------

class SubmitAnswerResponse(BaseModel):

    message: str


# ---------------------------------
# Evaluation Response
# ---------------------------------

class EvaluationResponse(BaseModel):

    question_number: int

    score: float

    strengths: List[str]

    missing_points: List[str]

    feedback: str

    ideal_answer: str


# ---------------------------------
# Interview Turn Response
# ---------------------------------



class InterviewTurnResponse(BaseModel):

    evaluation: Dict[str, Any]

    completed: bool

    next_question: Optional[Dict[str, Any]] = None

    report: Optional[Dict[str, Any]] = None

    # M8.4: "pending" while the report is generated in the background.
    report_status: Optional[str] = None
# ---------------------------------
# Interview Report Response
# ---------------------------------

class InterviewReportResponse(BaseModel):

    overall_score: float

    overall_rating: str

    strengths: List[str]

    improvement_areas: List[str]

    hiring_recommendation: str

    final_feedback: str