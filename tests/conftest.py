"""Shared pytest configuration with an isolated temporary SQLite database."""

import os
import tempfile
from pathlib import Path

# Point DATABASE_URL & UPLOAD_DIR to a temporary directory BEFORE importing app modules
_TMP_DIR = Path(tempfile.mkdtemp(prefix="resumatch_test_"))
os.environ["DATABASE_URL"] = f"sqlite:///{(_TMP_DIR / 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(_TMP_DIR / "uploads")
os.environ["JWT_SECRET_KEY"] = "test-only-ephemeral-secret-key-for-pytest-suite-123456"
os.environ["APP_ENV"] = "test"

import pytest
from fastapi.testclient import TestClient

from backend.app.database.connection import Base, SessionLocal, engine
from backend.app.main import app
from data.generate_sample_data import seed_database_and_resumes


@pytest.fixture(scope="session", autouse=True)
def init_test_db():
    Base.metadata.drop_all(bind=engine)
    seed_database_and_resumes(force_regenerate_files=True)
    yield
    engine.dispose()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def register_and_get_headers(client: TestClient, name: str, email: str, password: str = "StrongPass@1"):
    """Registers a user (or logs in if already registered) and returns (user, headers, token)."""
    resp = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    if resp.status_code == 400:
        resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code in (200, 201), resp.text
    data = resp.json()
    token = data["access_token"]
    return data["user"], {"Authorization": f"Bearer {token}"}, token
