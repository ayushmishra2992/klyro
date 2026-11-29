"""M6.1 private resume storage (Cloudinary is stubbed; signing runs locally)."""
import asyncio
import io
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from app.services import cloudinary_service

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture
def cloudinary_creds(monkeypatch):
    """Fake credentials: enough for local URL signing, never used on the network."""
    monkeypatch.setenv("CLOUDINARY_CLOUD_NAME", "demo-cloud")
    monkeypatch.setenv("CLOUDINARY_API_KEY", "123456")
    monkeypatch.setenv("CLOUDINARY_API_SECRET", "test-secret")
    monkeypatch.setattr(cloudinary_service, "_configured", False)
    yield
    monkeypatch.setattr(cloudinary_service, "_configured", False)


def test_upload_uses_authenticated_type(monkeypatch, cloudinary_creds):
    calls = {}

    def fake_upload(file, **kwargs):
        calls.update(kwargs)
        assert isinstance(file, io.BytesIO)
        return {"public_id": "nextround/resumes/cv_ab12.pdf", "resource_type": "raw", "type": "authenticated"}

    monkeypatch.setattr(cloudinary_service.cloudinary.uploader, "upload", fake_upload)
    storage = cloudinary_service.upload_resume(b"%PDF-1.4", "cv.pdf")
    assert calls["type"] == "authenticated" and calls["resource_type"] == "raw"
    assert storage == {
        "provider": "cloudinary",
        "public_id": "nextround/resumes/cv_ab12.pdf",
        "resource_type": "raw",
        "type": "authenticated",
        "format": "",
    }


def test_signed_url_is_short_lived_and_signed(cloudinary_creds):
    url, expires_at = cloudinary_service.signed_resume_url(
        {"public_id": "nextround/resumes/cv.pdf", "resource_type": "raw", "type": "authenticated"},
        ttl_seconds=120,
    )
    query = parse_qs(urlsplit(url).query)
    assert query["type"] == ["authenticated"]
    assert query["signature"] and query["api_key"] == ["123456"]
    assert int(query["expires_at"][0]) == expires_at
    assert 0 < expires_at - datetime.now(timezone.utc).timestamp() <= 121


def test_public_id_from_legacy_url():
    url = "https://res.cloudinary.com/demo/raw/upload/v1712345/nextround/resumes/my_cv.pdf"
    assert cloudinary_service.public_id_from_url(url) == "nextround/resumes/my_cv.pdf"
    assert cloudinary_service.public_id_from_url("https://example.com/x.pdf") is None
    assert cloudinary_service.public_id_from_url(None) is None


def _upload(client, headers, pdf_bytes):
    return client.post(
        "/api/resume/upload",
        headers=headers,
        files={"file": ("cv.pdf", pdf_bytes(), "application/pdf")},
    )


def test_file_endpoint_returns_signed_link_for_owner_only(client, register, pdf_bytes, cloudinary_creds):
    alice = register("alice@example.com")
    bob = register("bob@example.com", name="Bob")
    _upload(client, alice, pdf_bytes)

    r = client.get("/api/resume/file", headers=alice)
    assert r.status_code == 200
    body = r.json()
    assert body["private"] is True and "signature=" in body["url"] and body["expires_at"]

    # Bob has no resume; he can never reach Alice's file.
    assert client.get("/api/resume/file", headers=bob).status_code == 404
    assert client.get("/api/resume/file").status_code == 401


def test_legacy_public_resume_still_opens(client, register, mongo):
    headers = register()
    uid = str(mongo.users.find_one({})["_id"])
    mongo.resumes.insert_one(
        {
            "user_id": uid,
            "file_name": "old.pdf",
            "file_url": "https://res.cloudinary.com/demo/raw/upload/v1/nextround/resumes/old.pdf",
            "parsed_text": "text",
            "created_at": datetime.now(timezone.utc),
        }
    )
    body = client.get("/api/resume/file", headers=headers).json()
    assert body == {
        "url": "https://res.cloudinary.com/demo/raw/upload/v1/nextround/resumes/old.pdf",
        "expires_at": None,
        "private": False,
    }
    assert client.get("/api/resume/my-resume", headers=headers).json()["private"] is False


# ---------------------------------------------------------------- migration

def _run_migration(*args, cloud=""):
    env = {**os.environ, "ENSURE_INDEXES": "false", "CLOUDINARY_CLOUD_NAME": cloud}
    return subprocess.run(
        [sys.executable, "-m", "scripts.migrate_resumes_private", *args],
        cwd=BACKEND, env=env, capture_output=True, text=True, timeout=60,
    )


def _legacy(name, cloud="klyro-cloud"):
    return {
        "user_id": "u1",
        "file_name": name,
        "file_url": f"https://res.cloudinary.com/{cloud}/raw/upload/v1/nextround/resumes/{name}",
        "parsed_text": "t",
        "created_at": datetime.now(timezone.utc),
    }


def _all(mongo):
    return list(mongo.resumes.find().sort("_id", 1))


def test_migration_dry_run_writes_nothing_and_apply_needs_confirmation(mongo):
    legacy = _legacy("Jane_Doe_CV.pdf")
    private = {**legacy, "file_url": None, "storage": {"type": "authenticated", "public_id": "p"}}
    mongo.resumes.insert_many([dict(legacy), dict(private)])
    before = _all(mongo)

    dry = _run_migration(cloud="klyro-cloud")
    assert dry.returncode == 0, dry.stderr
    assert (
        "[dry-run] public_resumes=1 migratable=1 other_account=0 unrecognised_urls=0 this_run=1 migrated=0"
        in dry.stdout
    )
    assert "Jane_Doe" not in dry.stdout  # no file names or URLs printed
    assert _all(mongo) == before

    for args in (["--apply"], ["--apply", "--confirm-db", "nextround"]):
        refused = _run_migration(*args, cloud="klyro-cloud")
        assert refused.returncode == 2 and "Nothing was changed" in refused.stderr
    # Apply also refuses when the Cloudinary account is not configured.
    no_cloud = _run_migration("--apply", "--confirm-db", "klyro_test")
    assert no_cloud.returncode == 2 and "CLOUDINARY_CLOUD_NAME" in no_cloud.stderr
    assert _all(mongo) == before


def test_dry_run_detects_files_from_another_account(mongo):
    mongo.resumes.insert_many(
        [
            _legacy("mine1.pdf", "klyro-cloud"),
            _legacy("mine2.pdf", "klyro-cloud"),
            _legacy("theirs.pdf", "original-author-cloud"),
            {**_legacy("odd.pdf"), "file_url": "https://example.com/odd.pdf"},
        ]
    )
    before = _all(mongo)
    dry = _run_migration(cloud="klyro-cloud")
    assert "public_resumes=4 migratable=2 other_account=1 unrecognised_urls=1 this_run=2" in dry.stdout
    assert "belong to a different Cloudinary account and are skipped" in dry.stdout
    assert "original-author-cloud" not in dry.stdout  # account names are not printed
    assert _all(mongo) == before

    # Without a configured account, other-account files can't be told apart.
    unknown = _run_migration()
    assert "migratable=3 other_account=0" in unknown.stdout
    assert "cannot be detected" in unknown.stdout


def test_limit_selects_a_pilot_batch(mongo):
    mongo.resumes.insert_many([_legacy(f"r{i}.pdf") for i in range(3)])
    before = _all(mongo)
    dry = _run_migration("--limit", "1", cloud="klyro-cloud")
    assert "migratable=3" in dry.stdout and "this_run=1" in dry.stdout
    assert "would make 1 file(s) private" in dry.stdout
    assert _all(mongo) == before
    assert _run_migration("--limit", "0", cloud="klyro-cloud").returncode == 2


def test_classify_and_batch_are_pure():
    from app.services.cloudinary_service import cloud_name_from_url, public_id_from_url
    from scripts.migrate_resumes_private import classify, select_batch

    docs = [{"file_url": _legacy("a.pdf")["file_url"]}, {"file_url": _legacy("b.pdf", "other")["file_url"]}]
    groups = classify(docs, public_id_from_url, cloud_name_from_url, "klyro-cloud")
    assert [pid for _, pid in groups["migratable"]] == ["nextround/resumes/a.pdf"]
    assert [pid for _, pid in groups["foreign"]] == ["nextround/resumes/b.pdf"]
    assert select_batch([1, 2, 3], 1) == [1] and select_batch([1, 2], None) == [1, 2]
    assert cloud_name_from_url("https://res.cloudinary.com/acme/raw/upload/x.pdf") == "acme"
    assert cloud_name_from_url("https://evil.example/res.cloudinary.com/acme/") is None


def test_migrate_one_updates_only_after_cloudinary_succeeds():
    from scripts.migrate_resumes_private import migrate_one

    updates = []

    async def mark(doc_id, storage):
        updates.append((doc_id, storage))
        return True

    ok = asyncio.run(migrate_one({"_id": 1}, "a/b.pdf", lambda pid: {"public_id": pid, "type": "authenticated"}, mark))
    assert ok and updates == [(1, {"public_id": "a/b.pdf", "type": "authenticated"})]

    def failing(pid):
        raise RuntimeError("cloudinary down")

    updates.clear()
    assert asyncio.run(migrate_one({"_id": 2}, "c.pdf", failing, mark)) is False
    assert updates == []
