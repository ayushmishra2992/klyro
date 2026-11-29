import os


def _upload(client, headers, name="resume.pdf", content=b"", ctype="application/pdf"):
    return client.post("/api/resume/upload", headers=headers, files={"file": (name, content, ctype)})


def test_upload_requires_auth(client, pdf_bytes):
    r = client.post("/api/resume/upload", files={"file": ("r.pdf", pdf_bytes(), "application/pdf")})
    assert r.status_code == 401


def test_upload_and_fetch(client, register, pdf_bytes, fake_storage, mongo):
    headers = register()
    r = _upload(client, headers, content=pdf_bytes("Python developer"))
    assert r.status_code == 200, r.text
    assert r.json()["file_url"] is None  # private: no public link
    assert fake_storage == ["resume.pdf"]
    mine = client.get("/api/resume/my-resume", headers=headers).json()
    assert mine["file_name"] == "resume.pdf" and mine["private"] is True
    # Extracted text and storage details stay on the server.
    assert "parsed_text" not in mine and "storage" not in mine and "file_url" not in mine
    stored = mongo.resumes.find_one({})
    assert "Python developer" in stored["parsed_text"]
    assert stored["storage"]["type"] == "authenticated"


def test_rejects_non_pdf_extension(client, register):
    r = _upload(client, register(), name="resume.txt", content=b"%PDF-1.4 x", ctype="application/pdf")
    assert r.status_code == 400


def test_rejects_wrong_magic_bytes(client, register):
    r = _upload(client, register(), content=b"<html>not a pdf</html>")
    assert r.status_code == 400
    assert "valid PDF" in r.json()["detail"]


def test_rejects_oversized_file(client, register):
    big = b"%PDF-1.4\n" + b"0" * (5 * 1024 * 1024 + 10)
    r = _upload(client, register(), content=big)
    assert r.status_code == 413


def test_rejects_pdf_without_text(client, register):
    import fitz  # type: ignore

    doc = fitz.open()
    doc.new_page()
    empty = doc.tobytes()
    doc.close()
    r = _upload(client, register(), content=empty)
    assert r.status_code == 422


def test_path_traversal_filename_is_sanitised(client, register, pdf_bytes, fake_storage, tmp_path):
    before = set(os.listdir("."))
    r = _upload(client, register(), name="../../evil.pdf", content=pdf_bytes())
    assert r.status_code == 200
    assert fake_storage == ["evil.pdf"]
    # No temporary file is written to the working directory.
    assert set(os.listdir(".")) == before


def test_latest_resume_is_used(client, register, pdf_bytes, fake_llm):
    headers = register()
    _upload(client, headers, name="old.pdf", content=pdf_bytes("Old resume text"))
    _upload(client, headers, name="new.pdf", content=pdf_bytes("New resume text"))
    mine = client.get("/api/resume/my-resume", headers=headers).json()
    assert mine["file_name"] == "new.pdf"
    # Analysis reads the latest resume's text.
    client.post("/api/resume/analyze", headers=headers)
    prompt = next(c["prompt"] for c in fake_llm.calls if c["schema"] == "ResumeAnalysis")
    assert "New resume text" in prompt and "Old resume text" not in prompt


def test_my_resume_returns_null_when_absent(client, register):
    r = client.get("/api/resume/my-resume", headers=register())
    assert r.status_code == 200
    assert r.json() is None
