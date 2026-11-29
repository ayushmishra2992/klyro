from typing import List, Literal

from pydantic import BaseModel, Field

UserStatus = Literal["todo", "in_progress", "done"]


class RoadmapItemContent(BaseModel):
    topic_key: str
    activities: List[str] = Field(default_factory=list)
    practice_questions: List[str] = Field(default_factory=list)


class RoadmapContent(BaseModel):
    """LLM output: activities and practice questions per ranked topic."""

    items: List[RoadmapItemContent] = Field(default_factory=list)


class RoadmapStatusUpdate(BaseModel):
    # "verified" is set only by the system after a reassessment.
    status: UserStatus
