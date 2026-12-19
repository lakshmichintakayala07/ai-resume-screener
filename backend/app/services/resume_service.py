"""
Resume Persistence & Analysis Helper Service.
Handles parsing, NLP extraction, scoring, saving resume_skills rows,
and computing/persisting job_matches rows in SQLAlchemy.
"""

import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from backend.app.config import UPLOAD_DIR
from backend.app.database.models import Job, JobMatch, Resume, ResumeSkill, Skill
from backend.app.ml.matcher import rank_recommended_jobs
from backend.app.ml.scorer import calculate_resume_score
from backend.app.nlp.extractor import extract_full_resume_data
from backend.app.nlp.skill_dictionary import get_skill_category
from backend.app.services.docx_parser import extract_text_from_docx
from backend.app.services.pdf_parser import ResumeParsingError, extract_text_from_pdf


def parse_resume_bytes(filename: str, file_bytes: bytes) -> tuple[str, Optional[str]]:
    """Dispatches PDF or DOCX extraction based on file extension."""
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return extract_text_from_pdf(file_bytes)
    if lower.endswith(".docx"):
        return extract_text_from_docx(file_bytes)
    raise ResumeParsingError(
        "Unsupported file format. Please upload a PDF (.pdf) or Word document (.docx)."
    )


def save_and_analyze_resume(
    db: Session,
    user_id: int,
    filename: str,
    file_bytes: bytes,
    save_file_to_disk: bool = True,
) -> Resume:
    """
    Runs end-to-end resume ingestion:
    extract text -> NLP extraction -> score calculation -> save Resume & ResumeSkill rows.
    """
    extracted_text, ocr_warning = parse_resume_bytes(filename, file_bytes)

    stored_path_str: Optional[str] = None
    if save_file_to_disk:
        safe_ext = Path(filename).suffix.lower()
        unique_name = f"user_{user_id}_{uuid.uuid4().hex[:12]}{safe_ext}"
        dest = UPLOAD_DIR / unique_name
        dest.write_bytes(file_bytes)
        stored_path_str = str(dest)

    parsed_data = extract_full_resume_data(extracted_text, ocr_warning=ocr_warning)
    score_result = calculate_resume_score(parsed_data)

    parsed_data["resume_score"] = score_result["overall_score"]
    parsed_data["score_label"] = score_result["score_label"]
    parsed_data["score_breakdown"] = score_result["breakdown"]
    parsed_data["recommendations"] = score_result["recommendations"]

    info = parsed_data.get("candidate_info", {})
    resume = Resume(
        user_id=user_id,
        filename=Path(filename).name,
        stored_path=stored_path_str,
        extracted_text=extracted_text,
        candidate_name=info.get("name") or None,
        candidate_email=info.get("email") or None,
        candidate_phone=info.get("phone") or None,
        candidate_location=info.get("location") or None,
        resume_score=score_result["overall_score"],
        parsed_json=parsed_data,
    )
    db.add(resume)
    db.flush()  # obtain resume.id

    # Populate normalized resume_skills link table
    for skill_display in parsed_data.get("flat_skills", []):
        skill_key = skill_display.strip().lower()
        skill_row = db.query(Skill).filter(Skill.name == skill_key).first()
        if not skill_row:
            skill_row = Skill(name=skill_key, category=get_skill_category(skill_key))
            db.add(skill_row)
            db.flush()
        db.add(ResumeSkill(resume_id=resume.id, skill_id=skill_row.id))

    db.commit()
    db.refresh(resume)
    return resume


def job_model_to_dict(job: Job) -> Dict[str, Any]:
    return {
        "id": job.id,
        "title": job.title,
        "company": job.company,
        "location": job.location,
        "employment_type": job.employment_type,
        "experience_years": job.experience_years,
        "education": job.education,
        "description": job.description,
        "responsibilities": job.responsibilities or "",
        "required_skills": job.required_skills or [],
        "preferred_skills": job.preferred_skills or [],
        "salary": job.salary,
        "application_url": job.application_url,
    }


def compute_and_store_job_matches(db: Session, resume: Resume) -> List[Dict[str, Any]]:
    """Computes real match scores against every Job row and updates job_matches table."""
    parsed_resume = dict(resume.parsed_json or {})
    parsed_resume["raw_text"] = resume.extracted_text

    db_jobs = db.query(Job).order_by(Job.id.asc()).all()
    if not db_jobs:
        return []

    jobs_list = [job_model_to_dict(j) for j in db_jobs]
    ranked = rank_recommended_jobs(parsed_resume, jobs_list)

    # Refresh persisted job_matches rows for this resume
    db.query(JobMatch).filter(JobMatch.resume_id == resume.id).delete()
    for match in ranked:
        db.add(
            JobMatch(
                resume_id=resume.id,
                job_id=match["job_id"],
                match_score=match["match_percentage"],
                matching_skills=match["matching_skills"],
                missing_skills=match["missing_skills"],
                score_details=match["score_details"],
            )
        )
    db.commit()
    return ranked


def serialize_resume_analysis(resume: Resume) -> Dict[str, Any]:
    """Formats a stored Resume row into the API analysis response structure."""
    data = resume.parsed_json or {}
    return {
        "resume_id": resume.id,
        "filename": resume.filename,
        "uploaded_at": resume.uploaded_at.isoformat() if resume.uploaded_at else None,
        "candidate_info": data.get("candidate_info", {
            "name": "", "email": "", "phone": "", "location": "", "linkedin": "", "github": "",
        }),
        "education": data.get("education", []),
        "skills_by_category": data.get("skills_by_category", {}),
        "flat_skills": data.get("flat_skills", []),
        "skill_count": data.get("skill_count", 0),
        "years_of_experience": data.get("years_of_experience", 0.0),
        "experience": data.get("experience", []),
        "projects": data.get("projects", []),
        "certifications": data.get("certifications", []),
        "resume_score": resume.resume_score,
        "score_label": data.get(
            "score_label",
            "Application-Generated Resume Score (not an industry-standard ATS score)",
        ),
        "score_breakdown": data.get("score_breakdown", {}),
        "recommendations": data.get("recommendations", []),
        "warnings": data.get("warnings", []),
    }
