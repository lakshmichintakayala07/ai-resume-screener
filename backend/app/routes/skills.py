"""
Skills API Routes.
Provides GET /api/skills and GET /api/skills/{category} backed by SQLite (seeded from data/skills.csv).
"""

from collections import defaultdict
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.connection import get_db
from backend.app.database.models import Skill
from backend.app.nlp.skill_dictionary import get_canonical_skill_name

router = APIRouter(prefix="/api/skills", tags=["Skills"])


@router.get("")
def get_all_skills(db: Session = Depends(get_db)):
    """Returns all technical skills grouped by category."""
    rows = db.query(Skill).order_by(Skill.category.asc(), Skill.name.asc()).all()
    grouped = defaultdict(list)
    items = []
    for row in rows:
        display = get_canonical_skill_name(row.name)
        grouped[row.category].append(display)
        items.append({"id": row.id, "name": display, "raw_name": row.name, "category": row.category})

    return {
        "total": len(rows),
        "categories": list(grouped.keys()),
        "skills_by_category": dict(grouped),
        "skills": items,
    }


@router.get("/{category}")
def get_skills_by_category(category: str, db: Session = Depends(get_db)):
    """Returns skills matching a specific category (case-insensitive)."""
    rows = db.query(Skill).filter(Skill.category.ilike(category.strip())).order_by(Skill.name.asc()).all()
    if not rows:
        raise HTTPException(status_code=404, detail=f"No skills found for category '{category}'.")
    return {
        "category": rows[0].category,
        "count": len(rows),
        "skills": [
            {"id": r.id, "name": get_canonical_skill_name(r.name), "raw_name": r.name}
            for r in rows
        ],
    }
