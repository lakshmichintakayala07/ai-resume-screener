"""
Centralized Application Configuration.
Reads all secrets and runtime settings from environment variables (.env).
Never hardcodes a static JWT secret key in source code.
"""

import os
import secrets
from pathlib import Path

# Base project root directory (two levels up from backend/app/config.py)
BASE_DIR = Path(__file__).resolve().parent.parent.parent


def _load_dotenv_file(env_path: Path) -> None:
    """Loads key=value pairs from a .env file into os.environ (without overwriting existing vars)."""
    try:
        from dotenv import load_dotenv
        load_dotenv(env_path)
        return
    except ImportError:
        pass

    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv_file(BASE_DIR / ".env")

APP_ENV = os.getenv("APP_ENV", "development").lower()
PROJECT_NAME = os.getenv("PROJECT_NAME", "AI Resume Screening & Job Recommendation System")

# Database URL (SQLite by default; switch to PostgreSQL via env var)
raw_db_url = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(BASE_DIR / 'ai_resume_screener.db').as_posix()}"
)
# Render/Heroku sometimes provide postgres:// which SQLAlchemy 2.x requires as postgresql://
if raw_db_url.startswith("postgres://"):
    raw_db_url = raw_db_url.replace("postgres://", "postgresql://", 1)
DATABASE_URL = raw_db_url

# JWT Secret Key: strictly read from env; generate an ephemeral CSPRNG secret if unset in dev
_env_secret = os.getenv("JWT_SECRET_KEY", "").strip()
if _env_secret:
    JWT_SECRET_KEY = _env_secret
    JWT_SECRET_IS_EPHEMERAL = False
else:
    if APP_ENV == "production":
        raise RuntimeError(
            "JWT_SECRET_KEY environment variable must be set when APP_ENV=production."
        )
    JWT_SECRET_KEY = secrets.token_urlsafe(48)
    JWT_SECRET_IS_EPHEMERAL = True

JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

# Upload settings
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
MAX_UPLOAD_SIZE_BYTES = MAX_UPLOAD_SIZE_MB * 1024 * 1024
UPLOAD_DIR = BASE_DIR / os.getenv("UPLOAD_DIR", "uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Data directories
DATA_DIR = BASE_DIR / "data"
JOBS_CSV_PATH = DATA_DIR / "jobs.csv"
JOBS_JSON_PATH = DATA_DIR / "jobs.json"
SKILLS_CSV_PATH = DATA_DIR / "skills.csv"
SAMPLE_RESUMES_DIR = DATA_DIR / "sample_resumes"

# Server settings
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

_raw_origins = os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000")
CORS_ORIGINS = [o.strip() for o in _raw_origins.split(",") if o.strip()]

# Optional Tesseract binary path
TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()
