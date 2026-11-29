"""Versioned prompt templates for every LLM call.

Each builder returns the full prompt string. ``PROMPT_VERSIONS`` records the
current version of each prompt; services store it with their output so a
change in wording can be traced in stored data.

Untrusted text (resume, job description, candidate answers) is always wrapped
in XML-style tags, and the model is told to treat it as data only. This
reduces prompt-injection risk from uploaded documents.
"""
from app.services.prompts.extraction import (
    job_analysis_prompt,
    recommendations_prompt,
    resume_analysis_prompt,
)
from app.services.prompts.interview import (
    adaptive_question_prompt,
    evaluation_prompt,
    report_prompt,
    session_design_prompt,
)
from app.services.prompts.roadmap import roadmap_prompt

PROMPT_VERSIONS = {
    "resume_analysis": 2,  # v2: structured projects and claims
    "job_analysis": 1,
    "recommendations": 1,
    "session_design": 1,
    "question": 2,  # v2: adaptive (mode, context, follow-ups, project defense)
    "evaluation": 4,  # v4: + communication feedback from measured delivery
    "report": 1,
    "roadmap": 1,
}

__all__ = [
    "PROMPT_VERSIONS",
    "adaptive_question_prompt",
    "evaluation_prompt",
    "job_analysis_prompt",
    "recommendations_prompt",
    "report_prompt",
    "resume_analysis_prompt",
    "roadmap_prompt",
    "session_design_prompt",
]
