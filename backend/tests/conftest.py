"""Shared pytest fixtures.

Safety guarantees:
* Tests always use a dedicated database whose name ends in ``_test``.
  They never touch the application database (``nextround`` by default).
* All LLM calls are replaced by :class:`FakeLLM`; nothing reaches OpenRouter.
* Cloudinary uploads are replaced by a stub; nothing is uploaded.
"""
import os

# Environment must be configured before the app is imported. Values set here
# take precedence over any local .env file (python-dotenv does not override).
TEST_DB = os.getenv("TEST_MONGO_DB_NAME", "klyro_test")
os.environ["MONGO_URI"] = os.getenv("TEST_MONGO_URI", "mongodb://127.0.0.1:27017")
os.environ["MONGO_DB_NAME"] = TEST_DB
os.environ["JWT_SECRET"] = "test-secret-not-for-production"
os.environ["OPENROUTER_API_KEY"] = "test-key"
os.environ["PRIMARY_MODEL"] = "fake-model"
os.environ["FALLBACK_MODEL_1"] = ""
os.environ["FALLBACK_MODEL_2"] = ""
os.environ["CLOUDINARY_CLOUD_NAME"] = ""
os.environ["CLOUDINARY_API_KEY"] = ""
os.environ["CLOUDINARY_API_SECRET"] = ""
os.environ["ENABLE_DEBUG_ROUTES"] = "false"
os.environ["ENSURE_INDEXES"] = "true"
# Limits are exercised by tests/test_rate_limits.py, which turns them on.
os.environ["RATE_LIMITS_ENABLED"] = "false"
# Background report worker: poll fast and retry without delay in tests.
os.environ["REPORT_WORKER_POLL_SECONDS"] = "0.05"
os.environ["REPORT_JOB_BACKOFF_SECONDS"] = "0"
os.environ["LLM_RETRY_MULTIPLIER"] = "0"
os.environ["LLM_RETRY_MIN_WAIT"] = "0"
os.environ["LLM_RETRY_MAX_WAIT"] = "0"

if not TEST_DB.endswith("_test"):
    raise RuntimeError("Refusing to run tests against a non-test database.")

import fitz  # type: ignore  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # type: ignore  # noqa: E402
from pymongo import MongoClient  # type: ignore  # noqa: E402

from tests.fakes import FakeLLM  # noqa: E402


@pytest.fixture(scope="session")
def mongo():
    client = MongoClient(os.environ["MONGO_URI"], serverSelectionTimeoutMS=3000)
    client.admin.command("ping")
    db = client[TEST_DB]
    yield db
    client.drop_database(TEST_DB)
    client.close()


@pytest.fixture(scope="session")
def app():
    from app.main import app as fastapi_app

    return fastapi_app


@pytest.fixture(scope="session")
def client(app, mongo):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def clean_db(mongo):
    for name in mongo.list_collection_names():
        mongo[name].delete_many({})
    yield


@pytest.fixture(autouse=True)
def fake_llm(monkeypatch):
    from app.services import llm_service

    fake = FakeLLM()
    monkeypatch.setattr(llm_service, "_call_model", fake.call)
    return fake


@pytest.fixture(autouse=True)
def fake_storage(monkeypatch):
    uploads = []

    def _upload(content: bytes, filename: str) -> dict:
        uploads.append(filename)
        return {
            "provider": "cloudinary",
            "public_id": f"resumes/{len(uploads)}-{filename}",
            "resource_type": "raw",
            "type": "authenticated",
            "format": "",
        }

    import app.api.resume as resume_api

    monkeypatch.setattr(resume_api, "upload_resume", _upload)
    return uploads


def make_pdf(text: str = "Jane Doe\nPython FastAPI MongoDB\nFleet management app") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture
def pdf_bytes():
    return make_pdf


@pytest.fixture
def register(client):
    """Create a user and return auth headers."""

    def _register(email: str = "a@example.com", password: str = "secret123", name: str = "Alice"):
        r = client.post("/api/auth/signup", json={"name": name, "email": email, "password": password})
        assert r.status_code == 200, r.text
        r = client.post("/api/auth/login", json={"email": email, "password": password})
        token = r.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}

    return _register


@pytest.fixture
def prepared_job(client, pdf_bytes):
    """Run the full preparation pipeline for a user; return job id."""

    def _prepare(headers, title: str = "Backend Engineer"):
        r = client.post(
            "/api/resume/upload",
            headers=headers,
            files={"file": ("resume.pdf", pdf_bytes(), "application/pdf")},
        )
        assert r.status_code == 200, r.text
        assert client.post("/api/resume/analyze", headers=headers).status_code == 200
        r = client.post(
            "/api/job/upload",
            headers=headers,
            json={"title": title, "company": "Acme", "jd_text": "Python, Docker, Kubernetes, FastAPI"},
        )
        job_id = r.json()["job_id"]
        assert client.post(f"/api/job/analyze/{job_id}", headers=headers).status_code == 200
        r = client.post(f"/api/job/skill-gap/{job_id}", headers=headers)
        assert r.status_code == 200, r.text
        return job_id

    return _prepare


@pytest.fixture
def started_interview(client, prepared_job):
    def _start(headers):
        job_id = prepared_job(headers)
        r = client.post(f"/api/interview/create/{job_id}", headers=headers)
        assert r.status_code == 200, r.text
        interview_id = r.json()["interview_id"]
        assert client.post(f"/api/interview/start/{interview_id}", headers=headers).status_code == 200
        return interview_id

    return _start


def wait_for_report(client, headers, interview_id, timeout=15.0):
    """Poll GET /report until the background worker has produced it (M8.4)."""
    import time

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        r = client.get(f"/api/interview/report/{interview_id}", headers=headers)
        if r.status_code == 200:
            return r.json()
        assert r.status_code == 202, r.text
        if r.json().get("status") == "failed":
            return r.json()
        time.sleep(0.05)
    raise AssertionError("report was not generated in time")


@pytest.fixture
def complete_interview(client):
    """Answer every question, then wait for the background report."""

    def _complete(headers, interview_id, answer="answer", answer_meta=None):
        q = client.post(f"/api/interview/next/{interview_id}", headers=headers).json()
        while True:
            body = {"question_number": q["question_number"], "answer": answer}
            if answer_meta is not None:
                body["answer_meta"] = answer_meta
            r = client.post(f"/api/interview/respond/{interview_id}", headers=headers, json=body)
            assert r.status_code == 200, r.text
            data = r.json()
            if data["completed"]:
                assert data["report"] is None and data["report_status"] in ("pending", "running", "ready")
                return wait_for_report(client, headers, interview_id)
            q = data["next_question"]

    return _complete
