# Klyro — AI Interview Intelligence

*Your Next Interview, Decoded.*

| Folder | What it is | Docs |
|---|---|---|
| `frontend/` | Next.js app | [frontend/README.md](frontend/README.md) |
| `backend/` | FastAPI API | [backend/README.md](backend/README.md) |

Project documents:

- [PROJECT_AUDIT.md](PROJECT_AUDIT.md): audit of the original codebase and the current status
- [FEATURE_IMPLEMENTATION_PLAN.md](FEATURE_IMPLEMENTATION_PLAN.md): roadmap and milestone progress
- [NOTICE.md](NOTICE.md): attribution. Klyro is built on NextRoundAI by Shivam Sharma.

## Quick start

```bash
# 1. Backend
cd backend
python -m venv .venv && .venv/Scripts/activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                                 # fill in MONGO_URI, JWT_SECRET, OPENROUTER_API_KEY, ...
uvicorn app.main:app --reload --port 8000

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev                                          # http://localhost:3000
```

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest   # needs local MongoDB; uses the klyro_test database
cd frontend && npm test && npm run lint
```
