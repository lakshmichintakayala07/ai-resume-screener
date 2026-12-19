"""
Job Recommendations & Skill Gap API Routes.
Protected by JWT authentication + strict resume ownership check.
Persists calculated match scores to the `job_matches` database table.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.database.models import User
from backend.app.routes.resume import get_owned_resume_or_403
from backend.app.services.resume_service import compute_and_store_job_matches
from backend.app.utils.auth_utils import get_current_user

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations"])


@router.get("/{resume_id}")
def get_job_recommendations(
    resume_id: int,
    top_n: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Ranks jobs for the user's resume using TF-IDF Cosine Similarity + Skill Overlap
    + Experience Match + Education Match. Saves matches in `job_matches`.
    """
    resume = get_owned_resume_or_403(resume_id, current_user, db)
    ranked_results = compute_and_store_job_matches(db, resume)
    if not ranked_results:
        raise HTTPException(status_code=404, detail="No job listings available to match against.")

    top_recs = ranked_results[:top_n]

    # Aggregate unique skills across top 5 recommended jobs for the Skill Gap summary
    candidate_skills = (resume.parsed_json or {}).get("flat_skills", [])
    missing_freq: dict[str, int] = {}
    tip_map: dict[str, dict] = {}
    for rec in top_recs[:5]:
        for item in rec.get("skill_gap_recommendations", []):
            sk = item["skill"]
            missing_freq[sk] = missing_freq.get(sk, 0) + 1
            if sk not in tip_map:
                tip_map[sk] = item

    prioritized_gaps = [
        {"skill": sk, "needed_in_top_jobs": cnt, **tip_map[sk]}
        for sk, cnt in sorted(missing_freq.items(), key=lambda x: (-x[1], x[0]))
    ]

    return {
        "resume_id": resume.id,
        "candidate_name": resume.candidate_name or "Candidate",
        "total_jobs_evaluated": len(ranked_results),
        "top_recommended_role": top_recs[0]["job_title"],
        "top_match_percentage": top_recs[0]["match_percentage"],
        "note": "Match scores are computed using TF-IDF Cosine Similarity and multi-factor matching against sample/demo job listings.",
        "skill_gap_overview": {
            "you_have": candidate_skills,
            "you_need": [g["skill"] for g in prioritized_gaps[:10]],
            "recommended_learning": prioritized_gaps[:8],
        },
        "recommendations": top_recs,
    }
