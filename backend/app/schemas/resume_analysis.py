from typing import List, Literal

from pydantic import BaseModel, Field


class Experience(BaseModel):
    company: str
    role: str


class Education(BaseModel):
    degree: str
    college: str
    cgpa: str


ClaimCategory = Literal[
    "architecture", "performance", "scale", "security", "ownership", "impact", "other"
]


class ProjectClaim(BaseModel):
    """A statement made on the resume, e.g. "reduced latency by 40%"."""

    text: str
    category: ClaimCategory = "other"


class ProjectDetail(BaseModel):
    name: str
    summary: str = ""
    technologies: List[str] = Field(default_factory=list)
    stated_contributions: List[str] = Field(default_factory=list)
    claims: List[ProjectClaim] = Field(default_factory=list)


class ResumeAnalysis(BaseModel):
    name: str
    email: str
    phone: str
    skills: list[str]
    # Original flat list, kept for backward compatibility.
    projects: list[str]
    experience: list[Experience]
    education: Education
    # Klyro v2: structured projects for Project Defense (optional).
    projects_detailed: List[ProjectDetail] = Field(default_factory=list)
