"""
Dashboard Analytics API Routes.
Protected by JWT authentication + strict resume ownership check.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.database.models import User
from backend.app.routes.resume import get_owned_resume_or_403
from backend.app.services.resume_service import compute_and_store_job_matches
from backend.app.utils.auth_utils import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats/{resume_id}")
def get_dashboard_stats(
    resume_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Computes real metrics and Chart.js datasets for the user's resume dashboard."""
    resume = get_owned_resume_or_403(resume_id, current_user, db)
    parsed = resume.parsed_json or {}

    skills_by_cat = parsed.get("skills_by_category", {})
    skills_distribution = {
        cat: len(items) for cat, items in skills_by_cat.items() if len(items) > 0
    }

    ranked = compute_and_store_job_matches(db, resume)
    top_5 = ranked[:5]

    missing_counts: dict[str, int] = {}
    for rec in top_5:
        for sk in rec.get("missing_skills", []):
            missing_counts[sk] = missing_counts.get(sk, 0) + 1
    top_missing = dict(sorted(missing_counts.items(), key=lambda x: (-x[1], x[0]))[:8])

    return {
        "resume_id": resume.id,
        "resume_score": resume.resume_score,
        "score_label": parsed.get(
            "score_label",
            "Application-Generated Resume Score (not an industry-standard ATS score)",
        ),
        "skills_count": parsed.get("skill_count", 0),
        "projects_count": len(parsed.get("projects", [])),
        "certifications_count": len(parsed.get("certifications", [])),
        "years_of_experience": parsed.get("years_of_experience", 0.0),
        "top_recommended_role": top_5[0]["job_title"] if top_5 else "No match yet",
        "top_match_percentage": top_5[0]["match_percentage"] if top_5 else 0.0,
        "skills_distribution": skills_distribution,
        "top_matching_jobs": top_5,
        "skill_gap_summary": {
            "top_missing_skills": top_missing,
            "you_have_count": parsed.get("skill_count", 0),
            "you_need_count": len(missing_counts),
            "recommendations": top_5[0]["skill_gap_recommendations"][:6] if top_5 else [],
        },
    }
