"""Canonical skill names.

Two strings that refer to the same skill ("Node.js", "nodejs", "Node JS")
map to the same *key*, used for comparison and for the skill profile, and to
one human-readable *display* name.

The original NextRoundAI code compared skills after lower-casing and removing
spaces ("REST APIs" -> "restapis"). Those legacy forms are included in the
alias table so existing stored analyses map to the same keys.
"""
import re

# alias (lower-case, single-spaced) -> canonical display name
_ALIASES: dict[str, str] = {
    "js": "JavaScript",
    "javascript": "JavaScript",
    "es6": "JavaScript",
    "ts": "TypeScript",
    "typescript": "TypeScript",
    "node": "Node.js",
    "nodejs": "Node.js",
    "node js": "Node.js",
    "node.js": "Node.js",
    "react": "React",
    "reactjs": "React",
    "react.js": "React",
    "react js": "React",
    "next": "Next.js",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "vue": "Vue",
    "vuejs": "Vue",
    "vue.js": "Vue",
    "angularjs": "Angular",
    "angular": "Angular",
    "express": "Express",
    "expressjs": "Express",
    "express.js": "Express",
    "rest": "REST APIs",
    "rest api": "REST APIs",
    "rest apis": "REST APIs",
    "restapis": "REST APIs",
    "restapi": "REST APIs",
    "restful api": "REST APIs",
    "restful apis": "REST APIs",
    "restful services": "REST APIs",
    "graphql": "GraphQL",
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "psql": "PostgreSQL",
    "mongo": "MongoDB",
    "mongodb": "MongoDB",
    "mysql": "MySQL",
    "sql": "SQL",
    "nosql": "NoSQL",
    "k8s": "Kubernetes",
    "kubernetes": "Kubernetes",
    "docker": "Docker",
    "py": "Python",
    "python": "Python",
    "python3": "Python",
    "golang": "Go",
    "go": "Go",
    "c++": "C++",
    "cpp": "C++",
    "c#": "C#",
    "c sharp": "C#",
    "csharp": "C#",
    ".net": ".NET",
    "dotnet": ".NET",
    ".net core": ".NET",
    "java": "Java",
    "spring boot": "Spring Boot",
    "springboot": "Spring Boot",
    "aws": "AWS",
    "amazon web services": "AWS",
    "gcp": "Google Cloud",
    "google cloud platform": "Google Cloud",
    "google cloud": "Google Cloud",
    "azure": "Azure",
    "microsoft azure": "Azure",
    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "ci cd": "CI/CD",
    "git": "Git",
    "github": "GitHub",
    "ml": "Machine Learning",
    "machine learning": "Machine Learning",
    "machinelearning": "Machine Learning",
    "dl": "Deep Learning",
    "deep learning": "Deep Learning",
    "nlp": "NLP",
    "llm": "LLMs",
    "llms": "LLMs",
    "large language models": "LLMs",
    "genai": "Generative AI",
    "generative ai": "Generative AI",
    "langchain": "LangChain",
    "langgraph": "LangGraph",
    "rag": "RAG",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "html": "HTML",
    "html5": "HTML",
    "css": "CSS",
    "css3": "CSS",
    "tailwind": "Tailwind CSS",
    "tailwindcss": "Tailwind CSS",
    "tailwind css": "Tailwind CSS",
    "redis": "Redis",
    "kafka": "Kafka",
    "apache kafka": "Kafka",
    "dsa": "Data Structures & Algorithms",
    "data structures": "Data Structures & Algorithms",
    "algorithms": "Data Structures & Algorithms",
    "data structures and algorithms": "Data Structures & Algorithms",
    "oop": "Object-Oriented Programming",
    "oops": "Object-Oriented Programming",
    "object oriented programming": "Object-Oriented Programming",
    "system design": "System Design",
    "systemdesign": "System Design",
    "microservices": "Microservices",
    "micro services": "Microservices",
    "vector databases": "Vector Databases",
    "vectordatabases": "Vector Databases",
    "vector db": "Vector Databases",
}


def _clean(name: str) -> str:
    text = (name or "").strip().lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip(" .,;:")


def _key_of(text: str) -> str:
    # Keep letters, digits, + and # (C++, C#); drop spaces, dots, dashes...
    return re.sub(r"[^a-z0-9+#]", "", text.lower())


# Build lookup by compact key so "Node JS", "node-js" and "nodejs" collide.
_BY_KEY: dict[str, str] = {}
for _alias, _display in _ALIASES.items():
    _BY_KEY.setdefault(_key_of(_alias), _display)


def display_skill(name: str) -> str:
    """Human-readable canonical name for a skill."""
    cleaned = _clean(name)
    if not cleaned:
        return ""
    known = _ALIASES.get(cleaned) or _BY_KEY.get(_key_of(cleaned))
    if known:
        return known
    # Unknown skill: keep the original wording, tidy whitespace.
    return re.sub(r"\s+", " ", (name or "").strip())


def canonical_skill(name: str) -> str:
    """Stable comparison key for a skill ("" for empty input)."""
    display = display_skill(name)
    return _key_of(display) if display else ""


def unique_skills(names: list[str]) -> list[str]:
    """Deduplicate by canonical key, keeping first display form and order."""
    seen: set[str] = set()
    result: list[str] = []
    for name in names or []:
        key = canonical_skill(name)
        if key and key not in seen:
            seen.add(key)
            result.append(display_skill(name))
    return result
