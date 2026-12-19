"""
Categorized Skill Dictionary loader.
Loads 180+ technical skills across 11 domains from data/skills.csv so skills are
easy to maintain without changing Python code.
"""

import csv
from typing import Dict, List, Set

from backend.app.config import SKILLS_CSV_PATH

SKILL_CATEGORIES: Dict[str, List[str]] = {}
ALL_SKILLS: Set[str] = set()
SKILL_TO_CATEGORY: Dict[str, str] = {}
CANONICAL_SKILL_NAMES: Dict[str, str] = {}


def load_skills_from_csv() -> None:
    """Loads skill definitions from data/skills.csv into in-memory lookup maps."""
    SKILL_CATEGORIES.clear()
    ALL_SKILLS.clear()
    SKILL_TO_CATEGORY.clear()
    CANONICAL_SKILL_NAMES.clear()

    if not SKILLS_CSV_PATH.exists():
        # Minimal safety fallback if CSV is accidentally removed
        fallback = [
            ("python", "Python", "Programming"),
            ("machine learning", "Machine Learning", "ML"),
            ("nlp", "NLP", "NLP"),
            ("sql", "SQL", "Databases"),
        ]
        for raw, canonical, category in fallback:
            SKILL_CATEGORIES.setdefault(category, []).append(raw)
            ALL_SKILLS.add(raw)
            SKILL_TO_CATEGORY[raw] = category
            CANONICAL_SKILL_NAMES[raw] = canonical
        return

    with SKILLS_CSV_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw = (row.get("name") or "").strip().lower()
            canonical = (row.get("canonical_name") or raw.title()).strip()
            category = (row.get("category") or "Other").strip()
            if not raw:
                continue
            SKILL_CATEGORIES.setdefault(category, [])
            if raw not in ALL_SKILLS:
                SKILL_CATEGORIES[category].append(raw)
                ALL_SKILLS.add(raw)
                SKILL_TO_CATEGORY[raw] = category
                CANONICAL_SKILL_NAMES[raw] = canonical


load_skills_from_csv()


def get_canonical_skill_name(skill_text: str) -> str:
    """Returns standardized display casing for a skill name."""
    key = skill_text.strip().lower()
    return CANONICAL_SKILL_NAMES.get(key, skill_text.strip().title())


def get_skill_category(skill_text: str) -> str:
    """Returns the category for a skill name."""
    key = skill_text.strip().lower()
    return SKILL_TO_CATEGORY.get(key, "Other")


def get_skills_by_category_display() -> Dict[str, List[str]]:
    """Returns all dictionary skills grouped by category using canonical display names."""
    return {
        cat: [get_canonical_skill_name(s) for s in skills]
        for cat, skills in SKILL_CATEGORIES.items()
    }
