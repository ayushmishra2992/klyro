# Klyro — Project Audit (Phase Zero)

**Date:** 2026-11-25
**Scope:** Full read-through of `frontend/` and `backend/` as cloned from the original NextRoundAI repositories, plus local build and smoke-test verification.
**Status:** The audit below describes the original NextRoundAI code as of 2026-11-25. Milestones M1–M5 were implemented on 2026-11-26. **See §15 for what is now fixed and what remains.**

---

## 1. Executive summary

The codebase is a working but early-stage MVP. The core loop works end to end when credentials are present: sign up → upload resume (PDF) → paste a job description → AI analysis and skill gap → AI-generated voice interview → per-answer evaluation → final report → PDF export.

Before adding new features, three things need attention:

1. **Security gaps.** Several interview and skill-gap endpoints have no authentication and take `user_id` from the query string. Anyone with an interview ID can read or drive another user's interview.
2. **Data-correctness bugs.** Resumes, job analyses and skill gaps are inserted repeatedly but read back with an unsorted `find_one`, so the **oldest** record wins. Replacing a resume or re-running analysis does not affect later interviews.
3. **LangGraph is not used.** It appears in `requirements.txt` and the README, but nothing imports it. All AI calls are single-shot LangChain `with_structured_output` calls. The "adaptive interviewer" does not exist yet.

There are **no automated tests**, **no LICENSE file**, and **no `.env.example`** in either repository.

---

## 2. Repository layout (verified)

```
Klyro/                      ← not a git repo
├── package-lock.json       ← empty stub ({"name": "Klyro", "packages": {}}); safe to remove later
├── frontend/               ← git repo, origin: github.com/Shivamsharma9425/NextRoundAI-frontend
│   ├── src/app/            ← Next.js App Router pages
│   ├── src/components/     ← auth, dashboard, interview, report, skeletons, ui (shadcn)
│   ├── src/services/       ← axios API wrappers
│   ├── src/providers/      ← Auth, Query, Theme providers
│   ├── src/lib/            ← axios instance, PDF generation, zod validation
│   └── public/             ← avatar.png, welcome.mp3, README screenshots
└── backend/                ← git repo, origin: github.com/Shivamsharma9425/NextRoundAI-backend
    └── app/
        ├── main.py         ← FastAPI entry point, CORS, router registration
        ├── api/            ← routers
        ├── services/       ← business logic + LLM calls
        ├── repositories/   ← Motor (async MongoDB) data access
        ├── models/         ← dict "document factories" (not ODM models)
        ├── schemas/        ← Pydantic request/response and LLM output schemas
        ├── core/           ← JWT, bcrypt, logger, tenacity retry
        └── database/       ← Motor client
```

Both sub-repos keep their full original git history, which should be preserved.

---

## 3. Verified technology stack

| Layer | Documented | Actually in code |
|---|---|---|
| Frontend | Next.js, React, TS | **Next.js 16.2.9**, **React 19.2.4**, TypeScript 5, **Tailwind v4**, shadcn (`base-nova` style on `@base-ui/react`), framer-motion, TanStack Query (installed but barely used), react-hook-form + zod 4, sonner, jsPDF, recharts, react-gauge-component, react-speech-recognition |
| Backend | FastAPI, Python, MongoDB | **FastAPI 0.138**, Pydantic 2.13, **Motor 3.7** (async), python-jose (JWT), passlib + bcrypt, PyMuPDF (PDF text), Cloudinary (file storage), tenacity (retry) |
| AI | LangChain, LangGraph, OpenRouter | **LangChain `ChatOpenAI` pointed at OpenRouter** with a 3-model fallback list. **LangGraph is installed but never imported.** |
| Speech | — | Browser **Web Speech API** for both speech-to-text (`react-speech-recognition`) and text-to-speech (`speechSynthesis`). **No audio is recorded or sent to the backend.** |
| Hosting (original) | Vercel + Railway | `Procfile` for Railway; CORS allows `localhost:3000` and the original Vercel URL |

Local toolchain on this machine: Node 24.21, npm 11.19, Python 3.14.7, MongoDB 8.2 (running on `127.0.0.1:27017`).

---

## 4. Architecture

```
Browser (Next.js, all pages are client components)
  │  axios → {NEXT_PUBLIC_API_URL}/api, Bearer token from localStorage["access_token"]
  │  Web Speech API (STT + TTS), getUserMedia (camera preview only, not recorded)
  ▼
FastAPI (app/main.py)
  api/ → services/ → repositories/ → MongoDB database "nextround"
                └──→ llm_service.get_llm(model) → OpenRouter (OpenAI-compatible)
                └──→ cloudinary_service → Cloudinary (resume PDFs, raw upload)
```

- **State management (frontend):** local `useState` per page, plus `AuthContext`. TanStack Query is configured but no page uses `useQuery`. Some state lives in `localStorage` (`skill-gap`, `nr-settings`).
- **Route protection:** none. There is no Next.js middleware and no layout guard. Dashboard pages render for logged-out users, and their API calls fail with 403/401.

---

## 5. Backend audit

### 5.1 API routes

All routes are mounted under `/api`.

| Method | Path | Auth | Purpose | Notes |
|---|---|---|---|---|
| GET | `/health` | ❌ | Health check; **returns collection names** | Leaks schema info; fails if Mongo is down |
| GET | `/test_llm/test` | ❌ | Calls the LLM with "hi" | **Public endpoint that spends LLM credits**; returns `null` |
| POST | `/auth/signup` | ❌ | Create user | Returns 200 + "User already exists" instead of 409 |
| POST | `/auth/login` | ❌ | Returns JWT (HS256, 1 day) | Returns 200 with `success:false` on bad credentials |
| GET | `/users/me` | ✅ | Current user | |
| GET | `/users/profile` | ✅ | Name, email, created_at | Unused by frontend |
| POST | `/resume/upload` | ✅ | PDF → temp file → PyMuPDF text → Cloudinary → Mongo | See §5.5 |
| GET | `/resume/my-resume` | ✅ | User's resume (**oldest**) | Returns `null` (200) if none |
| POST | `/resume/analyze` | ✅ | LLM parse of resume text | Upserts `resume_profiles` |
| GET | `/resume/analysis` | ✅ | Get resume analysis | |
| POST | `/job/upload` | ✅ | Save JD text | |
| GET | `/job/my-jobs` | ✅ | List user's JDs | Unsorted; frontend treats `[0]` as "latest" (it is actually the oldest) |
| POST | `/job/analyze/{job_id}` | ✅ | LLM JD analysis | **No ownership check** on `job_id` |
| POST | `/job/skill-gap/{job_id}?resume_id&user_id` | ❌ | Skill gap + LLM recommendations | **Unauthenticated, user_id from query** |
| POST | `/interview/create/{job_id}?user_id` | ❌ | LLM designs session metadata | **Unauthenticated, user_id from query** |
| POST | `/interview/start/{id}` | ❌ | Set status `in_progress` | **Unauthenticated, no owner check** |
| POST | `/interview/next/{id}` | ❌ | Generate next question (or report) | **Unauthenticated**; leaks report |
| POST | `/interview/answer/{id}` | ❌ | Save answer only | Unused by frontend |
| POST | `/interview/respond/{id}` | ❌ | Save answer → evaluate → next question/report | **Unauthenticated**; main interview endpoint |
| GET | `/interview/my-interviews` | ✅ | History list | |
| GET | `/interview/report/{id}` | ✅ | Report (owner-checked) | `KeyError` → 500 if report not generated yet |
| DELETE | `/interview/{id}` | ✅ | Delete (owner-checked) | |
| GET | `/interview/stats` | ✅ | Total / average / best score | |

### 5.2 MongoDB collections

Database name is hard-coded as `"nextround"` in `backend/app/database/database.py:16`.

| Collection | Writer | Shape | Issues |
|---|---|---|---|
| `users` | `auth.signup` | `name, email, password(bcrypt), created_at` | No unique index on `email` (race → duplicate accounts) |
| `resumes` | `resume.upload` | `user_id, file_name, file_url, parsed_text, created_at` | **Insert-only; read via unsorted `find_one` → oldest resume always used** |
| `resume_profiles` | `resume.analyze` | `user_id, analysis{name,email,phone,skills[],projects[str],experience[{company,role}],education{}}` | Upsert per user (correct). Projects are plain strings, so there is no structure for Feature 2 |
| `job_descriptions` | `job.upload` | `user_id, title, company, jd_text, created_at` | |
| `job_analysis` | `job.analyze` | `user_id, job_id, analysis{title, required_skills, preferred_skills, responsibilities, education, experience}` | **Insert-only; `find_one({job_id})` → oldest wins** |
| `skill_gap_analysis` | `skill_gap` | `user_id, job_id, resume_id, analysis{match_score, matched_skills, missing_skills, extra_skills, recommendations{learning_roadmap, priority, project_suggestions, courses}}` | **Insert-only; oldest wins.** The Pydantic `SkillGapAnalysis` schema (recommendations: `List[str]`) does not match the stored dict and is unused |
| `interview_sessions` | interview flow | `user_id, job_id, session{interview_title, difficulty, estimated_duration, total_questions, categories, instructions}, status, current_question, overall_score (running sum of 0–10 scores), completed, questions[{question_number, skill, difficulty, question, answer, evaluation{score,strengths,missing_points,feedback,ideal_answer}, created_at}], report{…}, created_at, updated_at` | Embedded questions array: good base for replay and skill tracking. No per-answer timing data. No indexes defined anywhere |

`models/` are plain dict factories, not ODM classes. No migrations framework exists. Schema evolution is implicit: Mongo is schemaless, so code must tolerate missing fields.

### 5.3 AI workflows (all LangChain, single-shot, structured output)

Every service repeats the same pattern: loop over `MODELS` (`PRIMARY_MODEL`, `FALLBACK_MODEL_1`, `FALLBACK_MODEL_2`), call `get_llm(model).with_structured_output(Schema).ainvoke(prompt)`, and fall through to the next model on any exception. This loop is copy-pasted 7 times.

| # | Service | Input | Output schema | Purpose |
|---|---|---|---|---|
| 1 | `resume_analyzer.analyze_resume` | raw PDF text | `ResumeAnalysis` | Extract name, contacts, skills, projects (strings), experience, education |
| 2 | `job_analyzer.analyze_job_description` | JD text | `JobAnalysis` | Required/preferred skills, responsibilities, education, experience level |
| 3 | `recommendation_service.generate_recommendations` | missing skills | `Recommendation` | Roadmap, priority, projects, courses (generic, not personalized) |
| — | `skill_gap_service.analyze` | resume + job analysis | dict | **Deterministic** set comparison after lowercasing and stripping spaces (`"REST APIs"` → `"restapis"`). No synonym or semantic matching |
| 4 | `interview_session_service.create_interview_session` | resume + job + gap | `InterviewSession` | Title, difficulty, 5–8 questions, 5–8 minutes, categories, 3 tips |
| 5 | `question_service.generate_next_question` | session meta + **one skill name** | `InterviewQuestion` | Skill chosen by rule: random from the first 3 unasked missing skills, then matched skills. **The question prompt sees no resume, no previous Q&A and no previous scores, so there is no adaptivity** |
| 6 | `evaluation_service.evaluate_answer` | question, answer, skill | `Evaluation` | Score 0–10, strengths, missing points, feedback, ideal answer |
| 7 | `report_service.generate_report` | per-question evaluation summary | `InterviewReport` | Rating, strengths, improvement areas, hiring recommendation, final feedback. Score is computed deterministically, not by the LLM |

**Flow of one interview turn (`POST /interview/respond/{id}`):** `submit_answer` → `evaluate_answer` (LLM) → `generate_next_question` (LLM), or `generate_report` (LLM) when `len(questions) >= total_questions`. The three steps run sequentially, so latency is 2 LLM round-trips per answer.

### 5.4 Authentication and authorization

- JWT HS256, `sub` = user ObjectId, 24 h expiry, no refresh token. The secret comes from `JWT_SECRET`.
- `get_current_user` dependency (`core/dependencies.py`) is applied to roughly half the routes (see §5.1).
- `get_user_by_id` calls `ObjectId(user_id)` without catching `InvalidId`, so a malformed token `sub` produces a 500.
- No rate limiting on login, signup or LLM endpoints.

### 5.5 Resume upload handling

`backend/app/api/resume.py:96` writes to `temp_{file.filename}` in the working directory:

- **Path traversal risk:** the client controls `filename` (e.g. `../../x.pdf`).
- **Never deleted:** temp files accumulate.
- **No size limit:** the whole file is read into memory.
- **Synchronous I/O in an async handler:** PyMuPDF parsing and the Cloudinary upload block the event loop.
- Validation checks only the extension and client-declared content type. No magic-byte check.
- Cloudinary `raw` uploads produce a **public URL**, which is stored and returned. Anyone with the link can read the resume.

### 5.6 Error handling and reliability

- `core/retry.py:25` retries on **any** `Exception`, including `HTTPException`. A 404 "Resume analysis not found" is retried 3 times with 2–8 s backoff before returning. Nested decorators (`generate_next_question` → `generate_report`) multiply retries, and each retry also loops over up to 3 models: worst case 3 × 3 × 3 LLM calls.
- `question_service.py:35` dereferences `interview["questions"]` **before** the `if not interview` check on line 41, so a valid-but-missing ID produces a `TypeError` 500.
- `get_interview_report` raises `KeyError` (500) for interviews without a report.
- `print()` is used alongside `logger`.
- No LLM timeout is configured. `ChatOpenAI` defaults apply, so a hung provider stalls requests.
- No global exception handler, and response shapes are inconsistent (`{success, message}`, raw dicts, `null`).

### 5.7 Configuration and deployment

- **`requirements.txt` is UTF-16 LE encoded** (it was generated with PowerShell `pip freeze >`). pip handled it on this machine, but it breaks `grep`/diff tooling and some build systems. It should be converted to UTF-8.
- `requirements.txt` is a full freeze including transitive dependencies (e.g. `colorama`, `tqdm`, LangGraph packages that are never used).
- CORS origins are hard-coded in `main.py:29`.
- The README documents `JWT_SECRET_KEY`, but the code reads **`JWT_SECRET`**.
- Importing `cloudinary_service` raises at **import time** if Cloudinary variables are missing, so the whole app fails to start even when resume upload is not being used.

---

## 6. Frontend audit

### 6.1 Routes

| Route | File | Purpose | Status |
|---|---|---|---|
| `/` | `app/page.tsx` (711 lines) | Marketing landing page | Works; NextRound branding |
| `/login`, `/signup` | `app/(auth)/…` → `components/auth/*` | Auth forms (react-hook-form + zod) | Work |
| `/dashboard` | `app/dashboard/page.tsx` | Resume card, JD card, readiness gauge, "Analyze" button, interview preview, readiness modal | Works with caveats (§6.3) |
| `/dashboard/interview/[id]` | 504 lines | Voice interview: TTS question + word highlight, STT answer, camera preview, timer | Works in Chromium only; see bugs |
| `/dashboard/report/[id]` | | Report view + jsPDF download | Works |
| `/dashboard/history` | | List, search, delete | Works; "Retake" is a no-op; "Best Score" shows the average |
| `/dashboard/profile` | | Name/email, stats, upload status | Partially fake data |
| `/dashboard/settings` | | Theme, voice speed, auto-submit, silence duration (localStorage `nr-settings`) | Works |
| `/dashboard/docs` | | Static in-app docs | Static content |

`constants/routes.ts` lists routes that do not exist (`/dashboard/resume`, `/job`, `/skill-gap`, `/interview/setup`).

### 6.2 Design system

- Tailwind v4 with CSS variables in `app/globals.css`. Light background `#ffffff`, dark background `#022b3a`, primary teal `#1f7a8c`.
- shadcn components in `components/ui` (button, card, dialog, alert-dialog, dropdown, sheet, input, textarea, badge, avatar, skeleton).
- Default theme is **light** (`ThemeProvider.tsx:14`). `constants/theme.ts` says dark, but that constant is unused.
- There are many hard-coded colors (e.g. `bg-[#1B6D7E]` in `InterviewReadinessModal.tsx:106`) and inconsistent radii, paddings and heading sizes.
- Fonts: Geist / Geist Mono via `next/font`.

### 6.3 Frontend bugs found

| Severity | Location | Issue |
|---|---|---|
| **High** | `components/dashboard/Sidebar.tsx:56` | Logout removes `"token"`, but the token is stored as `"access_token"`. **Logout does not log the user out**; the next visit is still authenticated. `AuthProvider.logout` (which is correct) is never called |
| **High** | `components/interview/SpeechRecognition.tsx:49,84` | Two independent silence timers both call `onFinish`. The second fires after 4 s whenever the transcript is over 40 characters, **even when auto-submit is disabled**. This causes double submissions (the backend returns 409) and early cut-offs |
| **High** | `app/dashboard/interview/[id]/page.tsx:156` + backend | On every page load/refresh, the page calls `/interview/next`, which **appends a new question** even if the previous one is unanswered. Resuming an interview skips questions, and unanswered questions still count in the report denominator, lowering the score |
| Medium | No route guard | Logged-out users can open `/dashboard/*` |
| Medium | `AnalyzeSection.tsx:38,64` | Skill gap is cached in `localStorage["skill-gap"]` and is not keyed by user or job. It shows stale data across accounts on the same browser (login clears it, but the broken logout does not) |
| Medium | `JobCard.tsx` | "Update Job Description" creates a new JD each time; `jobs[0]` is the oldest, so the form reloads the **first** JD |
| Low | `history/page.tsx:136` | "Best Score" card computes the average |
| Low | `history/page.tsx:211` | "Retake Interview" button has no handler |
| Low | `profile/page.tsx:47` | `getMyResume()` returns `null` instead of throwing, so the resume always shows "Uploaded" |
| Low | `profile/page.tsx:162` | "Practice Hours" = interviews × 0.1 (fabricated) |
| Low | `report/[id]/page.tsx:139,146` | "Duration" is the *estimated* duration, not the actual one; "Average Score / Question" divides a percentage by the question count |
| Low | `services/api.ts` | Dead second axios instance using the wrong storage key |
| Low | `dashboard/page.tsx:62` | `console.log` left in |
| Low | `mock/interview.ts` | Unused mock data |
| Lint | — | `eslint src`: **32 errors, 19 warnings** (15× `no-explicit-any`, 9× `set-state-in-effect`, 5× `react-hooks/immutability`, 8× `exhaustive-deps`, …). These do not block the build |

### 6.4 Voice pipeline reality check (relevant to Features 5 and 9)

- STT is the browser's Web Speech API, which in practice works only in Chrome/Edge and sends audio to the browser vendor's servers. Only the **final transcript string** reaches the backend.
- There are **no audio recordings, no timestamps, no per-word timing, and no answer start/end times**. The camera stream is preview-only.
- **Implication:** Communication Coach (pace, fillers, pauses) and Replay must start with **client-side timing metadata + transcript analysis**. Audio replay requires new recording, storage and consent work.

---

## 7. Feature status matrix

| Feature | Status | Notes |
|---|---|---|
| Signup / login / JWT | ✅ Functional | Logout broken; no route guards |
| Resume upload + PDF parsing | ✅ Functional | Requires Cloudinary; oldest-resume bug; security issues |
| Resume analysis (LLM) | ✅ Functional* | *Requires OpenRouter key (not tested here) |
| JD upload + analysis | ✅ Functional* | Oldest-analysis bug; no ownership check |
| Skill gap | ⚠️ Partial | Exact string matching only; unauthenticated; oldest-record bug |
| Learning recommendations | ⚠️ Partial | Generated and stored but **never shown in the UI** |
| Readiness gauge | ⚠️ Partial | Equals skill-match %; lost on reload except via localStorage |
| Interview generation | ✅ Functional* | Metadata only; questions generated lazily |
| Voice interview | ⚠️ Partial | Chromium-only; double-submit and resume bugs |
| Adaptive questioning | ❌ Not implemented | Question prompt has no history or performance context |
| Answer evaluation | ✅ Functional* | Generic rubric; no STAR; ideal answer not grounded in the candidate's answer; **not shown to the user** in the report |
| Final report + PDF | ✅ Functional | Per-question detail not displayed |
| History / delete | ✅ Functional | Retake missing |
| Profile stats | ⚠️ Partial | Fabricated "practice hours" |
| LangGraph workflows | ❌ Absent | Dependency only |
| Tests | ❌ Absent | No pytest, no jest/vitest, no CI |

---

## 8. Verification performed

| Check | Result |
|---|---|
| `npx tsc --noEmit` (frontend) | ✅ Pass |
| `npm run build` (frontend) | ✅ Pass. All 11 routes built |
| `npx eslint src` | ⚠️ 32 errors / 19 warnings (non-blocking) |
| Backend dependency install (Python 3.14 venv at `backend/.venv`, gitignored) | See §8.1 |
| Backend smoke test against local MongoDB | See §8.1 |
| LLM-dependent flows | ❌ **Not tested.** No `OPENROUTER_API_KEY` is configured locally |
| Cloudinary upload | ❌ **Not tested.** No Cloudinary credentials |

### 8.1 Backend smoke test

Setup: `pip install -r requirements.txt` into a Python **3.14.7** venv succeeded, including the UTF-16 requirements file. The app was started with `uvicorn` against local MongoDB 8.2, dummy Cloudinary and JWT values, and no OpenRouter key. Only read-only or unauthenticated requests were sent, and no data was written (verified: no `nextround` database was created).

| Request | Result | Interpretation |
|---|---|---|
| `GET /openapi.json` | 200; title "NextRound AI API", 23 paths | App boots; all routers register |
| `GET /api/health` | 200 `{"status":"healthy","collections":[]}` | Mongo connectivity OK; endpoint exposes collection names |
| `GET /api/users/me` (no token) | 401 | Auth guard works where applied |
| `GET /api/interview/my-interviews` (no token) | 401 | 〃 |
| `POST /api/interview/next/000000000000000000000000` (no token) | **500 after 4.0 s**, `TypeError: 'NoneType' object is not subscriptable` at `question_service.py:35` | **Confirms:** (a) the endpoint is reachable without auth, (b) null-check ordering bug, (c) the retry decorator retries non-LLM errors (the 4 s is backoff) |

**Not verified:** any LLM call, resume upload (Cloudinary), or the full end-to-end interview. These need real `OPENROUTER_API_KEY` and Cloudinary credentials.

---

## 9. Environment variables

### Backend (`backend/.env`, all read via `python-dotenv`)

| Variable | Required | Used in | Notes |
|---|---|---|---|
| `MONGO_URI` | Yes (startup fails) | `database/database.py` | e.g. `mongodb://127.0.0.1:27017` |
| `JWT_SECRET` | Yes (startup fails) | `core/jwt_handler.py` | README wrongly says `JWT_SECRET_KEY` |
| `CLOUDINARY_CLOUD_NAME` | Yes (startup fails) | `services/cloudinary_service.py` | |
| `CLOUDINARY_API_KEY` | Yes (startup fails) | 〃 | |
| `CLOUDINARY_API_SECRET` | Yes (startup fails) | 〃 | |
| `OPENROUTER_API_KEY` | Yes for any AI feature | `services/llm_service.py` | |
| `PRIMARY_MODEL` | Yes for AI | 〃 | OpenRouter model slug |
| `FALLBACK_MODEL_1`, `FALLBACK_MODEL_2` | Optional | 〃 | |

### Frontend (`frontend/.env.local`)

| Variable | Default | Notes |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | Backend origin, without `/api` |

No secrets are exposed to the frontend. API keys stay server-side.

---

## 10. Startup instructions (local)

**Backend**
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
# create backend/.env with the variables in §9
uvicorn app.main:app --reload --port 8000
# API docs: http://127.0.0.1:8000/docs
```

**Frontend**
```bash
cd frontend
npm install
# optional: echo NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 > .env.local
npm run dev          # http://localhost:3000
```

The frontend must run on `http://localhost:3000` (not `127.0.0.1:3000`), because that is the only local origin allowed by CORS.

---

## 11. Branding inventory

User-facing "NextRound AI" strings to change in Phase 2:

- `frontend/src/app/layout.tsx:20` (metadata title), `app/page.tsx:195,456,689,692,699`
- `components/auth/AuthLayout.tsx:46`, `components/dashboard/Navbar.tsx:82`, `components/interview/Avatar.tsx:56,65`
- `app/dashboard/interview/[id]/page.tsx:135,162,252` (spoken intro and outro)
- `app/dashboard/profile/page.tsx:132`, `app/dashboard/docs/page.tsx:68,232`
- `lib/generateReport.ts:32,120,129` (PDF header and filename)
- `app/globals.css:95` (comment), `app/favicon.ico`, `public/avatar.png`
- `backend/app/main.py:24` (OpenAPI title), `core/logger.py:11` (logger name)
- `frontend/package.json` `"name": "frontend"`; `localStorage` key `nr-settings`

**Leave unchanged, or migrate deliberately:**

- **Mongo database name `"nextround"`** (`database.py:16`). Renaming it orphans existing data. Make it configurable via `MONGO_DB_NAME` with default `nextround`.
- **Cloudinary folder `nextround/resumes`.** Existing URLs keep working. New uploads can use a configurable folder.
- **`nr-settings` localStorage key.** Read the old key as a fallback when introducing `klyro-settings`.
- **Git history, remotes and author attribution.**

---

## 12. Licensing and attribution

- **Neither repository contains a LICENSE file.** Without a license, the code is under default copyright of the original author, **Shivam Sharma** (credited in `frontend/README.md`). You have said you have the author's permission. Keep a written record of that permission.
- **Recommendation:** add a `NOTICE.md` (or an "Acknowledgements" section) to the Klyro README stating that Klyro is derived from NextRoundAI by Shivam Sharma, with links to the original repositories. Keep the original commit history intact. Do not add an open-source license on the author's behalf unless they agree to it.
- Third-party assets: `public/welcome.mp3` and `public/avatar.png` have unknown provenance. Verify or replace them during rebranding.

---

## 13. Technical limitations that shape the roadmap

1. **No interview memory in question generation.** Adaptive interviewing requires a new state model and prompt context. The embedded `questions[]` array is a good foundation.
2. **Resume projects are flat strings.** Project Defense (Feature 2) needs a richer extraction schema (projects → tech, claims, contributions), added in a backward-compatible way.
3. **No user-level aggregate store.** Skill tracking (Feature 4) needs a new `skill_profiles` collection (one doc per user). No existing collection fits.
4. **No audio or timing data.** This limits Communication Coach and Replay (§6.4).
5. **No code execution infrastructure.** The Coding module needs an external sandbox (e.g. Judge0 / Piston / a hosted sandbox); see the plan.
6. **Latency:** each turn makes 2 sequential LLM calls. Adding more analysis per answer must be done by **extending the existing evaluation call's schema**, not by adding calls.
7. **No test harness.** pytest and mongomock/test DB need to be set up before feature work.

---

## 14. Recommended implementation approach

1. **Milestone 1 (stabilize):** fix security and data-correctness bugs, add a pytest harness with regression tests, and add `.env.example` files. Do this before rebranding, because the rebrand will touch many of the same files.
2. **Milestone 2:** rebrand and design system.
3. **Milestones 3+:** AI features in the order given in `FEATURE_IMPLEMENTATION_PLAN.md`. Start by introducing a shared `llm_service.invoke_structured()` helper (to remove 7 copies of the fallback loop and add timeouts). Use **LangGraph only for the adaptive interviewer turn**, where branching state genuinely helps. Do not convert one-shot extraction calls to graphs.

See `FEATURE_IMPLEMENTATION_PLAN.md` for the detailed roadmap.

---

## 15. Implementation status after M1–M5 (2026-11-26)

### Audit findings resolved

| Audit finding | Resolution | Verified by |
|---|---|---|
| Unauthenticated interview and skill-gap routes; `user_id` read from the query string | Every route requires a JWT. The user comes from the token, and ownership is checked for interviews, jobs and resumes. A legacy `user_id` parameter is ignored | `tests/test_isolation.py` |
| Oldest resume, job analysis or skill gap used | Latest record via `sort created_at desc`; jobs listed newest first | `test_resume.py::test_latest_resume_is_used`, `test_interview_flow.py` |
| Retry on any exception, nested retries | Retry only on non-HTTP errors, in a single place (`llm_service`); orchestration functions are not retried | `test_llm_service.py` |
| Null-check order, `KeyError` on missing report, `InvalidId` → 500 | Fixed: returns 404 and 400 or 401 | `test_auth.py`, `test_interview_flow.py`, `test_isolation.py` |
| Resume temp file (path traversal, never deleted, no size limit, blocking I/O) | Parsed in memory, 5 MB limit, `%PDF` magic-byte check, sanitised file name, threadpool | `test_resume.py` |
| `/next` appended a question on every page load | Idempotent and atomic (`$size` guard); returns the current unanswered question | `test_next_is_idempotent_until_answered`, legacy test |
| Double submission | Atomic answer save; frontend single timer and an in-flight guard | `test_double_submit_is_rejected` |
| AI failure mid-turn left the interview stuck | Retrying the same answer resumes the turn | `test_evaluation_failure_can_be_retried`, `test_next_question_failure_can_be_retried` |
| Logout did not clear the token; no route guard | `AuthProvider.logout` clears all session keys; the dashboard layout guard redirects | Playwright walkthrough (token cleared, redirect confirmed) |
| Stale `skill-gap` localStorage shared between accounts | Loaded from the new `GET /api/job/skill-gap/{job_id}` | Code review and tests |
| History "Best Score" showed the average; Retake was a no-op; fabricated "practice hours"; profile always showed the resume as uploaded | Fixed. Retake creates a new interview for the same job | `stats.test.ts`, UI |
| Exact-string skill matching (`restapis`) | Canonical normalizer with aliases (`REST`, `RESTful APIs` and `restapis` all match) | `test_skills_and_prompts.py` |
| LangGraph unused; no adaptivity | LangGraph turn graph plus a deterministic policy (see the backend README) | `test_interview_policy.py`, `test_adaptive_interview.py` |
| Evaluation not shown in the report | Per-question review with rubric, improved answer and concepts to learn | `test_answer_improvement.py`, screenshots |
| `/health` leaked collection names; public `/test_llm` spent credits | Health check pings only; debug route gated by `ENABLE_DEBUG_ROUTES` | `test_auth.py` |
| `requirements.txt` in UTF-16; README listed the wrong `JWT_SECRET_KEY` | Converted to UTF-8; `.env.example` files added | — |
| App would not boot without Cloudinary | Configured lazily; upload returns 503 when missing | — |
| Database name and CORS hard-coded | `MONGO_DB_NAME` (default `nextround`) and `CORS_ORIGINS` | — |
| No tests | 248 backend (pytest, real MongoDB test database, fake LLM) + 27 frontend (vitest), after M8 | — |
| ESLint: 32 errors, 19 warnings | 0 errors, 0 warnings | `npx eslint src` |

### Still open

| Item | Severity | Planned in |
|---|---|---|
| **AI and Cloudinary flows not verified with real credentials.** All AI logic is tested through a fake LLM at the provider boundary; prompt quality against real models is unmeasured | High (verification) | Needs your keys (see the plan, §0) |
| Resumes uploaded **before M6** are still public Cloudinary links. New uploads are private (signed 5-minute links). `scripts/migrate_resumes_private.py` converts old files; its `--apply` needs your approval | Medium | Approval needed |
| JWT stored in `localStorage` (readable by any XSS); no server-side logout | Medium | M8.2: blocked; the proxy probe (`tools/vercel-proxy-probe/`) awaits deployment approval |
| ~~No rate limiting~~ | Fixed in M8.3 | MongoDB counters, login cool-down, daily AI budget |
| ~~Report generated synchronously in the last `/respond`~~ | Fixed in M8.4 | Background worker with lease, retries and manual retry |
| Grounding post-check removes invented **numbers** only; invented non-numeric experience relies on the prompt | Low | Evaluate with real models; possible LLM-judge check later |
| Skill matching is alias-based, not semantic | Low | Later |
| Voice works only in Chromium (Web Speech API); a typed fallback was added | Known limitation | M6 evaluates options |
| Unused dependencies: `framer-motion`, `react-gauge-component` (replaced), plus `recharts`, `react-icons`, `react-spinners` (unused in the original). Unused files: `public/avatar.png`, `public/welcome.mp3`, `src/mock/interview.ts`, `src/constants/routes.ts`, `components/auth/PasswordInput.tsx` | Cleanup | Removal awaiting your approval |
| Motor is deprecated upstream in favour of PyMongo's async API; Starlette's TestClient warns about `httpx` | Low | Later |
| `python-jose` and `ecdsa` advisories have no fix. Not exploitable here: HS256 only, no ECDSA signing. Both go away with M8.2 sessions | Low | M8.2 |
| **Accepted for now (2026-11-27):** `vitest` 3.2.7 (dev/test only) has advisories fixed only in vitest 5.x: `vitest` and `@vitest/mocker` (path traversal / arbitrary file read via a redirected mock; code injection) and `tinypool` (prototype-pollution gadget leading to code execution in worker options). **Why the risk is low:** vitest runs only locally and in CI, on Klyro's own test files; we don't use `--ui`, `--browser` or third-party test configs; and it is **not in the shipped web image** (the runtime image contains 11 traced packages, verified: no `vitest`, `@vitest/*` or `tinypool`). **Revisit:** upgrade to vitest 5 before running tests on untrusted code or contributions | Low (dev-only) | Major upgrade deferred by decision |
| Per-IP rate limits depend on `FORWARDED_ALLOW_IPS` matching the platform's proxies | Medium (config) | Deployment |
