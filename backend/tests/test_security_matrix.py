"""M8.6 security matrices generated from the live route table.

New routes are covered automatically: an endpoint added without
authentication, or without an ownership check, fails these tests.
"""
import re

import pytest

from app.main import app

# Routes that are intentionally reachable without signing in.
PUBLIC = {
    ("GET", "/api/health"),
    ("GET", "/api/ready"),
    ("POST", "/api/auth/signup"),
    ("POST", "/api/auth/login"),
}

DUMMY = {"interview_id": "0" * 24, "job_id": "0" * 24, "item_id": "x"}
BODIES = {
    ("POST", "/api/interview/answer/{interview_id}"): {"question_number": 1, "answer": "x"},
    ("POST", "/api/interview/respond/{interview_id}"): {"question_number": 1, "answer": "x"},
    ("PATCH", "/api/roadmap/{job_id}/items/{item_id}"): {"status": "done"},
    ("POST", "/api/job/upload"): {"title": "t", "company": "c", "jd_text": "x"},
}


def api_routes():
    # The OpenAPI schema lists every mounted endpoint (FastAPI 0.13x wraps
    # included routers lazily, so app.routes does not expose them directly).
    for path, operations in app.openapi()["paths"].items():
        if path.startswith("/api/"):
            for method in operations:
                yield method.upper(), path


ALL = sorted(set(api_routes()))
PROTECTED = [r for r in ALL if r not in PUBLIC]


def fill(path: str, values: dict) -> str:
    return re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1), "x"), path)


def call(client, method, path, headers=None, values=DUMMY):
    kwargs = {"headers": headers or {}}
    body = BODIES.get((method, path))
    if body is not None:
        kwargs["json"] = body
    return client.request(method, fill(path, values), **kwargs)


def test_route_table_is_not_empty():
    assert len(PROTECTED) >= 25


@pytest.mark.parametrize("method,path", PROTECTED)
def test_every_non_public_route_requires_authentication(client, method, path):
    r = call(client, method, path)
    assert r.status_code == 401, f"{method} {path} answered {r.status_code} without authentication"


@pytest.mark.parametrize("method,path", PROTECTED)
def test_garbage_tokens_are_rejected(client, method, path):
    r = call(client, method, path, headers={"Authorization": "Bearer not.a.jwt"})
    assert r.status_code == 401


OWNED = [r for r in PROTECTED if "{interview_id}" in r[1] or "{job_id}" in r[1]]


@pytest.mark.parametrize("method,path", OWNED)
def test_other_users_resources_are_never_accessible(client, register, started_interview, mongo, method, path):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    interview_id = started_interview(alice)
    job_id = mongo.interview_sessions.find_one({})["job_id"]
    before = mongo.interview_sessions.find_one({})

    r = call(client, method, path, headers=bob, values={"interview_id": interview_id, "job_id": job_id, "item_id": "x"})
    assert r.status_code in (403, 404), f"{method} {path} let another user through ({r.status_code})"
    # Nothing of Alice's changed.
    after = mongo.interview_sessions.find_one({})
    assert after["questions"] == before["questions"] and after.get("status") == before.get("status")


def test_public_routes_list_is_exact():
    """Adding a public route must be a deliberate change to this test."""
    reachable = {r for r in ALL if r in PUBLIC}
    assert reachable == PUBLIC
