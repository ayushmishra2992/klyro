# Klyro

**AI Interview Intelligence. Your Next Interview, Decoded.**

The Next.js frontend for Klyro: practice with an adaptive AI interviewer, defend the projects on your resume, get grounded feedback on every answer, and track your skills over time.

Klyro is built on [NextRoundAI](https://github.com/Shivamsharma9425/NextRoundAI-frontend) by Shivam Sharma. See `NOTICE.md`. The original README is preserved at [`docs/ORIGINAL_README.md`](docs/ORIGINAL_README.md).

## Stack

Next.js 16 (App Router) · React 19 · TypeScript · Tailwind CSS v4 · shadcn/ui on Base UI · react-hook-form + zod · Web Speech API (speech-to-text and text-to-speech) · jsPDF

## Run locally

```bash
npm install
cp .env.example .env.local   # NEXT_PUBLIC_API_URL, default http://127.0.0.1:8000
npm run dev                  # http://localhost:3000
```

The backend must be running (see `../backend/README.md`), and its `CORS_ORIGINS` must include the frontend's origin.

## Scripts

| Command | What it does |
|---|---|
| `npm run dev` | Development server |
| `npm run build` / `npm start` | Production build and server |
| `npm run lint` | ESLint |
| `npm test` | Vitest unit tests (score maths, settings migration, error parsing, topic averaging) |

## Features

- **Adaptive interviewer:** four interviewer styles (friendly, technical, senior engineer, pressure), follow-up questions, difficulty that adapts to your answers, and a "why this question" explanation on every question.
- **Project defense:** questions about the projects on your resume. Each claim is labelled by source: what the resume says, what you confirmed, and what the AI inferred.
- **Answer improvement:** a score with an explanation, a technical rubric or STAR breakdown, an improved version built only from what you said, and concepts to learn listed separately.
- **Skill tracking:** a skill profile with trends, recurring gaps, stale skills and practice recommendations. Your next interview for a matching role prioritises the weak areas.
- **Voice interview:** works in Chrome and Edge, with a typed-answer fallback elsewhere. The camera is a local self-view only and is never recorded.

## Project structure

```
src/
  app/            routes (/, /login, /signup, /dashboard/*)
  components/     brand, dashboard, interview, report, skills, charts, ui (shadcn)
  lib/            axios client, errors, settings, stats, PDF export
  services/       API wrappers (one per backend area)
  providers/      auth, theme, query
  types/          shared API types
```

Design tokens (dark navy, electric blue, WCAG AA-checked pairs) live in `src/app/globals.css`. Use `text-brand` for coloured text and `bg-primary` for fills.
