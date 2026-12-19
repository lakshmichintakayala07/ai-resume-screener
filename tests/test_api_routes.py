"""API integration tests: Auth, Ownership Isolation, Resume Upload, Errors, Jobs, Skills, Recommendations."""

import pymupdf

from backend.app.config import MAX_UPLOAD_SIZE_BYTES, SAMPLE_RESUMES_DIR
from tests.conftest import register_and_get_headers


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(pymupdf.Rect(40, 40, 550, 800), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


def test_health_endpoint(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "online"
    assert "ocr_available" in body


def test_auth_register_login_me_logout_revocation(client):
    # Register
    reg = client.post(
        "/api/auth/register",
        json={"name": "Flow User", "email": "flow_user@example.com", "password": "Password@123"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={"name": "Flow User", "email": "flow_user@example.com", "password": "Password@123"},
    )
    assert dup.status_code == 400

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "flow_user@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # /me works with valid token
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "flow_user@example.com"

    # Logout revokes token server-side
    out = client.post("/api/auth/logout", headers=headers)
    assert out.status_code == 200

    after = client.get("/api/auth/me", headers=headers)
    assert after.status_code == 401


def test_user_a_cannot_access_user_b_resume_or_analysis(client):
    _, headers_a, _ = register_and_get_headers(client, "User Alpha", "alpha_iso@example.com")
    _, headers_b, _ = register_and_get_headers(client, "User Beta", "beta_iso@example.com")

    sample_path = SAMPLE_RESUMES_DIR / "sample_ai_engineer.pdf"
    up_b = client.post(
        "/api/resume/upload",
        headers=headers_b,
        files={"file": (sample_path.name, sample_path.read_bytes(), "application/pdf")},
    )
    assert up_b.status_code == 201
    resume_b_id = up_b.json()["resume_id"]

    # Unauthenticated access rejected
    assert client.get(f"/api/resume/{resume_b_id}").status_code == 401
    assert client.get(f"/api/resume/{resume_b_id}/analysis").status_code == 401

    # User A blocked with 403 on ALL User B private endpoints
    assert client.get(f"/api/resume/{resume_b_id}", headers=headers_a).status_code == 403
    assert client.get(f"/api/resume/{resume_b_id}/analysis", headers=headers_a).status_code == 403
    assert client.get(f"/api/recommendations/{resume_b_id}", headers=headers_a).status_code == 403
    assert client.get(f"/api/dashboard/stats/{resume_b_id}", headers=headers_a).status_code == 403
    assert client.delete(f"/api/resume/{resume_b_id}", headers=headers_a).status_code == 403

    # User B can still access their own resume
    assert client.get(f"/api/resume/{resume_b_id}/analysis", headers=headers_b).status_code == 200


def test_resume_upload_error_handling_cases(client):
    _, headers, _ = register_and_get_headers(client, "Error Tester", "errors_api@example.com")

    # 1. Empty file
    r_empty = client.post(
        "/api/resume/upload",
        headers=headers,
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert r_empty.status_code == 400
    assert "empty" in r_empty.json()["detail"].lower()

    # 2. Unsupported file type
    r_type = client.post(
        "/api/resume/upload",
        headers=headers,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert r_type.status_code == 400
    assert "unsupported" in r_type.json()["detail"].lower()

    # 3. .txt renamed to .pdf
    r_fake = client.post(
        "/api/resume/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"plain text masquerading as pdf", "application/pdf")},
    )
    assert r_fake.status_code == 422
    assert "not a valid pdf" in r_fake.json()["detail"].lower()

    # 4. Corrupted PDF
    r_corrupt = client.post(
        "/api/resume/upload",
        headers=headers,
        files={"file": ("corrupt.pdf", b"%PDF-1.7\ngarbage\x00\xff", "application/pdf")},
    )
    assert r_corrupt.status_code == 422
    assert "Traceback" not in r_corrupt.text

    # 5. Oversized file (> 10 MB)
    r_big = client.post(
        "/api/resume/upload",
        headers=headers,
        files={"file": ("huge.pdf", b"%PDF-1.4\n" + (b"0" * (MAX_UPLOAD_SIZE_BYTES + 10)), "application/pdf")},
    )
    assert r_big.status_code == 413
    assert "too large" in r_big.json()["detail"].lower()

    # 6. Valid PDF with zero technical skills
    no_skills_pdf = _make_pdf_bytes(
        "Rahul Plain\n\nObjective\nI enjoy painting, cooking, trekking, and organizing neighborhood charity events."
    )
    r_noskills = client.post(
        "/api/resume/upload",
        headers=headers,
        files={"file": ("no_skills.pdf", no_skills_pdf, "application/pdf")},
    )
    assert r_noskills.status_code == 201
    body = r_noskills.json()
    assert body["data"]["skill_count"] == 0
    assert any("No technical skills" in w for w in body["warnings"])


def test_jobs_skills_and_recommendations_api(client):
    # Jobs list + search + filters + 404
    jobs_resp = client.get("/api/jobs")
    assert jobs_resp.status_code == 200
    assert len(jobs_resp.json()) >= 30

    search = client.get("/api/jobs/search", params={"q": "Machine Learning", "skill": "Python", "max_experience": 2})
    assert search.status_code == 200
    assert search.json()["count"] >= 1

    assert client.get("/api/jobs/99999").status_code == 404

    # Skills API
    all_skills = client.get("/api/skills")
    assert all_skills.status_code == 200
    assert all_skills.json()["total"] >= 100

    nlp_skills = client.get("/api/skills/NLP")
    assert nlp_skills.status_code == 200
    assert nlp_skills.json()["count"] >= 10
    assert client.get("/api/skills/NonExistentCategory").status_code == 404

    # Recommendations + Dashboard stats
    _, headers, _ = register_and_get_headers(client, "Rec Tester", "rec_tester@example.com")
    sample = client.post("/api/resume/samples/sample_btech_ai_fresher_ananya.pdf/analyze", headers=headers)
    assert sample.status_code == 201
    rid = sample.json()["resume_id"]

    rec = client.get(f"/api/recommendations/{rid}?top_n=10", headers=headers)
    assert rec.status_code == 200
    rec_body = rec.json()
    assert len(rec_body["recommendations"]) == 10
    scores = [j["match_percentage"] for j in rec_body["recommendations"]]
    assert scores == sorted(scores, reverse=True)
    assert "skill_gap_overview" in rec_body

    dash = client.get(f"/api/dashboard/stats/{rid}", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["skills_count"] >= 15
    assert "top_missing_skills" in dash.json()["skill_gap_summary"]
