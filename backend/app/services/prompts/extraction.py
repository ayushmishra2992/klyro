from app.services.prompts.common import DATA_RULE, tagged


def resume_analysis_prompt(resume_text: str) -> str:
    return f"""
You are an expert resume parser.

{DATA_RULE}

Extract:
- name, email, phone
- skills (list of skill names)
- projects (list of project names, kept for compatibility)
- experience (company, role)
- education (degree, college, cgpa; use "" when absent)
- projects_detailed: for each project on the resume:
  - name
  - summary (one sentence, from the resume)
  - technologies (as written on the resume)
  - stated_contributions (what the candidate says THEY did)
  - claims: specific statements worth discussing in an interview, each with a
    category: architecture, performance, scale, security, ownership, impact or
    other. Examples: "reduced API latency by 40%", "designed the database
    schema", "supports 10k concurrent users".

Rules:
- Extract only what the resume says. Never invent projects, numbers or
  technologies. Keep claims close to the resume's own wording.
- If a field is missing, use an empty string or an empty list.

{tagged("resume", resume_text)}
"""


def job_analysis_prompt(jd_text: str) -> str:
    return f"""
You are an expert ATS and technical recruiter.

{DATA_RULE}

Analyze this Job Description and extract the following fields.

1. title
2. required_skills
3. preferred_skills
4. responsibilities
5. education (degree, field)
6. experience (minimum_years, level)

Rules:
- minimum_years should be an integer.
- level should be one of: Internship, Fresher, Junior, Mid, Senior, Lead.
- If information is missing, infer the closest reasonable value.

{tagged("job_description", jd_text)}
"""


def recommendations_prompt(missing_skills: list[str]) -> str:
    return f"""
You are an experienced software engineering career mentor.

A candidate is missing these skills:

{", ".join(missing_skills)}

Generate recommendations. Return ONLY the information requested.

learning_roadmap: a list of learning steps.
priority: a list of skills ordered from highest priority to lowest.
project_suggestions: a list of project ideas.
courses: a list of recommended courses.

Keep every item short.
"""
