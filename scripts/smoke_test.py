"""Post-deploy smoke test for a running Klyro deployment.

    python -m scripts.smoke_test https://your-frontend.example        # via the /api proxy
    python -m scripts.smoke_test https://your-api.example             # API directly

Optional, both create a throwaway account (``smoke-<random>@example.com``):

    --account   sign up, log in, read /users/me
    --upload    also upload a ~4.7 MB generated PDF to check large request
                bodies pass every proxy (expects 200, or 503 when file storage
                is not configured -- never 413/502/504)

Read-only by default. Prints PASS/FAIL per check and exits 1 on any failure.
No secrets are needed or printed.
"""
import argparse
import io
import os
import sys
import uuid

import requests

REQUIRED_HEADERS = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
}


class Smoke:
    def __init__(self, base: str):
        self.base = base.rstrip("/")
        self.failures = 0
        self.session = requests.Session()

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        print(f"{'PASS' if ok else 'FAIL'}  {name}{('  -- ' + detail) if detail else ''}")
        if not ok:
            self.failures += 1
        return ok

    def url(self, path: str) -> str:
        return f"{self.base}{path}"


def big_pdf() -> bytes:
    import fitz  # type: ignore

    doc = fitz.open()
    doc.new_page().insert_text((72, 72), "Klyro smoke test resume. Python FastAPI.")
    doc.embfile_add("payload.bin", os.urandom(4_900_000))
    data = doc.tobytes()
    doc.close()
    return data


def run(base: str, account: bool, upload: bool, dev: bool = False) -> int:
    s = Smoke(base)

    r = s.session.get(s.url("/api/health"), timeout=15)
    s.check("GET /api/health is 200", r.status_code == 200, str(r.status_code))
    for header, value in REQUIRED_HEADERS.items():
        s.check(f"security header {header}", r.headers.get(header, "").lower() == value.lower(), r.headers.get(header, "missing"))
    s.check("no-store on API responses", "no-store" in r.headers.get("cache-control", ""), r.headers.get("cache-control", "missing"))

    r = s.session.get(s.url("/api/ready"), timeout=15)
    body = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    s.check("GET /api/ready is 200 (database reachable)", r.status_code == 200, str(body))
    s.check("ready response exposes booleans only", set(body) <= {"status", "database", "ai_configured", "storage_configured"})

    if dev:
        print("SKIP  API docs disabled (production-only check; --dev)")
    else:
        r = s.session.get(s.url("/openapi.json"), timeout=15)
        s.check("API docs disabled (production)", r.status_code == 404, str(r.status_code))

    r = s.session.get(s.url("/api/users/me"), timeout=15)
    s.check("protected route rejects anonymous", r.status_code == 401, str(r.status_code))

    if account or upload:
        email = f"smoke-{uuid.uuid4().hex[:10]}@example.com"
        password = uuid.uuid4().hex
        r = s.session.post(s.url("/api/auth/signup"), json={"name": "Smoke Test", "email": email, "password": password}, timeout=30)
        s.check("signup", r.status_code == 200 and r.json().get("success") is True, str(r.status_code))
        r = s.session.post(s.url("/api/auth/login"), json={"email": email, "password": password}, timeout=30)
        token = r.json().get("access_token") if r.status_code == 200 else None
        # Cookie sessions (M8.2) are picked up by the session automatically.
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        s.check("login", r.status_code == 200 and r.json().get("success") is True, str(r.status_code))
        r = s.session.get(s.url("/api/users/me"), headers=headers, timeout=15)
        s.check("authenticated /users/me", r.status_code == 200 and r.json().get("email") == email, str(r.status_code))

        if upload:
            data = big_pdf()
            r = s.session.post(
                s.url("/api/resume/upload"),
                headers=headers,
                files={"file": ("smoke.pdf", io.BytesIO(data), "application/pdf")},
                timeout=120,
            )
            s.check(
                f"{len(data) / 1024 / 1024:.1f} MiB upload passes every proxy",
                r.status_code in (200, 503),
                f"{r.status_code} {r.text[:120]}",
            )

    print(f"\n{'ALL CHECKS PASSED' if not s.failures else f'{s.failures} CHECK(S) FAILED'}")
    return 1 if s.failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("base_url")
    parser.add_argument("--account", action="store_true", help="create a throwaway account and sign in")
    parser.add_argument("--upload", action="store_true", help="also upload a ~4.7 MB PDF (implies --account)")
    parser.add_argument("--dev", action="store_true", help="development stack: skip production-only checks")
    args = parser.parse_args()
    return run(args.base_url, args.account, args.upload, args.dev)


if __name__ == "__main__":
    sys.exit(main())
