"""M8.3 rate limiting (enforcement switched on for this module only)."""
import pytest

from app.services import rate_limit
from app.services.rate_limit import MINUTE


@pytest.fixture(autouse=True)
def limits_on(monkeypatch):
    monkeypatch.setenv("RATE_LIMITS_ENABLED", "true")


def _login(client, email="a@example.com", password="wrong-password"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_limit_per_ip_and_email(client, register):
    register("a@example.com")  # signup + one successful login
    for _ in range(4):
        assert _login(client).status_code == 200
    r = _login(client)
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) >= 1
    assert "Too many requests" in r.json()["detail"]
    # A different email from the same client is limited separately.
    assert _login(client, email="other@example.com").status_code == 200


def test_failed_login_cooldown_does_not_reveal_accounts(client, register, monkeypatch):
    monkeypatch.setitem(rate_limit.RULES, "login_ip_email", [(1000, MINUTE)])
    register("real@example.com", password="right-password")
    responses = {}
    for email in ("real@example.com", "ghost@example.com"):
        for _ in range(10):
            _login(client, email=email)
        r = _login(client, email=email, password="right-password")
        responses[email] = (r.status_code, r.json()["detail"])
    # Even the correct password is refused during the cool-down, and an
    # existing account looks exactly like a non-existent one.
    assert responses["real@example.com"][0] == 429
    assert responses["real@example.com"] == responses["ghost@example.com"]
    assert "sign-in attempts" in responses["real@example.com"][1]


def test_signup_limit_per_ip(client):
    for i in range(5):
        r = client.post("/api/auth/signup", json={"name": "N", "email": f"s{i}@example.com", "password": "password123"})
        assert r.status_code == 200
    r = client.post("/api/auth/signup", json={"name": "N", "email": "s9@example.com", "password": "password123"})
    assert r.status_code == 429


def test_user_limits_are_isolated(client, register, monkeypatch):
    monkeypatch.setitem(rate_limit.RULES, "resume_file", [(2, MINUTE)])
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    codes = [client.get("/api/resume/file", headers=alice).status_code for _ in range(3)]
    assert codes == [404, 404, 429]  # no resume -> 404 until the limit trips
    assert client.get("/api/resume/file", headers=bob).status_code == 404


def test_daily_ai_budget(client, register, pdf_bytes, monkeypatch, fake_llm):
    monkeypatch.setenv("AI_DAILY_CALL_LIMIT", "2")
    headers = register()
    client.post("/api/resume/upload", headers=headers, files={"file": ("r.pdf", pdf_bytes(), "application/pdf")})
    assert client.post("/api/resume/analyze", headers=headers).status_code == 200
    assert client.post("/api/resume/analyze", headers=headers).status_code == 200
    r = client.post("/api/resume/analyze", headers=headers)
    assert r.status_code == 429 and "AI usage limit" in r.json()["detail"]
    assert fake_llm.count("ResumeAnalysis") == 2  # the third call never reached the model


def test_global_safety_net_exempts_health(client, register, monkeypatch):
    monkeypatch.setitem(rate_limit.RULES, "global_ip", [(3, MINUTE)])
    for _ in range(5):
        assert client.get("/api/health").status_code == 200
    codes = [client.get("/api/users/me").status_code for _ in range(4)]
    assert codes[-1] == 429


def test_counters_store_no_raw_identifiers(client, register, mongo):
    register("private.person@example.com")
    _login(client, email="private.person@example.com")
    ids = " ".join(str(d["_id"]) for d in mongo.rate_limits.find())
    assert ids
    assert "private.person" not in ids and "testclient" not in ids
    assert all("expires_at" in d for d in mongo.rate_limits.find())


def test_disabled_flag_turns_limits_off(client, monkeypatch):
    monkeypatch.setenv("RATE_LIMITS_ENABLED", "false")
    for _ in range(8):
        assert _login(client).status_code == 200
