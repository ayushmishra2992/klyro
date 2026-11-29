def test_signup_login_me(client, register):
    headers = register("alice@example.com")
    r = client.get("/api/users/me", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "alice@example.com"
    assert body["name"] == "Alice"
    assert "password" not in body


def test_duplicate_signup_keeps_legacy_contract(client, register):
    register("dup@example.com")
    r = client.post(
        "/api/auth/signup",
        json={"name": "Dup", "email": "dup@example.com", "password": "secret123"},
    )
    assert r.status_code == 200
    assert r.json() == {"message": "User already exists"}


def test_login_with_wrong_password(client, register):
    register("bob@example.com")
    r = client.post("/api/auth/login", json={"email": "bob@example.com", "password": "nope-nope"})
    assert r.status_code == 200
    assert r.json()["success"] is False


def test_password_is_hashed(client, register, mongo):
    register("hash@example.com", password="plaintext1")
    stored = mongo.users.find_one({"email": "hash@example.com"})
    assert stored["password"] != "plaintext1"
    assert stored["password"].startswith("$2")


def test_me_requires_token(client):
    assert client.get("/api/users/me").status_code == 401


def test_invalid_token_rejected(client):
    r = client.get("/api/users/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert r.status_code == 401


def test_token_with_malformed_subject_is_401_not_500(client):
    from app.core.jwt_handler import create_access_token

    token = create_access_token({"sub": "not-an-object-id"})
    r = client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_health_does_not_leak_collections(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert "collections" not in r.json()


def test_debug_llm_route_disabled_by_default(client):
    assert client.get("/api/test_llm/test").status_code == 404
