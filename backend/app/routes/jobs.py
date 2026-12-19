"""
Jobs API Routes.
Provides job listings, search/filtering, and job details (sample/demo dataset).
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.database.models import Job
from backend.app.schemas.job import JobResponse

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


@router.get("", response_model=List[JobResponse])
def get_all_jobs(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Retrieves sample/demo job listings."""
    return db.query(Job).order_by(Job.id.asc()).limit(limit).all()


@router.get("/search")
def search_jobs(
    q: Optional[str] = Query(None, description="Search keyword in title, company, description, or skills"),
    location: Optional[str] = Query(None, description="Filter by location"),
    skill: Optional[str] = Query(None, description="Filter by required/preferred skill"),
    employment_type: Optional[str] = Query(None, description="Filter by employment type"),
    max_experience: Optional[float] = Query(None, ge=0, description="Max required years of experience"),
    db: Session = Depends(get_db),
):
    """Searches and filters job descriptions across role, location, skill, type, and experience."""
    query = db.query(Job)

    if location and location.lower() != "all":
        query = query.filter(Job.location.ilike(f"%{location.strip()}%"))

    if employment_type and employment_type.lower() != "all":
        query = query.filter(Job.employment_type.ilike(f"%{employment_type.strip()}%"))

    if max_experience is not None:
        query = query.filter(Job.experience_years <= max_experience)

    jobs = query.order_by(Job.id.asc()).all()

    if q and q.strip():
        kw = q.strip().lower()
        jobs = [
            j for j in jobs
            if kw in (j.title or "").lower()
            or kw in (j.company or "").lower()
            or kw in (j.description or "").lower()
            or any(kw in s.lower() for s in (j.required_skills or []) + (j.preferred_skills or []))
        ]

    if skill and skill.strip() and skill.strip().lower() != "all":
        sk = skill.strip().lower()
        jobs = [
            j for j in jobs
            if any(sk in s.lower() for s in (j.required_skills or []) + (j.preferred_skills or []))
        ]

    return {
        "count": len(jobs),
        "note": "All jobs and companies shown are synthetic sample/demo data.",
        "jobs": [JobResponse.model_validate(j).model_dump() for j in jobs],
    }


@router.get("/{job_id}", response_model=JobResponse)
def get_job_by_id(job_id: int, db: Session = Depends(get_db)):
    """Retrieves a single job listing by ID."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    return job
