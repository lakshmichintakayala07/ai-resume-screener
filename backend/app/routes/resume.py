"""
Resume API Routes.
All resume endpoints require authentication and enforce strict per-user ownership:
User A cannot access User B's resumes or analysis results.
"""

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.app.config import MAX_UPLOAD_SIZE_BYTES, MAX_UPLOAD_SIZE_MB, SAMPLE_RESUMES_DIR
from backend.app.database.connection import get_db
from backend.app.database.models import Resume, User
from backend.app.services.pdf_parser import ResumeParsingError
from backend.app.services.resume_service import (
    save_and_analyze_resume,
    serialize_resume_analysis,
)
from backend.app.utils.auth_utils import get_current_user

router = APIRouter(prefix="/api/resume", tags=["Resume"])

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def get_owned_resume_or_403(resume_id: int, current_user: User, db: Session) -> Resume:
    """Fetches a resume and verifies it belongs to `current_user`."""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    if resume.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. You can only view your own resumes.",
        )
    return resume


@router.get("")
def list_my_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lists resumes uploaded by the currently logged-in user."""
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.uploaded_at.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "filename": r.filename,
            "candidate_name": r.candidate_name or "Unnamed Candidate",
            "resume_score": r.resume_score,
            "uploaded_at": r.uploaded_at.isoformat() if r.uploaded_at else None,
        }
        for r in resumes
    ]


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Validates and analyzes an uploaded PDF/DOCX resume for the authenticated user.
    Handles empty files, unsupported types, oversized files, corrupted PDFs,
    renamed .txt->.pdf files, OCR unavailability, and zero-skill resumes gracefully.
    """
    filename = (file.filename or "").strip()
    if not filename:
        raise HTTPException(status_code=400, detail="Please select a file before uploading.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext or 'unknown'}'. Please upload a PDF (.pdf) or Word (.docx) file.",
        )

    # Read up to MAX_UPLOAD_SIZE_BYTES + 1 to avoid buffering huge files blindly
    file_bytes = await file.read(MAX_UPLOAD_SIZE_BYTES + 1)
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="The uploaded file is empty (0 bytes).")
    if len(file_bytes) > MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File is too large. Maximum allowed size is {MAX_UPLOAD_SIZE_MB} MB.",
        )

    try:
        resume = save_and_analyze_resume(
            db=db,
            user_id=current_user.id,
            filename=filename,
            file_bytes=file_bytes,
            save_file_to_disk=True,
        )
    except ResumeParsingError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    analysis = serialize_resume_analysis(resume)
    return {
        "message": "Resume analyzed successfully.",
        "resume_id": resume.id,
        "filename": resume.filename,
        "resume_score": resume.resume_score,
        "warnings": analysis["warnings"],
        "data": analysis,
    }


@router.get("/samples/list")
def list_sample_resumes():
    """Lists synthetic sample resumes included in data/sample_resumes/ for quick demos."""
    if not SAMPLE_RESUMES_DIR.exists():
        return []
    items: List[dict] = []
    for f in sorted(SAMPLE_RESUMES_DIR.iterdir()):
        if f.is_file() and f.suffix.lower() in ALLOWED_EXTENSIONS:
            label = f.stem.replace("sample_", "").replace("_", " ").title()
            items.append({
                "filename": f.name,
                "label": label,
                "format": f.suffix.lstrip(".").upper(),
                "size_kb": round(f.stat().st_size / 1024, 1),
            })
    return items


@router.post("/samples/{filename}/analyze", status_code=status.HTTP_201_CREATED)
def analyze_sample_resume(
    filename: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyzes one of the built-in synthetic sample resumes under the logged-in user's account."""
    safe_name = Path(filename).name
    target = SAMPLE_RESUMES_DIR / safe_name
    if not target.exists() or target.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=404, detail="Sample resume file not found.")

    try:
        resume = save_and_analyze_resume(
            db=db,
            user_id=current_user.id,
            filename=safe_name,
            file_bytes=target.read_bytes(),
            save_file_to_disk=False,
        )
    except ResumeParsingError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    analysis = serialize_resume_analysis(resume)
    return {
        "message": f"Sample resume '{safe_name}' analyzed successfully.",
        "resume_id": resume.id,
        "filename": resume.filename,
        "resume_score": resume.resume_score,
        "warnings": analysis["warnings"],
        "data": analysis,
    }


@router.get("/{resume_id}")
def get_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns basic metadata and extracted text for a resume owned by the current user."""
    resume = get_owned_resume_or_403(resume_id, current_user, db)
    return {
        "id": resume.id,
        "user_id": resume.user_id,
        "filename": resume.filename,
        "candidate_name": resume.candidate_name,
        "candidate_email": resume.candidate_email,
        "candidate_phone": resume.candidate_phone,
        "candidate_location": resume.candidate_location,
        "resume_score": resume.resume_score,
        "extracted_text": resume.extracted_text,
        "uploaded_at": resume.uploaded_at.isoformat() if resume.uploaded_at else None,
    }


@router.get("/{resume_id}/analysis")
def get_resume_analysis(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns full structured NLP analysis for a resume owned by the current user."""
    resume = get_owned_resume_or_403(resume_id, current_user, db)
    return serialize_resume_analysis(resume)


@router.delete("/{resume_id}")
def delete_resume(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Deletes a resume owned by the current user."""
    resume = get_owned_resume_or_403(resume_id, current_user, db)
    if resume.stored_path:
        p = Path(resume.stored_path)
        if p.exists():
            try:
                p.unlink()
            except OSError:
                pass
    db.delete(resume)
    db.commit()
    return {"message": "Resume deleted successfully."}
