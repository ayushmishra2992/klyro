# Vercel proxy probe (unblocks M8.2)

**Question:** does Vercel's external-rewrite proxy, which Klyro's same-origin `/api` uses, pass 5 MB resume uploads and `Set-Cookie` headers intact? Vercel's documentation does not state a request-body limit for external rewrites, so it has to be measured.

**Status:** prepared and tested locally against a mock. **Not deployed.** Each step below needs explicit approval.

## What is deployed

A **separate throwaway Vercel project**, `klyro-proxy-probe`, containing only:
- `vercel.json`: `/api/*` → `https://httpbin.org/*`, the same rewrite and no-cache settings Klyro uses;
- `index.html`: a placeholder page.

It has no build step, no functions, no environment variables and no secrets, and none of Klyro's code or data.

## Steps (each needs approval)

1. **Create one preview deployment** of this folder in the approved Vercel team, as a new project named `klyro-proxy-probe`. The `target` is omitted, which means **preview**, not production. No custom domain.
2. **Make the preview reachable without credentials.** New projects usually protect previews with Vercel Authentication. For **this throwaway project only**, turn Deployment Protection off (Project → Settings → Deployment Protection), or deploy it where previews aren't protected. Leave every other project's protection unchanged.
   - **No bypass token and no Vercel login are used.** Everything sent to `/api` is forwarded to httpbin.org, which echoes request headers and cookies back. A bypass token sent as a header, or the Vercel login/bypass cookie a browser sends with every request to the preview's domain, could therefore reach a third party. `probe.py` sends no Vercel credentials and refuses to run if `VERCEL_PROTECTION_BYPASS` is set.
   - `probe.py` first loads the non-`/api` page `/`, which Vercel serves itself and never forwards. If that page is protected, the probe stops with exit code 3 before making any `/api` request.
   - While unprotected, the preview is a public proxy to httpbin.org at an unguessable URL. Keep that window short: run the probe straight away and do step 4.
3. **Run** `python tools/vercel-proxy-probe/probe.py https://<preview-url>`. It sends about 10.6 MiB of random bytes and a dummy cookie to httpbin.org through Vercel. Errors, redirects and non-JSON responses count as failed checks; the probe doesn't crash on them.
4. **Delete** the `klyro-proxy-probe` project afterwards.

## Interpreting the result

| Result | Meaning | Next step |
|---|---|---|
| All checks pass | Vercel's proxy carries Klyro's 5 MiB uploads and cookies | M8.2 can use the `/api` proxy as planned |
| Uploads fail (413/502), cookie checks pass | Vercel caps external-rewrite bodies below ~5 MiB | Use the custom-domain option for M8.2, or upload resumes straight to the API origin |
| Cookie checks fail | The proxy strips or blocks cookies | Use the custom-domain option for M8.2 |
