"""Deterministic test double for the LLM boundary (``llm_service._call_model``).

It returns valid instances of whatever Pydantic schema the service requests,
so the real service logic (validation, persistence, scoring, state handling)
runs unchanged in tests.
"""
from typing import Any, Callable


class FakeLLM:
    def __init__(self):
        self.calls: list[dict] = []
        self.question_counter = 0
        # Per-schema overrides: name -> dict | callable(prompt) -> dict
        self.overrides: dict[str, Any] = {}
        # Schema names that should raise (simulates provider failure).
        self.failing: set[str] = set()

    async def call(self, model: str, schema, prompt):
        name = schema.__name__
        self.calls.append({"model": model, "schema": name, "prompt": str(prompt)})
        if name in self.failing:
            raise RuntimeError(f"Simulated provider failure for {name}")
        override = self.overrides.get(name)
        if override is not None:
            data = override(str(prompt)) if callable(override) else override
            return schema.model_validate(data)
        builder: Callable | None = getattr(self, f"_{name}", None)
        if builder is None:
            raise AssertionError(f"FakeLLM has no default for schema {name}")
        return schema.model_validate(builder(str(prompt)))

    def count(self, schema_name: str) -> int:
        return sum(1 for c in self.calls if c["schema"] == schema_name)

    # ---- defaults -----------------------------------------------------
    def _ResumeAnalysis(self, prompt):
        return {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "000",
            "skills": ["Python", "FastAPI", "MongoDB"],
            "projects": ["Fleet management app"],
            "experience": [{"company": "Acme", "role": "Developer"}],
            "education": {"degree": "BSc", "college": "Uni", "cgpa": "8.0"},
        }

    def _JobAnalysis(self, prompt):
        return {
            "title": "Backend Engineer",
            "required_skills": ["Python", "Docker", "Kubernetes", "FastAPI"],
            "preferred_skills": ["AWS"],
            "responsibilities": ["Build APIs"],
            "education": {"degree": "BSc", "field": "CS"},
            "experience": {"minimum_years": 1, "level": "Junior"},
        }

    def _Recommendation(self, prompt):
        return {
            "learning_roadmap": ["Learn Docker"],
            "priority": ["docker"],
            "project_suggestions": ["Containerise an API"],
            "courses": ["Docker basics"],
        }

    def _InterviewSession(self, prompt):
        return {
            "interview_title": "Backend Engineer Interview",
            "difficulty": "Medium",
            "estimated_duration": 6,
            "total_questions": 5,
            "categories": ["Technical"],
            "instructions": ["Be concise", "Think aloud", "Ask questions"],
        }

    def _InterviewQuestion(self, prompt):
        self.question_counter += 1
        return {"question": f"Fake question {self.question_counter}?"}

    def _Evaluation(self, prompt):
        return {
            "score": 7,
            "strengths": ["Clear explanation"],
            "missing_points": ["Trade-offs"],
            "feedback": "Good answer.",
            "ideal_answer": "A stronger answer.",
        }

    def _InterviewReport(self, prompt):
        return {
            "overall_score": 0,
            "overall_rating": "Good",
            "strengths": ["Communication"],
            "improvement_areas": ["Depth"],
            "hiring_recommendation": "Hire",
            "final_feedback": "Solid interview.",
        }

    def _RoadmapContent(self, prompt):
        import re

        keys = re.findall(r"^- key: (\S+)$", prompt, flags=re.MULTILINE)
        return {
            "items": [
                {
                    "topic_key": key,
                    "activities": [f"Practise {key} with a worked example", f"Explain {key} trade-offs aloud"],
                    "practice_questions": [f"How would you use {key} in production?"],
                }
                for key in keys
            ]
        }

    def _Ping(self, prompt):
        return {"reply": "pong"}
