from app.services.prompts.common import DATA_RULE, tagged


def session_design_prompt(resume_analysis, job_analysis, skill_gap) -> str:
    return f"""
You are an experienced technical interviewer.

{DATA_RULE}

Candidate resume (structured):
{tagged("resume", resume_analysis)}

Job description (structured):
{tagged("job_description", job_analysis)}

Skill gap analysis:
{skill_gap}

Design an interview session. Do NOT generate interview questions.

Generate ONLY:
1. interview_title
2. difficulty
3. estimated_duration
4. total_questions
5. categories
6. instructions

Rules:
- estimated_duration MUST be between 5 and 8 minutes.
- total_questions MUST be between 5 and 8.
- difficulty must be one of: Easy, Medium, Hard.
- categories may only contain: Technical, Projects, Behavioral, HR, Problem Solving, System Design.
- instructions must contain exactly 3 short tips.
"""


PERSONAS = {
    "friendly": (
        "You are a warm, encouraging interviewer. Use simple, supportive phrasing and "
        "make the candidate comfortable, while still assessing real understanding."
    ),
    "technical": (
        "You are a precise, neutral technical interviewer. Ask clear, focused questions "
        "about concepts and practical usage."
    ),
    "senior": (
        "You are a senior engineer interviewing a peer. Probe reasoning: why a choice "
        "was made, the trade-offs, failure modes and what they would do differently."
    ),
    "pressure": (
        "You are a brisk, demanding interviewer. Be direct and concise, challenge "
        "assumptions and ask for specifics, but stay professional and respectful: "
        "never insult, mock or demean the candidate."
    ),
}

KIND_INSTRUCTIONS = {
    "next_topic": "Ask a new primary question about the focus topic.",
    "follow_up": (
        "Ask ONE follow-up question that probes the gap described below. Refer naturally "
        "to what the candidate actually said; do not repeat the previous question."
    ),
    "project_defense": (
        "Ask ONE question about the candidate's project and the resume claim below: "
        "architecture, database design, authentication/authorization, scalability, "
        "security, technology choices, challenges, trade-offs or their personal "
        "contribution. Phrase it neutrally and curiously (for example 'Walk me through "
        "how you...'). Never imply the claim is false or accuse the candidate."
    ),
}

DIFFICULTY_TEXT = {
    1: "very approachable",
    2: "easy",
    3: "intermediate",
    4: "challenging",
    5: "advanced",
}


def _claim_context(claim: dict) -> str:
    technologies = ", ".join(claim.get("technologies") or []) or "not stated"
    contributions = "; ".join(claim.get("contributions") or []) or "not stated"
    return (
        "Project context (extracted from the resume; NOT yet verified):\n"
        + tagged(
            "resume",
            f"Project: {claim['project']}\n"
            f"Technologies: {technologies}\n"
            f"Stated contributions: {contributions}\n"
            f"Claim: {claim['text']}",
        )
    )


def adaptive_question_prompt(
    *,
    mode: str,
    kind: str,
    role: str,
    difficulty_level: int,
    topic: str,
    probe: str | None,
    claim: dict | None,
    recent: list[dict],
    covered_topics: list[str],
    number: int,
) -> str:
    """Prompt for the next live-interview question (v2, adaptive)."""
    history = "\n".join(
        f"Q{item['question_number']}: {item['question']}\n"
        + tagged("candidate_answer", (item.get("answer") or "")[:600])
        for item in recent
    ) or "(no previous questions)"

    probe_line = f"Gap to probe: {probe}" if probe else ""
    claim_block = _claim_context(claim) if claim else ""

    return f"""
{PERSONAS.get(mode, PERSONAS["technical"])}

You are conducting a LIVE spoken interview for the role: {role}.

{DATA_RULE}

Question number: {number}
Question type: {kind}
Focus topic: {topic}
Target difficulty: {DIFFICULTY_TEXT.get(difficulty_level, "intermediate")} ({difficulty_level}/5)
{probe_line}
Topics already covered (do not repeat them unless this is a follow-up): {", ".join(covered_topics) or "none"}

{claim_block}

Recent conversation:
{history}

Task: {KIND_INSTRUCTIONS.get(kind, KIND_INSTRUCTIONS["next_topic"])}

Rules:
- Generate exactly ONE question that sounds natural when spoken aloud.
- It must be answerable in 30-90 seconds; keep it under ~35 words.
- Ask one thing only. No coding exercises and no full system designs.
- Never invent or assume anything the candidate has not said. Do not state
  unverified resume claims as facts; refer to them as "your resume mentions".
- Do not repeat a question that was already asked.
"""


def evaluation_prompt(
    *,
    question: str,
    answer: str,
    skill: str,
    kind: str | None = None,
    claim: dict | None = None,
    delivery: str | None = None,
) -> str:
    delivery_block = ""
    if delivery:
        delivery_block = f"""
Measured delivery (approximate, from the browser): {delivery}

Also return communication feedback about HOW the answer was delivered:
- communication.structure: "clear", "partially_clear" or "unstructured".
- communication.main_point: "early" if the answer states its main point near
  the start, "late" if it gets there only after a long lead-in, "never".
- communication.addressed_question: "fully", "partially" or "no".
- communication.notes: short factual observations; cite the measurements when
  relevant (e.g. "took about 70 seconds before stating the main idea").
- communication.tips: 1-3 concrete delivery tips.
Rules for communication feedback:
- Judge only structure, clarity, pace, pauses, length and filler words.
- NEVER infer or comment on confidence, nervousness, honesty, personality,
  intelligence, accent or emotional state. These cannot be judged from this
  data and must not be mentioned.
- Filler-word counts are a lower bound; do not over-penalise them.
"""
    claim_block = ""
    if claim:
        claim_block = f"""
This question asked about a resume claim (unverified, extracted from the resume):
Project: {claim['project']}
Claim: {claim['text']}

Also assess the claim from the answer ONLY:
- claim_assessment: "supported" (specific, consistent detail), "partially_supported",
  "needs_clarification" (vague or inconsistent) or "not_addressed". This assesses
  the evidence in the answer; it is NOT a judgement of honesty. Never accuse the
  candidate of lying.
- confirmed_details: short facts the candidate explicitly stated about their own
  work (quote or closely paraphrase; never add details).
"""
    kind_label = f" ({kind})" if kind else ""
    return f"""
You are a senior software engineer conducting a live interview. Evaluate the
candidate's answer.

{DATA_RULE}

Question{kind_label}:
{question}

Skill being evaluated: {skill}

{tagged("candidate_answer", answer)}
{claim_block}{delivery_block}
Return:
- question_type: "behavioral" for questions about past experience, teamwork,
  conflict or motivation; otherwise "technical".
- score (0-10) and score_explanation: one or two sentences explaining the score.
- rubric (each 0-10):
  - technical: correctness, completeness, reasoning, examples, tradeoffs
  - behavioral (STAR): situation, task, action, result
- strengths: what the candidate did well, based only on the answer.
- missing_points: important concepts or details that were missing.
- weak_reasoning: specific steps in the candidate's reasoning that were
  unclear, unjustified or incorrect (empty if none).
- feedback: concise, actionable feedback.
- improved_answer: a better spoken version (30-90 seconds) of THE CANDIDATE'S
  OWN answer: reorganise and clarify what they said. Use ONLY facts, numbers,
  projects and experience the candidate actually mentioned. Do NOT add new
  experience, metrics, employers or technologies they did not mention.
- concepts_to_learn: concepts the candidate did NOT demonstrate that would
  strengthen the answer. These are study suggestions, not part of the
  improved answer, and must not be presented as the candidate's knowledge.
- revision_topics: short topic names to revise.
- follow_up_focus: the single most important gap worth one follow-up question,
  or null if the answer was complete.

Rules:
- Be fair and objective. Do not reward length for its own sake.
- Never invent statements the candidate did not make, and never assume they
  know something they did not demonstrate.
- If the answer is empty or off-topic, say so in score_explanation.
"""


def report_prompt(*, overall_score: float, evaluation_summary: str) -> str:
    return f"""
You are a senior engineering hiring manager.

Overall candidate score: {overall_score}/100

Per-question evaluations:
{evaluation_summary}

Generate the final interview report.

Rules:
- Do NOT change the overall score.
- overall_rating must be one of: Excellent, Good, Average, Needs Improvement.
- Summarize recurring strengths and recurring improvement areas.
- hiring_recommendation must be one of: Strong Hire, Hire, Borderline, Reject.
- final_feedback should be concise and professional.
"""
