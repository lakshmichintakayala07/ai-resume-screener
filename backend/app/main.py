"""
FastAPI Main Application Entrypoint.
- Uses FastAPI lifespan context manager to initialize DB and seed CSV datasets.
- Global exception handlers ensure raw Python stack traces are NEVER returned.
- Configures CORS from environment variables.
- Serves both the REST API and the frontend SPA.
"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import CORS_ORIGINS, JWT_SECRET_IS_EPHEMERAL, PROJECT_NAME
from backend.app.routes import auth, dashboard, jobs, recommendations, resume, skills
from backend.app.services.ocr_service import is_ocr_available
from data.generate_sample_data import seed_database_and_resumes

logger = logging.getLogger("resumatch")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_STATIC_DIR = BASE_DIR / "frontend" / "static"
FRONTEND_INDEX_PATH = BASE_DIR / "frontend" / "templates" / "index.html"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if JWT_SECRET_IS_EPHEMERAL:
        logger.warning(
            "JWT_SECRET_KEY is not set in environment/.env. Using an ephemeral runtime secret "
            "(sessions reset on restart). Copy .env.example to .env and set JWT_SECRET_KEY."
        )
    if not is_ocr_available():
        logger.info(
            "Tesseract OCR binary not detected. Text-based PDFs and DOCX files work normally; "
            "scanned image-only PDFs will display an OCR-unavailable notice."
        )
    seed_database_and_resumes()
    yield


app = FastAPI(
    title=PROJECT_NAME,
    description=(
        "B.Tech Final Year Artificial Intelligence Project — NLP Resume Parser, "
        "Application-Generated Resume Scorer, TF-IDF + Cosine Similarity Job Recommender, "
        "and Skill Gap Analyzer (sample/demo job dataset)."
    ),
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Returns friendly validation errors without leaking internal tracebacks."""
    messages = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []) if x != "body")
        msg = err.get("msg", "Invalid input")
        messages.append(f"{loc}: {msg}" if loc else msg)
    return JSONResponse(
        status_code=422,
        content={"detail": "; ".join(messages) or "Invalid request data."},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception):
    """Catches any unexpected error and returns a clean message (never a stack trace)."""
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )


# Register API Routers
app.include_router(auth.router)
app.include_router(resume.router)
app.include_router(jobs.router)
app.include_router(skills.router)
app.include_router(recommendations.router)
app.include_router(dashboard.router)

if FRONTEND_STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_STATIC_DIR)), name="static")


@app.get("/", response_class=HTMLResponse)
async def serve_landing_page():
    """Serves the single-page web dashboard."""
    if FRONTEND_INDEX_PATH.exists():
        return HTMLResponse(content=FRONTEND_INDEX_PATH.read_text(encoding="utf-8"))
    return HTMLResponse(content="<h1>AI Resume Screening & Job Recommendation System</h1>")


@app.get("/api/health")
def health_check():
    """Health check endpoint including optional OCR availability status."""
    return {
        "status": "online",
        "system": PROJECT_NAME,
        "version": "2.0.0",
        "ocr_available": is_ocr_available(),
    }
