"""M8.1 production baseline: headers, request ids, body limits, readiness,
password policy, production config validation, docs toggle."""
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import production_problems
from app.core.security import hash_password

BACKEND = Path(__file__).resolve().parents[1]
STRONG = "x" * 40


# ---------------------------------------------------------------- headers & ids

def test_security_headers_on_api_responses(client):
    r = client.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert r.headers["Cache-Control"] == "no-store"
    assert "default-src 'none'" in r.headers["Content-Security-Policy"]
    assert "Strict-Transport-Security" not in r.headers  # development


def test_headers_also_on_errors(client):
    r = client.get("/api/users/me")
    assert r.status_code == 401 and r.headers["X-Frame-Options"] == "DENY"


def test_request_id_generated_or_propagated(client):
    generated = client.get("/api/health").headers["X-Request-ID"]
    assert len(generated) == 32
    assert client.get("/api/health", headers={"X-Request-ID": "trace-abc-123"}).headers["X-Request-ID"] == "trace-abc-123"
    # Unsafe incoming ids are replaced, not echoed.
    assert client.get("/api/health", headers={"X-Request-ID": "bad id!<script>"}).headers["X-Request-ID"] != "bad id!<script>"


def test_access_log_has_no_query_or_body(client, caplog):
    caplog.set_level("INFO", logger="klyro")
    client.post("/api/auth/login?token=SECRET-QUERY", json={"email": "a@example.com", "password": "SECRET-BODY"})
    text = caplog.text
    assert "request | id=" in text and "/api/auth/login" in text
    assert "SECRET-QUERY" not in text and "SECRET-BODY" not in text


# ---------------------------------------------------------------- body limits

def test_json_body_limit(client, register):
    headers = register()
    big = {"title": "T", "company": "C", "jd_text": "x" * (300 * 1024)}
    r = client.post("/api/job/upload", headers=headers, json=big)
    assert r.status_code == 413
    assert r.headers["X-Content-Type-Options"] == "nosniff"


def test_upload_body_limit_before_reading(client, register):
    headers = register()
    huge = b"%PDF-1.4\n" + b"0" * (7 * 1024 * 1024)
    r = client.post("/api/resume/upload", headers=headers, files={"file": ("r.pdf", huge, "application/pdf")})
    assert r.status_code == 413


def test_normal_requests_unaffected(client, register, pdf_bytes):
    headers = register()
    r = client.post("/api/resume/upload", headers=headers, files={"file": ("r.pdf", pdf_bytes(), "application/pdf")})
    assert r.status_code == 200


# ---------------------------------------------------------------- readiness

def test_health_is_liveness_only_and_ready_checks_db(client):
    assert client.get("/api/health").json() == {"status": "healthy"}
    ready = client.get("/api/ready")
    assert ready.status_code == 200
    body = ready.json()
    assert body["status"] == "ready" and body["database"] == "ok"
    assert set(body) == {"status", "database", "ai_configured", "storage_configured"}
    assert all(isinstance(body[k], bool) for k in ("ai_configured", "storage_configured"))


# ---------------------------------------------------------------- passwords

def _signup(client, password, email="p@example.com", name="Pat"):
    return client.post("/api/auth/signup", json={"name": name, "email": email, "password": password})


def test_new_passwords_need_8_chars(client):
    assert _signup(client, "short7!").status_code == 422
    assert _signup(client, "eightchr").status_code == 200


def test_password_byte_limit_and_blank(client):
    assert _signup(client, "é" * 37).status_code == 422  # 74 UTF-8 bytes
    assert _signup(client, " " * 10, email="b@example.com").status_code == 422
    assert _signup(client, "a" * 72, email="c@example.com").status_code == 200


def test_name_is_trimmed_and_bounded(client, mongo):
    assert _signup(client, "goodpassword", name="   ").status_code == 422
    assert _signup(client, "goodpassword", name="x" * 81, email="n@example.com").status_code == 422
    assert _signup(client, "goodpassword", name="  Ann   Lee ", email="m@example.com").status_code == 200
    assert mongo.users.find_one({"email": "m@example.com"})["name"] == "Ann Lee"


def test_existing_short_password_still_logs_in(client, mongo):
    mongo.users.insert_one(
        {
            "name": "Legacy",
            "email": "legacy@example.com",
            "password": hash_password("abc123"),  # created under the old 6-char rule
            "created_at": datetime.now(timezone.utc),
        }
    )
    r = client.post("/api/auth/login", json={"email": "legacy@example.com", "password": "abc123"})
    assert r.status_code == 200 and r.json()["success"] is True


# ---------------------------------------------------------------- production config

def test_production_problems_catches_unsafe_settings():
    good = {"required_secrets": ["JWT_SECRET"], "JWT_SECRET": STRONG, "CORS_ORIGINS": ["https://klyro.app"]}
    assert production_problems(good) == []

    problems = production_problems(
        {
            "required_secrets": ["JWT_SECRET"],
            "JWT_SECRET": "change-me",
            "CORS_ORIGINS": ["http://localhost:3000"],
            "ENABLE_DEBUG_ROUTES": True,
            "SESSION_COOKIE_SECURE": False,
        }
    )
    text = " ".join(problems)
    assert "JWT_SECRET must be at least 32" in text
    assert "localhost" in text
    assert "ENABLE_DEBUG_ROUTES" in text
    assert "SESSION_COOKIE_SECURE" in text
    assert "change-me" not in text  # values are never echoed
    assert production_problems({**good, "CORS_ORIGINS": ["*"]})
    assert production_problems({**good, "CORS_ORIGINS": ["http://klyro.app"]})


def _import_app(**env):
    full = {**os.environ, "ENSURE_INDEXES": "false", **env}
    code = (
        "import app.main as m;"
        "print('DOCS', m.app.docs_url, m.app.openapi_url)"
    )
    return subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=full, capture_output=True, text=True, timeout=60)


def test_production_refuses_weak_config():
    r = _import_app(APP_ENV="production", JWT_SECRET="short", CORS_ORIGINS="https://klyro.app")
    assert r.returncode != 0
    assert "Unsafe production configuration" in r.stderr and "short" not in r.stderr.split("Unsafe")[1]


def test_production_disables_docs_by_default():
    ok = _import_app(APP_ENV="production", JWT_SECRET=STRONG, CORS_ORIGINS="https://klyro.app")
    assert ok.returncode == 0, ok.stderr
    assert "DOCS None None" in ok.stdout
    enabled = _import_app(APP_ENV="production", JWT_SECRET=STRONG, CORS_ORIGINS="https://klyro.app", ENABLE_API_DOCS="true")
    assert "DOCS /docs /openapi.json" in enabled.stdout


def test_development_keeps_docs(client):
    assert client.get("/openapi.json").status_code == 200
