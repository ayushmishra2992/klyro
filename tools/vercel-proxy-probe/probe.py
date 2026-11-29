"""Check what Vercel's external-rewrite proxy does with large uploads and cookies.

Targets the throwaway probe deployment in this folder, whose vercel.json
rewrites /api/* to https://httpbin.org/* (a public echo service). Sends only
random bytes and a dummy cookie -- no user data, no Klyro credentials.

    python probe.py https://<probe-preview>.vercel.app

The probe never sends Vercel credentials (no protection-bypass token, no
Vercel login cookie). Everything sent to /api is forwarded to httpbin.org,
which echoes request headers and cookies back, so any credential would leak to
a third party. The preview must therefore be reachable without Deployment
Protection; see README.md. If it is protected, the probe stops before making
any /api request.

Checks:
  1. a 4.7 MiB multipart upload (Klyro's resume limit is 5 MiB) arrives intact
  2. a 5.9 MiB upload (just under Klyro's 6 MiB request cap) arrives intact
  3. Set-Cookie from the upstream reaches the browser through the proxy
  4. the cookie is sent back upstream on the next request
  5. proxied API responses are not cached by Vercel's CDN
Exit code 0 only if every check passes; 3 if the preview is protected.
"""
import base64
import os
import sys

import requests

MIB = 1024 * 1024
PROTECTED_EXIT = 3


def _json(response: requests.Response):
    """The response body as a dict, or None if it is not a JSON object."""
    try:
        data = response.json()
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _describe(response: requests.Response) -> str:
    content_type = response.headers.get("content-type", "unknown").split(";")[0]
    return f"HTTP {response.status_code}, content-type {content_type}"


def _is_protected(base: str) -> bool:
    """Probe the static page (served by Vercel itself, never proxied) without
    credentials. Deployment Protection answers with 401/403 or a redirect to
    Vercel's login."""
    r = requests.get(f"{base}/", allow_redirects=False, timeout=30)
    return r.status_code in (401, 403) or 300 <= r.status_code < 400


def main(base: str) -> int:
    base = base.rstrip("/")
    if os.getenv("VERCEL_PROTECTION_BYPASS"):
        print("Refusing to run: VERCEL_PROTECTION_BYPASS is set. This probe never sends Vercel "
              "credentials, because /api requests are forwarded to httpbin.org. Unset it.")
        return 2

    try:
        protected = _is_protected(base)
    except requests.RequestException as exc:
        print(f"Could not reach {base}/: {type(exc).__name__}")
        return 1
    if protected:
        print("The preview is protected by Vercel Deployment Protection, so no /api request was made.\n"
              "Turn protection off for the throwaway probe project only (see README.md) and run again.")
        return PROTECTED_EXIT

    # A fresh session: it holds no Vercel cookies, only what httpbin sets.
    session = requests.Session()
    failures = 0

    def check(name: str, ok: bool, detail: str = "") -> None:
        nonlocal failures
        failures += 0 if ok else 1
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'  -- ' + detail if detail else ''}")

    def get(path: str):
        try:
            return session.get(f"{base}{path}", allow_redirects=False, timeout=30), None
        except requests.RequestException as exc:
            return None, type(exc).__name__

    for size in (int(4.7 * MIB), int(5.9 * MIB)):
        name = f"{size / MIB:.1f} MiB upload through Vercel"
        try:
            r = session.post(
                f"{base}/api/anything",
                files={"file": ("probe.pdf", os.urandom(size), "application/pdf")},
                allow_redirects=False,
                timeout=180,
            )
        except requests.RequestException as exc:
            check(name, False, type(exc).__name__)
            continue
        data = _json(r) if r.status_code == 200 else None
        if data is None:
            check(name, False, f"{_describe(r)}, no JSON echo from upstream")
            continue
        echoed = (data.get("files") or {}).get("file") or ""
        if echoed.startswith("data:"):
            try:
                received = len(base64.b64decode(echoed.split(",", 1)[1]))
            except (IndexError, ValueError):
                received = None
        else:
            received = len(echoed.encode("latin-1", "ignore"))
        check(name, received == size, f"{_describe(r)}, upstream received {received} of {size} bytes")

    r, error = get("/api/cookies/set?klyro_probe=ok")
    if r is None:
        check("Set-Cookie passes through the proxy", False, error)
    else:
        set_cookie = r.headers.get("set-cookie", "")
        check("Set-Cookie passes through the proxy", "klyro_probe=ok" in set_cookie, _describe(r))

    r, error = get("/api/cookies")
    if r is None:
        check("cookie is forwarded upstream", False, error)
    else:
        data = _json(r) if r.status_code == 200 else None
        cookies = (data or {}).get("cookies") or {}
        detail = _describe(r) + ("" if data is not None else ", not a JSON echo")
        check("cookie is forwarded upstream", cookies.get("klyro_probe") == "ok", detail)

    statuses, reached = [], True
    for _ in range(2):
        r, error = get("/api/uuid")
        reached = reached and r is not None and r.status_code == 200
        statuses.append(error if r is None else r.headers.get("x-vercel-cache", "absent"))
    check("API responses are not served from CDN cache", reached and "HIT" not in statuses,
          f"x-vercel-cache={statuses}")

    print("\nALL CHECKS PASSED" if not failures else f"\n{failures} CHECK(S) FAILED")
    return 1 if failures else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
