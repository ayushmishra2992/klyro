from typing import Literal

from pydantic import BaseModel

InterviewMode = Literal["friendly", "technical", "senior", "pressure"]
InterviewFocus = Literal["general", "projects"]

DEFAULT_MODE: InterviewMode = "technical"
DEFAULT_FOCUS: InterviewFocus = "general"


class CreateInterviewRequest(BaseModel):
    mode: InterviewMode = DEFAULT_MODE
    focus: InterviewFocus = DEFAULT_FOCUS
