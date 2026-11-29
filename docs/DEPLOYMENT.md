# Deploying Klyro

Target: **Vercel** (frontend) + **Railway** (API) + **MongoDB Atlas** + **Cloudinary**.

Nothing in this guide has been deployed yet. Every secret is configured in each platform's dashboard. None is stored in the repository or baked into an image.

---

## 1. MongoDB Atlas

1. Create a cluster and a database user with **readWrite on the Klyro database only** (not `atlasAdmin`).
2. Network access: allow Railway's outbound IPs, or use Atlas Private Endpoints on paid tiers. Avoid `0.0.0.0/0` in production.
3. Connection string → `MONGO_URI`; database name → `MONGO_DB_NAME`. Keep `nextround` if you are using the original data.
4. Turn on continuous backups / snapshots, and test a restore once.

Indexes are created automatically at startup and are additive only (`ENSURE_INDEXES=true`).

## 2. Cloudinary

- New resumes are uploaded as **authenticated** (private) raw files and opened through short-lived signed links.
- Confirm that authenticated delivery is enabled for the account.
- Use an API key dedicated to Klyro.
- Old public files: see the resume migration in `FEATURE_IMPLEMENTATION_PLAN.md`. Don't run it without approval.

## 3. API on Railway

**Root directory:** `backend`. Build from the `Dockerfile` (target `runtime`), or use the `Procfile`.

| Variable | Value |
|---|---|
| `APP_ENV` | `production`. The app refuses to start with unsafe settings |
| `MONGO_URI`, `MONGO_DB_NAME` | from Atlas |
| `JWT_SECRET` | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `CORS_ORIGINS` | `https://<your-vercel-domain>`. https only; no localhost |
| `OPENROUTER_API_KEY`, `PRIMARY_MODEL`, `FALLBACK_MODEL_1` | your OpenRouter key and models with structured-output support |
| `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`, `CLOUDINARY_API_SECRET` | Cloudinary |
| `FORWARDED_ALLOW_IPS` | Railway's proxy address(es), so per-IP rate limits see real client IPs. Don't use `*` unless Railway guarantees it overwrites client-supplied `X-Forwarded-For` |
| `WEB_CONCURRENCY` | `2` (each worker also runs the background report loop; safe) |
| optional | `AI_DAILY_CALL_LIMIT` (300), `RATE_LIMIT_GLOBAL_PER_MINUTE` (300), `SIGNED_URL_TTL_SECONDS` (300), `ENABLE_API_DOCS` (keep unset) |

- **Health check path:** `/api/health` (liveness). `/api/ready` also checks MongoDB.
- **Never set** `ENABLE_DEBUG_ROUTES=true` in production; startup refuses it.

## 4. Frontend on Vercel

**Root directory:** `frontend`. **Framework:** Next.js.

| Variable | Value |
|---|---|
| `NEXT_PUBLIC_API_URL` | the API origin, e.g. `https://klyro-api.up.railway.app` |
| `API_PROXY_TARGET` | *(set when cookie sessions ship, M8.2)* the same API origin. Enables the same-origin `/api` proxy |
| `CSP_ENFORCE` | leave unset at first (Content-Security-Policy-**Report-Only**); set `true` once no violations are reported |

`next.config.ts` already:
- sends security headers;
- disables CDN caching of proxied `/api/*` responses (`x-vercel-enable-rewrite-caching: 0`).

## 5. After deploying: smoke test

```bash
cd backend
python -m scripts.smoke_test https://<frontend-domain>                     # read-only checks
python -m scripts.smoke_test https://<frontend-domain> --upload            # also: throwaway account + ~4.7 MB upload
```

The `--upload` run against the **Vercel** URL is the check that 5 MB resumes pass Vercel's proxy. **It must pass before cookie sessions (M8.2) are enabled.** Delete the throwaway `smoke-…@example.com` account afterwards if you wish.

## 6. Local full stack with Docker

```bash
cp .env.compose.example .env      # fill in JWT_SECRET (and optionally AI/storage keys)
docker compose up --build         # web http://localhost:3000, API http://localhost:8000
docker compose --profile test run --rm api-tests    # backend suite inside the API image
```

## 7. Operations

| Task | How |
|---|---|
| Rotate `JWT_SECRET` | Update on Railway and redeploy. Every user is signed out |
| Rotate OpenRouter / Cloudinary keys | Create a new key, update Railway, redeploy, then revoke the old key |
| Report jobs stuck | `GET /api/interview/report/{id}` shows `failed`; the owner can retry from the report page. Jobs whose worker crashed are picked up again automatically |
| Roll back | Redeploy the previous Railway / Vercel deployment. Schema changes are additive, so older versions keep working |
| Backups | Atlas snapshots; export the Cloudinary resource list periodically |
