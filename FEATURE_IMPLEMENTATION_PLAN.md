# Klyro — Feature Implementation Plan

**Companion to:** `PROJECT_AUDIT.md` (read that first; section references like "Audit §5.6" point there).
**Principle:** extend what exists, keep every change backward-compatible with existing Mongo documents, and ship in small, tested milestones.

---

## Progress (updated 2026-11-27)

| Milestone | Status | Notes |
|---|---|---|
| M1 Stabilize and test harness | ✅ Done | All audit security and data fixes; pytest on a real MongoDB test database with a fake LLM; vitest |
| M2 Rebrand and design system | ✅ Done | Tokens checked for AA contrast; visually checked at 390 / 768 / 1440 px and in both themes |
| M3 AI core refactor | ✅ Done | `invoke_structured` (timeout, repair retry, fallback), versioned prompts, skill normalizer |
| M4 Adaptive interviewer and project defense | ✅ Done | LangGraph turn graph plus deterministic policy; 4 modes; claim provenance |
| M5 Answer engine v2 and skill profile | ✅ Done | Grounded improved answers, rubric/STAR, `skill_profiles`, backfill script, dashboard and Skills page |
| M6 Coach, roadmap, question intelligence, replay, private storage | ✅ Done (M6.1–M6.7) | M6.8 audio recording excluded by decision; resume migration script awaits approval |
| M7 Coding module | ⏳ After M8 | Hosted Judge0 behind a provider interface (recommended). Privacy wording drafted in `docs/privacy/coding-interview-judge0.md`, awaiting approval |
| M8 Hardening and deployment | 🟡 M8.1, M8.3–M8.6 done; **M8.2 (cookie sessions) blocked** | Proxy probe prepared (`tools/vercel-proxy-probe/`); deploying it awaits your approval and confirmation of the Vercel account |

**Tests (after M8.1 and M8.3–M8.6, checked 2026-11-27):** 248 backend tests and 27 frontend tests pass; ESLint is clean, and `tsc` and `next build` pass. A local browser walkthrough passed both without AI/storage credentials and with the test fakes. **AI and Cloudinary behaviour has not been verified with real credentials** (see D4 below and PROJECT_AUDIT §15).

### Deviations from the original plan, and why

- **LLM helper skeleton moved from M3 into M1.** Removing the nested retries (an M1 item) required a single call site. M3 then added the timeout, the repair retry and the prompt module.
- **Health-endpoint hardening and the debug-route gate moved from M8 into M1.** These were information and credit leaks, and each was a one-line fix.
- **Added, not in the plan:**
  - A typed-answer fallback in the interview, for browsers without speech recognition and for accessibility.
  - The camera is now optional in the readiness check, and a speech-synthesis check replaces the `welcome.mp3` file of unknown origin.
  - Retake creates a new interview for the same job.
- **"Hiring Readiness" gauge renamed to "Role match".** It only measured skill overlap, so the old label overclaimed. The third-party rainbow gauge was replaced with a single-hue stat tile.
- **Recommendations are deterministic** (computed from stored scores and recurring gaps) rather than an extra LLM call. This makes them cheaper, explainable and impossible to hallucinate. Each one shows its evidence.
- **Priority skills are limited to skills relevant to the target job,** so a weak but unrelated skill doesn't take over an interview.
- **Question rationales are deterministic** (built from the policy decision), not written by the LLM.

---

## 0. Open decisions (need your input before the milestone noted)

| # | Decision | Needed before | Recommendation |
|---|---|---|---|
| D1 | **Git layout.** Keep two repos (`frontend/`, `backend/`) or merge into one Klyro monorepo? Where should Klyro be pushed? The current `origin` remotes point to the original author's GitHub. | M1 (first commit) | New Klyro repo(s) under your account. Rename current `origin` → `upstream` to keep history and attribution. A monorepo is simpler for one developer |
| D2 | **Code-execution sandbox** for the coding module | M7 | Hosted **Judge0 CE** (RapidAPI or self-hosted) behind an adapter interface. See §M7 |
| D3 | **Audio recording** for replay (requires consent UX + private storage) | M6 | Ship transcript + timeline replay first. Add opt-in audio recording as a separate step |
| D4 | **Default LLM models** on OpenRouter (cost vs. quality) | M3 | Keep env-configurable. A strong model for evaluation and a cheap model for extraction |

---

## 1. Milestone overview and dependencies

```
M1 Stabilize & test harness ─┬─> M2 Rebrand + design system ──────────────┐
                             └─> M3 AI core refactor ─┬─> M4 Adaptive interviewer + Project Defense
                                                      ├─> M5 Answer engine v2 + Skill profile
                                                      │        └─> M6 Comm. coach, Roadmap, Question intel, Replay
                                                      └─> M7 Coding interview module (needs M5 skill profile for reporting)
                                                                     └─> M8 Hardening, docs, deployment
```

M2 and M3 can run in parallel once M1 is done. Every milestone ends with: tests green, `npm run build` green, a manual run-through of the original core flow (signup → resume → JD → analyze → interview → report), and a short changelog entry.

---

## M1 — Stabilize and establish regression tests (Phase 1)

**Goal:** fix the defects that would corrupt or leak data from the new features, then lock behavior in with tests.

### Fixes

| Area | Change | Files |
|---|---|---|
| AuthZ | Require `get_current_user` on `/interview/create|start|next|answer|respond` and `/job/skill-gap`. Take `user_id` from the token, not the query. Verify ownership of `interview_id` / `job_id` / `resume_id`. **Contract change:** the frontend stops sending `user_id` (the backend ignores it if sent, for one release) | `api/interview.py`, `api/skill_gap.py`, `api/job_analysis.py`, services, `frontend/src/services/{interview,analysis}.ts` |
| Latest-record bug | Sort by `created_at` desc in `get_resume_by_user`, `get_job_analysis`, `get_skill_gap`, `get_jobs_by_user`. No data migration needed | `repositories/*` |
| Retry | Retry only on LLM/transport errors, never `HTTPException`. Remove nested retries | `core/retry.py`, services |
| Null checks | Move `if not interview` before dereferencing; return 404 for missing report; catch `InvalidId` in `get_user_by_id` | `question_service.py`, `interview_session_service.py`, `user_repository.py` |
| Resume upload | Use `tempfile` with a safe name, always delete it, enforce a 5 MB limit, check `%PDF` magic bytes, run blocking work in a threadpool | `api/resume.py` |
| Interview resume | `/next` returns the existing unanswered question instead of appending a new one (idempotent) | `question_service.py` |
| Frontend | Fix logout (use `AuthProvider.logout`, clear all keys); add a dashboard auth guard; remove duplicate silence timer; fix "Best Score"; remove dead `services/api.ts` | `Sidebar.tsx`, `DashboardLayout.tsx`, `SpeechRecognition.tsx`, `history/page.tsx` |
| Config | Add `MONGO_DB_NAME` (default `nextround`), `CORS_ORIGINS` (comma list), and `backend/.env.example` / `frontend/.env.example`. Make the Cloudinary import lazy so the app boots without it. Convert `requirements.txt` to UTF-8. Disable `/test_llm` unless `ENABLE_DEBUG_ROUTES=true` | `main.py`, `database.py`, `cloudinary_service.py` |
| Indexes | Startup creates indexes: `users.email` unique, `{user_id, created_at}` on user-owned collections. Non-destructive | `database/indexes.py` (new) |

### Test harness

- `pytest`, `pytest-asyncio` and `httpx.AsyncClient(ASGITransport)` against a **real local Mongo test database** (`MONGO_DB_NAME=klyro_test`, dropped per session). This is more faithful than mongomock for aggregation and update operators.
- A single LLM seam (see M3) is monkeypatched with deterministic fakes, so **tests never call OpenRouter**.
- Regression tests cover: auth (signup, login, me, 401s); ownership isolation (user B cannot read, drive or delete user A's interview, job or report); latest-resume selection; full interview turn loop with the fake LLM through to the report; legacy documents (missing new fields) still serialize.
- Frontend: add `vitest` for pure logic (score math, settings parsing). Optionally add Playwright for one happy-path e2e later in M8.

**Exit criteria:** all of the above tests pass; the manual core flow works with real keys (if you provide them); ESLint errors reduced to zero in touched files.

---

## M2 — Klyro rebrand and design system (Phase 2)

- **Tokens:** rewrite `globals.css` variables for a dark-navy-first palette (background ~`#0A1020`, surface ~`#111A2E`, electric-blue primary ~`#3B82F6`/`#4F8CFF`, muted slate text). Keep a light theme. Check AA contrast. Make dark the default theme.
- **Components:** consolidate repeated card markup into `components/ui/card` variants. Replace hard-coded hex colors. Use a consistent type scale.
- **Brand assets:** Klyro wordmark and logo (SVG), favicon, OG image, interviewer avatar. Replace `welcome.mp3` if its provenance is unclear.
- **Copy:** every string in the Audit §11 inventory, the spoken intro/outro, PDF header and filename (`Klyro_Report_YYYY-MM-DD.pdf`), metadata/title template (`%s · Klyro`), FastAPI title "Klyro API", logger name.
- **Landing page:** new hero ("Klyro — AI Interview Intelligence — Your Next Interview, Decoded."), CTAs *Start Practicing* / *Explore Features*. Value-focused sections, no tech-stack lists. Footer keeps attribution to NextRoundAI.
- **Dashboard shell:** sidebar/nav restyle now; new data widgets arrive in M5/M6.
- **Compatibility:** `nr-settings` → `klyro-settings`, reading the old key as a fallback. **DB name and Cloudinary folder are unchanged** (configurable since M1).
- **Docs:** new root `README.md` (Klyro), `NOTICE.md` crediting NextRoundAI by Shivam Sharma, and the original README preserved as `docs/ORIGINAL_README.md`.

**Tests:** build, lint, visual check at 375 / 768 / 1440 px, and a regression run of the core flow.

---

## M3 — AI core refactor (prerequisite for all AI features)

- `services/llm_service.py`: add `async invoke_structured(schema, messages, *, purpose, timeout_s=45, temperature=0)`. It centralizes the model fallback loop, timeout, retry on transient errors only, Pydantic validation, one repair retry on malformed output, and structured logging (model, latency, purpose; **no prompt or PII in logs**). Replace all 7 copy-pasted loops.
- `services/prompts/` module: versioned prompt templates (move them out of service bodies).
- `services/skills/normalize.py`: one canonical skill normalizer plus a small alias map (`"js"` → `javascript`, `"rest apis"` → `rest-api`). Used by skill gap (fixes exact-string matching) and the skill profile (M5).

**Tests:** unit tests for fallback order, timeout, malformed-output repair, and normalizer cases.

---

## M4 — Adaptive Interviewer (F1) + Resume & Project Defense (F2) (Phase 3)

### Data model (additive, all optional fields)

```
interview_sessions.mode: "friendly" | "technical" | "senior" | "pressure"   (default "technical" for legacy)
interview_sessions.state: {
  current_topic, current_difficulty (1-5), topics_covered[], skills_assessed{skill: [scores]},
  follow_up_depth, pending_probes[], demonstrated_knowledge[{claim, evidence_q}],
  strategy_note, limits{max_questions, max_follow_ups_per_topic: 2, max_minutes}
}
questions[i].kind: "primary" | "follow_up" | "project_defense"
questions[i].parent_question?: int
questions[i].rationale?: str        // why this was asked (also used by F8)
resume_profiles.analysis.projects_detailed?: [{
  name, summary, technologies[], stated_contributions[],
  claims[{text, category: architecture|performance|scale|security|ownership, source: "resume"}]
}]
```

The existing `analysis.projects: list[str]` is kept for compatibility. Old resumes are re-analyzed lazily on the next "Analyze".

### LangGraph turn graph (first real use of LangGraph)

```
evaluate_answer ─> update_state ─> decide ──┬─> follow_up (probe reasoning / claim)  ─┐
                                            ├─> next_topic (adjust difficulty ±1)     ├─> generate_question ─> END
                                            ├─> project_defense (pick unverified claim)┘
                                            └─> finish ─> generate_report ─> END
```

- **State is persisted in the Mongo `state` subdocument**, not a LangGraph checkpointer. This avoids new infrastructure and keeps one source of truth.
- `decide` is **deterministic code** (score thresholds, depth limits, coverage). Only `evaluate` and `generate_question` call the LLM, which keeps the current **2 LLM calls per turn**.
- `generate_question` now receives the resume summary, the last N Q&A pairs, topics already covered (for no-repeat), the mode persona, and the target difficulty.
- Mode personas are prompt fragments: tone and probing style differ; the scoring rubric does not.
- Guardrails: hard caps on questions, follow-ups per topic and minutes. The prompt forbids inventing candidate statements. Claims stay labelled `source: resume` until the candidate's answer confirms them (`source: candidate_confirmed`). The AI's inferences are stored as `ai_inference` and are never phrased as accusations.
- API: `POST /interview/create/{job_id}` accepts an optional `{mode, focus: "general"|"projects"}`. The response shape is unchanged plus new optional fields. `/respond` keeps its contract; `next_question` gains optional `kind` and `rationale`.
- UI: mode picker on the interview preview; "Follow-up" badge on probe questions.

**Tests:** graph unit tests with the fake LLM (high score → difficulty up; low score → follow-up, then move on after the cap; no repeated topic; finish at the limit); claim-provenance tests; legacy session (no `state`) can still complete.

---

## M5 — Answer Improvement Engine (F3) + Persistent Skill Tracking (F4) (Phase 3)

### F3 — Evaluation v2 (same single LLM call, richer schema)

```
evaluation: {
  // existing fields kept for legacy UI/report
  score, strengths[], missing_points[], feedback, ideal_answer,
  // new
  version: 2, question_type: "technical"|"behavioral",
  score_explanation, weak_reasoning[],
  rubric: {correctness, completeness, reasoning, examples, tradeoffs}     // technical, 0-10 each
        | {situation, task, action, result}                              // behavioral STAR, 0-10 each
  improved_answer,          // rewrite using ONLY content the candidate said
  concepts_to_learn[],      // new material, explicitly separated from the improved answer
  revision_topics[]
}
```

`ideal_answer` is kept and filled with `improved_answer` for old consumers. The prompt and a post-check enforce grounding: the improved answer may not introduce experience the candidate didn't mention; new concepts go to `concepts_to_learn`.

**Report page:** add a per-question accordion (question → answer → score and explanation → improved answer → concepts to learn). The per-question data already exists but is not shown today.

### F4 — Skill profile

New collection `skill_profiles` (one document per user, unique index on `user_id`):

```
{ user_id, skills: { "<canonical>": {
    display_name, assessments: [{interview_id, question_number, score, at, gaps[]}],
    rolling_score, trend: "improving"|"declining"|"stable"|"new", last_assessed_at,
    recurring_gaps: [{concept, count}] } },
  updated_at }
```

- Updated once per completed interview inside `generate_report`. It is **idempotent per `interview_id`** (re-generating a report does not double-count).
- Derived from data already in `interview_sessions`, with no duplication of evaluation text. A one-off backfill script rebuilds profiles from existing completed interviews.
- Feeds back into M4: next-interview topic selection prioritizes weak, declining and stale (not assessed in 14+ days) skills.
- API: `GET /api/skills/profile`, `GET /api/skills/recommendations`.
- Dashboard: skill list with trend sparklines, strong/weak/needs-practice groups, and "recommended next session".

**Tests:** profile update math, idempotency, backfill on fixture data, user isolation.

---

## M6 — Communication Coach, Roadmap, Question Intelligence, Replay, Private Resume Storage (Phase 4)

**Status (2026-11-26):** M6.1–M6.7 implemented and tested. M6.8 (audio recording) was **excluded** from M6 by decision and not implemented. Running `scripts/migrate_resumes_private.py --apply` against a real database still needs your approval.

### What the current architecture gives us (reviewed 2026-11-26)

| Need | What exists today | Gap |
|---|---|---|
| Answer timing | Browser speech recognition (`react-speech-recognition`) exposes only `transcript` / `interimTranscript` / `finalTranscript`. **No timestamps, no audio.** Only the final text reaches the API | Timing must be captured in the browser (timestamp each transcript change) and sent with the answer |
| Per-answer storage | `interview_sessions.questions[]` holds question, answer, evaluation, kind and rationale | Room for an optional `answer_meta` per question; no schema change for old documents |
| Evaluation | One LLM call per answer; v2 schema with optional fields and deterministic post-processing | A `communication` block can be added to the **same** call |
| Skill evidence | `skill_profiles` (scores, trends, recurring gaps, stale), skill gap, resume claims, deterministic `policy.build_plan` | Roadmap and Question Intelligence can reuse this instead of a generic LLM plan |
| File storage | Cloudinary, `resource_type="raw"`, **public** delivery URL stored as `file_url` | Installed SDK supports `type="authenticated"` uploads and `private_download_url(..., expires_at=...)` (verified), so private storage needs no new provider |
| Background jobs | None | Not required for M6; retention clean-up runs as a script on demand or on a schedule |

### Build order

```
M6.1 Private resume storage ── security fix, independent
M6.2 Answer timing capture ─┬─> M6.3 Communication Coach
                            └─> M6.4 Replay & answer timeline (transcript-based)
M6.5 Topic engine ─┬─> M6.6 Preparation Roadmap
                   └─> M6.7 Question Intelligence
M6.8 (optional, decision D3) Opt-in audio recording for Replay
```

Each step ships with tests and a regression run before the next one starts.

---

### M6.1 Private resume storage

- **New uploads:** `cloudinary.uploader.upload(..., resource_type="raw", type="authenticated")`. The resume document stores `storage = {provider, public_id, resource_type, type, format}`. New documents get no public `file_url`, while old documents keep theirs.
- **New endpoint:** `GET /api/resume/file` (authenticated, owner only) returns a short-lived signed URL (`private_download_url`, TTL from `SIGNED_URL_TTL_SECONDS`, default 300). The frontend gains a "View resume" link; the URL is never stored client-side.
- **API contract:**
  - `POST /resume/upload` keeps returning `resume_id`.
  - Its `file_url` becomes `null` for private uploads; the frontend only uses it as a display fallback (`file_name` is preferred).
  - `GET /resume/my-resume` stops returning `parsed_text` and storage internals to the browser. The frontend never uses that text.
- **Existing public files (needs your approval, not automatic):** `scripts/migrate_resumes_private.py`, dry run by default.
  - With `--apply --confirm-db <name>`, each public file is switched to authenticated delivery with `uploader.rename(..., type="upload", to_type="authenticated")`.
  - The old public URL then stops working, which is the intended effect, but it changes data in your Cloudinary account.
- **Tests:** stubbed SDK asserts `type="authenticated"`; the signed-URL endpoint is owner-only (403 for another user, 404 with no resume); legacy public resumes still work; the migration dry run writes nothing.

### M6.2 Answer timing capture (`answer_meta`)

- **Browser:**
  - Timestamps are relative to when the interviewer finished speaking: first speech, every transcript change, and the submit time.
  - Gaps of 2 seconds or more between changes are recorded as pauses.
  - A typed answer is recorded as `mode: "typed"` with total time only.
- **Payload** (optional on `POST /respond`, so old clients keep working):
  - `{mode, latency_ms, duration_ms, word_count, pauses: [{at_ms, length_ms}], segments: [{t_ms, text}]}`.
  - Bounded: at most 200 segments, at most 20 KB, every value range-checked by Pydantic. Bad metadata is dropped rather than failing the answer.
- **Storage:** `questions[i].answer_meta`, written atomically with the answer.
- **Honesty rule:** timing is approximate, because the browser batches recognition results. The UI says "approximate".

### M6.3 Communication Coach (Feature 5)

- **Deterministic metrics** (`services/communication.py`, no LLM):
  - words per minute over speaking time;
  - time to first word;
  - long pauses (3 seconds or more);
  - answer length against a 30–90 second target;
  - filler words (`um`, `uh`, `like`, `you know`, `basically`, `actually`, `sort of`), counted as a **lower bound**, because Chrome often drops "um" and "uh".
- **Same evaluation call, new optional block:** `communication = {structure, main_point: early|late|never, addressed_question: fully|partially|no, notes[], tips[]}`.
  - The prompt receives the measured metrics, so the feedback can cite them (for example "your answer reached the main point late").
  - The prompt and the UI copy both state that Klyro does not infer confidence, honesty, personality or intelligence from voice.
- **Report:** a per-question communication panel, plus an interview summary (average WPM, long pauses, filler count, answers over target length). Typed answers show structure feedback only.
- **Tests:** metrics on fixed transcripts and timings (fillers, WPM, pauses); prompt guardrail text; legacy answers without metadata still evaluate.

### M6.4 Replay and Answer Timeline (Feature 9, transcript-based)

- **Report gets a "Replay" view:**
  - a question navigator (previous and next);
  - the transcript, with segments shown in time order when available;
  - answer duration;
  - a timeline bar with pause markers and feedback markers (filler positions, where the main point landed);
  - evaluation, improved answer and concepts to learn alongside.
- **Older interviews** without metadata show the transcript and "Timing not recorded for this interview".
- **No audio** is involved in this step, so it needs no consent or storage changes.
- **Tests:** a builder that turns segments and pauses into a timeline, with vitest unit tests.

### M6.5 Topic engine (shared by Roadmap and Question Intelligence)

- **Deterministic ranking** of topics for a user and a job. Each topic carries its evidence, and the score combines:
  - required job skill missing from the resume;
  - weak, declining or stale skill;
  - recurring gaps;
  - unverified or unclear resume claims;
  - preferred job skills.
- **Reuses** `policy.build_plan`, `skill_profile_service` and the stored resume and job analyses.
- **Output:** `[{key, title, kind: skill|project|concept, score, evidence: [{type, detail}]}]`. The evidence is shown to the user verbatim, which is what keeps the plan from being generic.

### M6.6 Personalized Preparation Roadmap (Feature 7)

- **New collection `roadmaps`,** one per user and job (unique index `{user_id, job_id}`):
  - items: `{id, topic_key, title, order, why: [evidence], activities[], practice_questions[], status: todo|in_progress|done|verified, updated_at}`;
  - `inputs_revision`: the skill-profile revision and analysis ids used, so staleness can be detected;
  - `next_reassessment`.
- **Generation:**
  - Topics and order come from the topic engine (deterministic).
  - **One LLM call** writes activities and 2–3 practice questions for all items together.
  - The prompt only receives the evidence and must not invent experience.
- **Adapting to performance:**
  - When an interview finishes, the roadmap is only marked stale; there is no extra AI call at report time.
  - Opening the roadmap re-ranks it. Statuses are kept for topics that are still relevant, and new topics are added.
  - An item marked done becomes a priority topic in the next interview for that job. If it then scores well, it becomes `verified`; otherwise it returns to `todo` with the new evidence.
- **API:**
  - `GET /api/roadmap/{job_id}` builds the roadmap on first request.
  - `POST /api/roadmap/{job_id}/refresh` re-ranks it and calls the LLM only for new items.
  - `PATCH /api/roadmap/{job_id}/items/{item_id}` updates status.
  - All routes are owner-checked.
- **Frontend:** a `/dashboard/roadmap` page plus a dashboard "Preparation roadmap" card showing progress (done / total) and the next three items. The skill-gap `recommendations` field stays stored for legacy reads but is no longer the source of advice.
- **Tests:** deterministic ranking and ordering; status preserved across re-ranking; done → reassessed → verified/todo; a single LLM call per refresh (fake LLM counts calls); per-user isolation.

### M6.7 AI Interview Question Intelligence (Feature 8)

- **"Interview focus" panel** per job, built from the same topic list as the roadmap. Each topic shows:
  - **why it matters**, with evidence;
  - **questions you've already been asked** on it, with scores, from your own history;
  - **practice questions**, labelled "AI-generated practice question". These reuse the roadmap's questions, so there is no extra AI call.
- **Company-specific questions:** none are generated. The data model reserves `source: "ai_generated" | "verified"` so that verified questions could only be added from a real, cited source later, never presented as real interview experiences.
- **Tests:** source labels are always present; history lookup is per user; no "verified" items without a source.

### M6.8 (optional, decision D3) Opt-in audio recording for Replay

Only if you approve D3.
- **Consent:** off by default. An explicit consent dialog is stored as `users.recording_consent = {granted_at, version}`, revocable in Settings.
- **Capture:** `MediaRecorder` (audio/webm, Opus) per answer, capped at `MAX_AUDIO_SECONDS`, uploaded to `POST /api/interview/{id}/recordings/{n}`. Size and type are validated, then the file goes to Cloudinary as `resource_type="video"` (Cloudinary's type for audio) with `type="authenticated"`.
- **Playback:** owner-only signed URLs.
- **Deletion:** a "Delete recordings" button per interview. Deleting an interview also deletes its recordings.
- **Retention:** `AUDIO_RETENTION_DAYS` (default 30), with `scripts/purge_expired_recordings.py` run by a scheduler (Railway cron or a GitHub Action) or manually.
- **Tests:** no upload without consent; owner checks; deletion cascade; the retention script's dry run.

### Infrastructure, credentials and configuration for M6

| Item | Needed for | Notes |
|---|---|---|
| **No new services** | M6.1–M6.7 | Same MongoDB, Cloudinary and OpenRouter |
| `OPENROUTER_API_KEY`, `PRIMARY_MODEL` (you configure locally) | M6.3, M6.6 | Roadmap generation adds 1 LLM call per refresh; interview turns still make 2 calls each |
| `CLOUDINARY_*` (existing) | M6.1, M6.8 | The account must allow `authenticated` delivery (available on standard plans). Signed URLs use the existing API secret |
| `SIGNED_URL_TTL_SECONDS` (default 300) | M6.1, M6.8 | |
| `MAX_ANSWER_META_KB` (default 20) | M6.2 | |
| `AUDIO_RECORDING_ENABLED` (default `false`), `AUDIO_RETENTION_DAYS` (30), `MAX_AUDIO_SECONDS` (180) | M6.8 only | |
| A scheduler (Railway cron or GitHub Actions) | M6.8 retention only | Optional; the script can be run manually |
| New collection `roadmaps` plus a unique index | M6.6 | Additive; created at startup like the other indexes |
| **Approvals needed during M6** | | Running `migrate_resumes_private.py --apply` on your Cloudinary account (M6.1); D3 (M6.8) |

### Risks

- **Timing accuracy:** browser speech results arrive in batches, so pauses and WPM are approximate. Mitigation: label them as approximate, use generous thresholds, and never score them as hard facts.
- **Filler words under-counted:** Chrome often omits "um" and "uh". Mitigation: show the count as a lower bound and don't penalise it in the score.
- **Roadmap quality without real-model testing:** Mitigation: deterministic evidence and ordering; the LLM only writes activities, which are checked against the real API once your key is configured.
- **Resume migration breaks old public links:** that is intended. It runs only on your approval, and the dry run comes first.
- **Payload growth on `/respond`:** capped at 20 KB, with bad metadata dropped.

---

## M7 — AI Coding Interview Module (F6) (Phase 5)

### Sandbox evaluation (updated 2026-11-26; M7 runs after M8)

**The threat model:** a coding interview runs code written by any signed-in user. It must be assumed hostile: infinite loops, fork bombs, memory bombs, huge output, reading files or environment variables, network calls (data theft, attacking other hosts, crypto-mining), and kernel or container-escape exploits. A sandbox protects us along four lines:

1. **Isolation boundary:** what stands between user code and the host (process limits, a container sharing the host kernel, gVisor's user-space kernel, or a microVM with its own kernel).
2. **Resource limits:** CPU time, wall time, memory, process count and output size.
3. **No network and no secrets:** the sandbox has no route to our database, our API or the internet, and no credentials inside it.
4. **Blast radius:** where it runs. **Never** in the FastAPI process or on the API host.

| Option | Isolation | Network / secrets | Operations | Security notes |
|---|---|---|---|---|
| **Judge0 CE, hosted** (RapidAPI or Sulu) | `isolate` (Linux namespaces + cgroups), per-run CPU, memory and process limits | Runs on the provider's infrastructure; submissions leave our infra | Lowest: an API key and per-call pricing | Our hosts never run user code. Trust in a third party, and candidate code is sent to them, which belongs in the privacy notice. Rate-limit it to control cost |
| **Judge0 CE, self-hosted** | Same `isolate` sandbox; Judge0 itself runs in **privileged** Docker containers | You control the network and must block egress | Medium: a dedicated VM, upgrades and monitoring | A dedicated VM is mandatory, never the API host. The privileged containers make a sandbox bug more serious, so keep it on a separate, disposable VM |
| **Piston, self-hosted** | `isolate`-style namespaces + limits | Configurable; disable network | Medium | Similar to self-hosted Judge0. The public Piston instance is not meant for production traffic |
| **Firecracker microVMs** (E2B, Vercel Sandbox) | **Strongest:** each run gets its own kernel in a microVM | Provider-managed; outbound network must be disabled per sandbox | Low–medium; billed per second | Best isolation. Suited to multi-file projects; heavier and slower to start than single-function judging |
| Plain Docker on our own host | Container shares the host kernel | Easy to misconfigure | Medium | **Not recommended:** container escapes reach the host; it would need gVisor or Kata plus hardening |

**Decision (2026-11-27):** hosted Judge0, behind a provider interface. Implementation waits for approval of the privacy wording (`docs/privacy/coding-interview-judge0.md`).

**Recommendation for M7:** start with **hosted Judge0** behind a `CodeRunner` interface, so it can move later to self-hosted Judge0 or a microVM provider without app changes. Required in all cases:
- no secrets inside the sandbox;
- per-run limits of 2–5 s CPU, 128–256 MB memory and 64 KB output;
- per-user rate limits (built in M8.3);
- maximum code size;
- hidden tests kept server-side;
- results treated as untrusted data (escaped when shown, never executed).

**Decision D2 (needed before M7):** hosted Judge0, self-hosted Judge0 on a separate VM, or a microVM provider. Hosted means sending candidate code to a third party, which needs a line in the privacy notice. Credentials: one API key for the chosen provider.

**Rule:** user code never executes in the FastAPI process or its host. `services/code_runner/` defines a `CodeRunner` protocol with a Judge0 adapter, configured via `CODE_RUNNER_URL` / `CODE_RUNNER_API_KEY`, and a fake runner for tests.

### Design

- New collection `coding_sessions` (separate from `interview_sessions`): `{user_id, job_id?, language, problems[{statement, constraints, examples, hidden_tests_ref, submissions[{code, results, at}], analysis{correctness, time_complexity, space_complexity, quality_notes, follow_ups[]}}], status, report}`.
- Hidden test cases are stored server-side only and never sent to the client.
- Router `/api/coding/*`: create, get problem, run (visible tests), submit (all tests), report. All endpoints are authenticated and owner-checked, with per-user rate limits on run/submit and limits on code size, CPU time and memory.
- The LLM generates problems with reference tests. A **reference solution is executed in the sandbox to validate the generated tests** before the problem is shown. Complexity and quality review happens after the run results are known.
- Frontend: `/dashboard/coding/[id]` with Monaco (`@monaco-editor/react`), language picker, run/submit, results panel and report. History and the skill profile show coding results (skills tagged, e.g. `algorithms`, `python`).

**Tests:** fake-runner unit tests, test-case secrecy, rate limits, ownership, a malicious-input smoke test against the real sandbox (infinite loop, fork bomb, large output → contained).

---

## M8 — Security hardening, background reports, Docker and deployment readiness (Phase 6)

**Status (2026-11-27):** M8.1, M8.3, M8.4, M8.5 and M8.6 are implemented and tested. **M8.2 is blocked:**
- Vercel's documentation does not state a request-body limit for external rewrites.
- Confirming that 5 MB resume uploads pass Vercel's proxy needs a real preview deployment, which was not authorised.
- Verified locally instead: Next.js rewrite proxy, 4.67 MiB multipart upload, and `Set-Cookie` in both directions.
- The self-hosted Next proxy buffers up to 10 MB by default, well above our 6 MB request cap.

**Prepared, not deployed (2026-11-27):** `tools/vercel-proxy-probe/`.
- A throwaway Vercel project whose `vercel.json` has the same `/api/*` external rewrite (to httpbin.org) and no-cache header.
- `probe.py` checks a 4.7 MiB and a 5.9 MiB upload, `Set-Cookie` in both directions, and that responses are not served from cache. It was validated locally against a mock.
- Deploying it needs your approval and confirmation of which Vercel account and team to use.

### What the current architecture means for M8 (reviewed 2026-11-26)

| Area | Today | Consequence |
|---|---|---|
| Session | JWT (24 h) in `localStorage`, sent as `Authorization: Bearer`. Used in 4 frontend places (`LoginForm`, `AuthProvider`, `lib/axios`, `constants/storage`) | Any script running in the page (XSS) can read the token. There is no server-side logout or revocation |
| Topology | The browser calls the API **cross-origin** (`NEXT_PUBLIC_API_URL`; originally `*.vercel.app` → `*.up.railway.app`). Both of those domains are on the Public Suffix List, so they are **different sites** | A cookie from the API would be a third-party cookie, which Safari blocks and Chrome restricts. Cookie auth therefore needs a same-site setup (decision M8-A) |
| Auth guard | One dependency (`core/dependencies.get_current_user`, `HTTPBearer`) used by 18 routers | Switching to cookies is a change in one place on the backend |
| Passwords | **No server-side rule**; the 6-character minimum exists only in the browser form. bcrypt 4.0.1 silently ignores bytes after 72 | An API client can register with a 1-character password |
| Rate limiting | None | Login brute force and AI-credit abuse are possible |
| Report | Generated inside the final `/respond` call (graph `report` node → LLM, then skill profile, then roadmap reassessment) | The last answer waits for an extra LLM round trip; a provider failure there returns 502 to the user |
| Process | `uvicorn` single process (Procfile); no workers, no proxy-header handling | Client IPs behind the platform proxy are wrong; no horizontal scaling story |
| Headers | No security headers on either app; `/docs` is public | Clickjacking, MIME sniffing and referrer leaks are not mitigated |
| Docker | No Dockerfiles; **Docker is not installed on this machine** | Images can be written but not built or tested here (decision M8-G) |
| Line endings | `core.autocrlf` rewrites LF↔CRLF on Windows | Add a `.gitattributes` (`* text=auto eol=lf`) so the future repo is consistent |

### Build order

```
M8.1 Production baseline ─┬─> M8.2 Cookie sessions + CSRF ──> M8.3 Rate limiting
                          └─> M8.4 Background reports
M8.5 Docker & deployment (after M8.1–M8.4)
M8.6 Security testing & production readiness (continuous; final gate)
```

---

### M8.1 Production baseline

- **Settings:** `APP_ENV=development|production`. In production the app **refuses to start** when:
  - `JWT_SECRET` (or `SESSION_SECRET`) is shorter than 32 characters or equals `change-me`;
  - `CORS_ORIGINS` contains `*` or `localhost`;
  - cookie `Secure` is off.
- **Security headers (backend middleware):** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Cache-Control: no-store` on API responses, and HSTS in production.
- **Security headers (frontend, `next.config.ts` `headers()`):**
  - the same set, plus `Permissions-Policy: camera=(self), microphone=(self)`;
  - a Content Security Policy, shipped as **report-only first**, then enforced once clean. Next.js needs `'unsafe-inline'` for styles; scripts are restricted to `'self'` plus the API origin.
- **Request limits:** a global body-size cap (6 MB, above the 5 MB resume limit) and a JSON body cap of 256 KB on non-upload routes.
- **Request IDs:** an `X-Request-ID` middleware and request-id logging. Logs never contain request bodies, answers or tokens.
- **Password policy on the server:** 8–128 characters, and at most 72 UTF-8 bytes (bcrypt's limit) rejected with a clear message. The frontend form is updated to match. **Existing users with shorter passwords can still log in;** the rule only applies to new passwords.
- **API docs:** `/docs` and `/openapi.json` disabled in production unless `ENABLE_API_DOCS=true` (decision M8-F).
- **Health checks:** `/api/health` stays a liveness probe, and a new `/api/ready` pings Mongo and reports configuration completeness without values.
- **Tests:** config validation (production refuses weak settings), header presence, body caps, password rules (old short passwords still log in).

### M8.2 Cookie-based sessions with CSRF protection

- **Server-side sessions (decision M8-B, recommended):**
  - Login creates a random 256-bit token. The cookie holds the token; the new `sessions` collection stores only its SHA-256 hash: `{user_id, created_at, last_seen_at, expires_at, user_agent_hash}`.
  - A TTL index deletes expired sessions.
  - Expiry is 7 days, sliding, with a 30-day absolute cap.
  - Logout deletes the session server-side. "Log out everywhere" deletes all of a user's sessions.
  - Login always issues a new session, which prevents session fixation.
- **Cookie:** `klyro_session`, `HttpOnly`, `Secure` (production), `SameSite=Lax`, `Path=/`. `Domain` is unset with the proxy topology, or set to the parent domain with the custom-domain topology.
- **CSRF protection for cookie-authenticated requests:**
  - double-submit: a readable `klyro_csrf` cookie must match an `X-CSRF-Token` header on every POST, PUT, PATCH and DELETE;
  - plus an `Origin`/`Referer` allow-list check;
  - `SameSite=Lax` adds defence in depth.
- **Topology (decision M8-A):**
  - **Option 1, custom domain:** `app.<domain>` (Vercel) and `api.<domain>` (Railway) are the same site, so first-party cookies just work. This is the cleanest and the recommended option if you have a domain.
  - **Option 2, Next.js rewrite proxy:** `/api/*` on the frontend is forwarded to the backend, so the browser only ever talks to one origin. No domain is needed, but it adds a network hop, the backend sees the proxy's IP (per-IP limits must use forwarded headers), and **5 MB uploads through a Vercel external rewrite must be verified**.
  - *Rejected:* `SameSite=None` cross-site cookies (blocked by Safari, restricted by Chrome).
- **API contract:**
  - `POST /auth/login` sets the cookies and returns `{success, user}`. It no longer returns `access_token`.
  - New `POST /auth/logout` and `POST /auth/logout-all`.
  - `GET /users/me` is unchanged.
  - Bearer tokens are rejected unless `ALLOW_BEARER_AUTH=true` (default false; for API clients and tooling only).
- **Frontend:**
  - axios uses `withCredentials: true` and a CSRF-header interceptor.
  - All `localStorage` token code is removed, and the legacy keys are cleared on first load.
  - `AuthProvider` asks `/users/me` instead of checking for a stored token, and logout calls the API.
- **Migration impact:** everyone signs in once more after the deploy, because the old tokens are simply ignored. No data changes.
- **Tests:**
  - cookie flags in development and production;
  - login rotates the session, and logout revokes it (a reused cookie gets 401);
  - expiry and the TTL index;
  - CSRF: missing or mismatched token → 403, wrong `Origin` → 403;
  - Bearer rejected by default;
  - all existing tests ported to cookie sessions;
  - a Playwright login → dashboard → logout check proves no token is in `localStorage`.

### M8.3 Rate limiting

- **Store (decision M8-C):** a MongoDB fixed-window counter collection with a TTL index is recommended (no new infrastructure, and it works across multiple instances). The alternative is Redis, which needs a Redis service.
- **Keys:** per user for authenticated routes, per IP (and per email for login) for anonymous ones. Client IP comes from `uvicorn --proxy-headers --forwarded-allow-ips=<platform proxy>`, never from a raw `X-Forwarded-For`.
- **Response:** `429` with `Retry-After`; the frontend shows "Too many attempts, try again in N s".

| Route group | Limit (configurable) |
|---|---|
| `POST /auth/login` | 5/min per IP+email, 30/hour per IP; after 10 failures in 15 min on one email, 15-minute cool-down (same response, so no account enumeration) |
| `POST /auth/signup` | 5/hour per IP |
| `POST /resume/upload` | 10/hour per user |
| `GET /resume/file` | 30/min per user |
| AI: `/resume/analyze`, `/job/analyze`, `/job/skill-gap`, `/interview/create` | 10/min and 60/day per user |
| AI: `/interview/respond`, `/interview/next` | 30/min per user (a live interview needs headroom) |
| AI: roadmap build/refresh | 10/hour per user |
| Everything else | 300/min per IP (safety net) |

- **Daily AI budget:** a per-user cap on LLM calls, counted in `llm_service` (default 300/day, `AI_DAILY_CALL_LIMIT`). It's the backstop against credit abuse.
- **Tests:** limits trigger and reset; `Retry-After` is set; per-user isolation (one user can't exhaust another's quota); lockout does not reveal whether an email exists; `RATE_LIMITS_ENABLED=false` in the general test suite plus dedicated limiter tests.

### M8.4 Background report generation

- **Change:** when the last answer is evaluated, the turn marks the interview `completed` with `report_status: "pending"` and returns at once: `{completed: true, report: null, report_status: "pending"}`. The extra LLM call is no longer inside the request.
- **Worker (decision M8-D):**
  - Recommended: a MongoDB-leased, in-process worker started by the app's lifespan.
  - It atomically claims a pending job (`find_one_and_update` from `pending` → `running`, with a 2-minute lease) and runs the existing `generate_report`, then the skill-profile update, then the roadmap reassessment.
  - Each step is idempotent, so a crash mid-way is harmless.
  - Retries up to 3 times with backoff, then sets `report_status: "failed"`, with an owner-only `POST /interview/{id}/report/retry`.
  - On startup, expired leases are re-queued, so nothing is lost on a restart.
  - It's safe with several workers or instances because claims are atomic.
  - The alternative is a Redis queue (Arq or RQ), which means new infrastructure.
- **API:** `GET /interview/report/{id}` returns `202 {"status": "pending"|"running"}` while generating, `200` with the report when ready, and `{"status": "failed"}` with the retry option otherwise. History and dashboard show "Generating report…".
- **Frontend:** the report page polls (1 s, 2 s, 4 s, up to 10 s; it stops after 3 minutes with a retry button), and the interview page navigates straight to it.
- **Compatibility:** old interviews that already have a report are untouched. Stats only count interviews with a ready report (as today).
- **Tests:** the final turn returns without calling the report LLM; the job completes; lease recovery after a simulated crash; retry → failed → manual retry; two workers can't both run a job; the report-LLM call count is exactly 1; isolation on the retry route.

### M8.5 Docker and deployment preparation

- **Backend `Dockerfile`:**
  - multi-stage build on `python:3.13-slim` (or 3.14 to match development; the image build runs the test suite to confirm the choice);
  - runs as a non-root user, with `uvicorn --workers 2 --proxy-headers --forwarded-allow-ips` from env;
  - has a `HEALTHCHECK` on `/api/health`;
  - **contains no secrets**: all configuration comes from the environment at runtime;
  - a `.dockerignore` excludes `.env*`, `.venv`, tests and caches.
- **Frontend `Dockerfile`** (optional, since Vercel is the primary host): Next.js `output: "standalone"`, a non-root user, and `NEXT_PUBLIC_API_URL` set at build time.
- **`docker-compose.yml`** for local full-stack runs: `mongo:8` (with a named volume), backend and frontend. It uses a `.env` file you create locally and never commit.
- **Deployment guide (`docs/DEPLOYMENT.md`):**
  - Vercel: frontend root `frontend`.
  - Railway: backend root `backend`, Dockerfile or Procfile.
  - MongoDB Atlas: a least-privilege database user and an IP allow-list.
  - Cloudinary authenticated delivery.
  - A full environment-variable table for each service.
  - The cookie domain for the chosen topology (M8-A).
  - A post-deploy smoke test (`scripts/smoke_test.py`: health, ready, signup/login/logout on a throwaway account, CSRF rejection, security headers present).
- **Repo hygiene for the future monorepo:** `.gitattributes` (LF), a root `.gitignore` that mirrors both apps, and a CI workflow file (`.github/workflows/ci.yml`: backend tests with a MongoDB service container, frontend lint/test/build, `pip-audit`, `npm audit --omit=dev`, gitleaks). The workflow only runs once the GitHub repo exists.

### M8.6 Security testing and production readiness

- **Automated (all in the test suites):**
  - **Route-auth matrix:** enumerate every route in `app.routes` and assert 401 without a session, except an explicit public allow-list. New routes can't ship unauthenticated by accident.
  - **Ownership matrix:** for every route with an id parameter, another user gets 403 or 404.
  - Cookie flags, CSRF, rate limits, security headers, body caps, password policy, the production config refusal, and the background-job edge cases above.
- **Tools** (run locally now, and in CI later): `pip-audit`, `npm audit --omit=dev`, `bandit -r app` (static checks), gitleaks (secret scan of the working tree before the first commit). Findings are triaged in a report; nothing is auto-upgraded without review.
- **Manual review checklist:** authentication and session handling, authorization, input handling (prompt-injection wrapping already in place), file upload, secrets and config, logging/PII, dependency licences.
- **Production readiness doc:**
  - backups: an Atlas snapshot schedule, and an export of the Cloudinary resource list;
  - a restore drill;
  - monitoring: health checks, error rate, LLM failure-rate logs;
  - incident steps: rotate `SESSION_SECRET` (logs everyone out), rotate API keys;
  - rollback steps.

### Decisions needed for M8

| # | Decision | Options | Recommendation |
|---|---|---|---|
| **M8-A** | Cookie topology | (1) custom domain `app.`/`api.` · (2) Next.js `/api` proxy · ~~(3) cross-site cookies~~ | (1) if you have or will buy a domain; otherwise (2) |
| **M8-B** | Session model | Server-side sessions (revocable) · JWT inside a cookie (stateless, no real logout) | Server-side sessions |
| **M8-C** | Rate-limit store | MongoDB TTL counters · Redis | MongoDB (no new service) |
| **M8-D** | Background jobs | MongoDB-leased in-process worker · Redis queue | MongoDB-leased worker |
| **M8-E** | Hosting | Vercel + Railway + Atlas (as the original) · single Docker host (compose) | Vercel + Railway + Atlas |
| **M8-F** | Public API docs in production | Off · on · protected | Off (`ENABLE_API_DOCS` to re-enable) |
| **M8-G** | Building and testing Docker images | Install Docker Desktop here · verify only in CI after the repo exists | Docker Desktop, so images are tested before deploy |
| **M8-H** | Password minimum | 8 characters (new passwords only) · keep 6 | 8 |

**Infrastructure and credentials:**
- No new paid services under the recommended options.
- A custom domain only if you choose M8-A(1).
- Docker Desktop only if you choose M8-G.
- Internet is needed for `pip-audit`, `npm audit` and gitleaks rule updates, and for deployment.

**Risks:**
- **Everyone has to sign in once after the cookie switch.** That's acceptable before launch.
- **Getting the cookie and CSRF wiring wrong locks users out.** Mitigation: Playwright end-to-end checks in both topologies.
- **The CSP can break pages.** Mitigation: ship it report-only first.
- **Rate limits too tight for a real interview.** Mitigation: env-configurable limits, and generous limits on `respond`.

---

## M6 verification with real credentials, and the resume migration

### A. Verifying M6 with real AI and Cloudinary (checklist)

**Use a staging database:** `MONGO_DB_NAME=klyro_staging` (on local Mongo or your Atlas cluster) plus a throwaway account. Verification then never touches real user data.

1. **Configure** `backend/.env`:
   - `MONGO_URI`, `MONGO_DB_NAME=klyro_staging`, `JWT_SECRET`;
   - `OPENROUTER_API_KEY` and `PRIMARY_MODEL`. Pick a model that supports **structured (JSON-schema / tool) output**, otherwise every call goes through the repair-and-fallback path. A `FALLBACK_MODEL_1` is recommended.
   - `CLOUDINARY_*`.

   Also create `frontend/.env.local`.
2. **Provider check:** temporarily set `ENABLE_DEBUG_ROUTES=true` and call `GET /api/test_llm/test` while signed in. Expect `{"ok": true, "reply": "pong"}`. Set it back to `false` afterwards.
3. **Private resume:**
   - Upload a real PDF. The response has `file_url: null`.
   - **View** opens it.
   - Copy the link, wait more than 5 minutes, then open it again: expect a denial.
   - In the Cloudinary console the file's type is *authenticated*.
4. **Resume analysis:** check that `projects_detailed` and the claims match your resume, with nothing invented.
5. **Interview** (Chrome): Senior mode with "Project deep-dive" ticked. Give these answers:
   - one strong answer;
   - one weak answer (expect a follow-up);
   - one with a long pause and some "basically" / "you know";
   - one typed answer ("Type instead").
6. **Report → Summary:** check each of these.
   - The communication feedback doesn't mention confidence, nerves, honesty or personality.
   - Improved answers contain no facts you didn't say.
   - "Concepts to learn" is separate from the improved answer.
   - Project claims show their sources.
7. **Report → Replay:** the timeline markers line up roughly with what you did (start delay, the long pause, filler words). The typed answer shows "Typed answer — no speech timing".
8. **Roadmap:**
   - The first open builds it; the backend log shows exactly one `purpose=roadmap` line.
   - The activities are specific to the evidence, not generic.
   - Practice questions are labelled AI-generated.
   - Opening it again makes no new `purpose=roadmap` call.
   - Mark a topic **Done**, run another interview for the same role, and the topic comes first and becomes Verified or goes back to To do with the reason.
9. **Interview focus:** your past questions and scores appear, with working report links.
10. **Logs:** count `LLM malformed output, repairing` and `LLM failed` warnings and note latency per purpose. Confirm no prompt or answer text appears in the logs.
11. Send me the observations (no secrets). Prompt tuning would be a small, separately approved change.

### B. Migrating existing public resumes to private storage

**What it does.**
- `scripts/migrate_resumes_private.py` finds resume records that still have a public `file_url` and no private storage record.
- For each, it switches the **same Cloudinary file** from public to authenticated delivery (`uploader.rename(..., to_type="authenticated")`), with no download or re-upload.
- Only after Cloudinary confirms does it update that resume record: storage is recorded, `file_url` set to null, and a migration timestamp added. The database update is conditional, so a re-run never double-processes.
- Resume text and analyses are untouched; only file delivery changes.

**Important: which Cloudinary account holds the files.**
- Resumes uploaded by the **original NextRoundAI deployment** live in the Cloudinary account that deployment used.
- The script can only change files in the account whose credentials are in your `.env`.
- If your database is new (only Klyro uploads), there's nothing to migrate: all Klyro uploads are already private.
- If it's a copy of the original database, the old files are in the original author's account. You'd need that account's API credentials (with the owner's permission), or a different approach: download each file, re-upload it privately to your account, and ask the owner to delete the originals.
- Before the dry run, I propose a small, read-only change: the dry run will also count files whose URL points at a **different cloud name** than the configured one, so this is visible up front.

**Credentials required.**
- `MONGO_URI` and `MONGO_DB_NAME` for the database whose `resumes` will change. The database user needs read access for the dry run, and write access to `resumes` for apply.
- `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY` and `CLOUDINARY_API_SECRET` **for the account that owns the files**.

**Safe procedure (each step needs your go-ahead):**

0. **Backups:** an Atlas snapshot (or `mongodump --collection resumes`), and a Cloudinary resource list for the resume folder. The change is reversible: a rename back with `to_type="upload"`, then restoring the records.
1. **Confirm the target:** I print the host (credentials removed) and database name, and you confirm.
2. **Dry run:** `python -m scripts.migrate_resumes_private`. It prints counts only: public resumes, migratable, unrecognised URLs, and (after the proposed change) foreign-cloud files. A test proves it writes nothing.
3. **Pilot** (proposed addition, `--limit 1`): migrate one test resume, then check the app's View button works and the old public URL no longer does.
4. **Apply:** `python -m scripts.migrate_resumes_private --apply --confirm-db <name>`.
5. **Verify:** re-run the dry run (expect 0 public), and spot-check in the app.
6. **Rollback** if needed: the reverse rename plus restoring the record backup.

**Effect on users:** old public resume links (anywhere they were shared) stop working, which is the point. Owners open their file from the dashboard with a 5-minute link.

---

## 2. Cross-cutting risks

| Risk | Impact | Mitigation |
|---|---|---|
| No LLM credentials in the dev environment | AI features cannot be verified end to end | Fake-LLM tests for logic; you run the real-key checklist at the end of each milestone. Unverified items are flagged explicitly |
| Prompt/schema changes break old stored documents | Reports or history crash | Additive optional fields only, `version` markers, legacy-fixture regression tests |
| LLM latency grows with richer analysis | Slow interview turns | Extend existing calls instead of adding new ones; background report generation; timeouts |
| LLM hallucination (fabricated experience, accusatory tone) | Trust and fairness | Grounding rules + provenance labels + post-validation; deterministic metrics where possible |
| Web Speech API limits (browser support, fillers dropped) | Communication Coach accuracy | Show browser support up front; label metrics as approximate; server-side STT stays optional and future |
| Code-execution abuse | Server compromise or cost | External sandbox only, strict limits, rate limiting |
| Recording privacy | Legal and trust | Opt-in, private storage, deletion controls, retention |
| Breaking the frontend–backend contract during the auth fix | Interview flow breaks | Ship backend tolerant of the old params and frontend update in the same milestone; contract tests |
| Licensing ambiguity (no LICENSE upstream) | Distribution risk | Keep written permission from the author, NOTICE file, preserve history |

---

## 3. Files most likely to change (by milestone)

- **M1:** `backend/app/api/{interview,skill_gap,job_analysis,resume}.py`, `core/{retry,dependencies}.py`, `repositories/*`, `services/{question,interview_session,report}_service.py`, `database/database.py`, `main.py`; `frontend/src/components/dashboard/{Sidebar,DashboardLayout,AnalyzeSection}.tsx`, `components/interview/SpeechRecognition.tsx`, `services/{interview,analysis}.ts`, `app/dashboard/history/page.tsx`. New: `backend/tests/`, `.env.example` ×2, `database/indexes.py`.
- **M2:** `frontend/src/app/{layout,page,globals.css}`, `components/{auth,dashboard,interview,report}/*`, `lib/generateReport.ts`, `public/*`, READMEs, `NOTICE.md`.
- **M3:** `services/llm_service.py` + all LLM services, new `services/prompts/`, `services/skills/`.
- **M4–M6:** `services/{question,evaluation,report,resume_analyzer}_service.py`, new `services/interview_graph/`, `schemas/{evaluation,resume_analysis}.py`, new `api/{skills,roadmap}.py`, report and dashboard pages.
- **M7:** new `api/coding.py`, `services/coding/`, `services/code_runner/`, `frontend/src/app/dashboard/coding/`.

---

## Remaining work (as of 2026-11-27)

M1–M6 are done (M6.8 audio excluded). M8.1 and M8.3–M8.6 are done: rate limiting, background report generation, security headers and CSP, dependency audits, Dockerfiles and Compose, CI, the production startup check, and the smoke test.

**Waiting on your decisions or approval:**
- **M8.2 httpOnly cookie sessions (blocked).** First, prove that 5 MB uploads pass Vercel's external-rewrite proxy. Needs: confirmation of which Vercel account and team to use; approval to deploy the throwaway probe in `tools/vercel-proxy-probe/` and to turn Deployment Protection off for that project only (no bypass token is used).
- **M7 coding module (D2: hosted Judge0 behind a provider interface).** Starts only after the privacy wording in `docs/privacy/coding-interview-judge0.md` is approved.
- **D1 git layout.** Combined repo approved; the exact commands await your review. Nothing has been committed or pushed, and remotes are unchanged.
- **D4 real credentials.** Real `OPENROUTER_API_KEY` and model choice, so prompt quality (including roadmap and communication prompts) can be checked end to end. Real Cloudinary credentials for resume upload. Configure locally; never paste them into a conversation.
- **Cleanup.** Removing unused dependencies and files (listed in PROJECT_AUDIT §15) is deferred until you have an independent Klyro backup and have reviewed the list.
- **Data scripts against your real database (not approved).** `scripts/migrate_resumes_private.py` (existing public resumes → private storage) and `scripts/backfill_skill_profiles.py`. Both default to a dry run; neither has been run.

**Still open, lower priority:**
- Production deployment and the post-deploy smoke test against it.
- Migrate Motor to PyMongo's async API (Motor is deprecated upstream; PROJECT_AUDIT §15).
- Vitest stays on 3.x by decision; its dev-only advisories are accepted and documented in PROJECT_AUDIT §15.
- M6.8 audio recording, only if D3 is approved later.
