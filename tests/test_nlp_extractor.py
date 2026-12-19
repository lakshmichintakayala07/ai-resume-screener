"""Unit tests for NLP text cleaning, data/skills.csv loading, and section-aware extraction."""

from backend.app.nlp.extractor import extract_full_resume_data, extract_skills
from backend.app.nlp.skill_dictionary import ALL_SKILLS, SKILL_CATEGORIES
from backend.app.nlp.text_cleaner import (
    clean_text,
    extract_email,
    extract_github,
    extract_linkedin,
    extract_phone,
    preprocess_for_tfidf,
)


def test_text_cleaning_and_tfidf_tokens():
    raw = "  Experienced in C++, Scikit-Learn,\t\nNode.js & CI/CD!  "
    cleaned = clean_text(raw)
    assert "\t" not in cleaned and "\n" not in cleaned
    tokens = preprocess_for_tfidf(raw)
    assert "c++" in tokens
    assert "scikit-learn" in tokens
    assert "node.js" in tokens
    assert "ci/cd" in tokens


def test_contact_extraction():
    sample = (
        "Ananya Verma | ananya.verma.ai@example.com | +91 98765 43210 | "
        "linkedin.com/in/ananya-verma-ai | github.com/ananya-verma-ai"
    )
    assert extract_email(sample) == "ananya.verma.ai@example.com"
    assert "98765" in extract_phone(sample)
    assert extract_linkedin(sample) == "https://linkedin.com/in/ananya-verma-ai"
    assert extract_github(sample) == "https://github.com/ananya-verma-ai"


def test_skills_csv_has_100_plus_skills_and_required_categories():
    assert len(ALL_SKILLS) >= 100
    for expected in [
        "Programming", "AI", "ML", "Deep Learning", "NLP",
        "Computer Vision", "Data Science", "Databases", "Cloud", "DevOps", "Web Development",
    ]:
        assert expected in SKILL_CATEGORIES, f"Missing category: {expected}"


def test_skill_extraction_avoids_false_positives():
    text = "I want to go to school and work in R&D on a c/o project. Skills: Python, Machine Learning, FastAPI, Docker."
    res = extract_skills(text)
    assert "Python" in res["flat_skills"]
    assert "Machine Learning" in res["flat_skills"]
    assert "FastAPI" in res["flat_skills"]
    assert "Docker" in res["flat_skills"]
    assert "C" not in res["flat_skills"]
    assert "R" not in res["flat_skills"]
    assert "Go" not in res["flat_skills"]


def test_fresher_btech_ai_resume_extraction_accuracy():
    sample_text = """Ananya Verma
Email: ananya.verma.ai@example.com | Phone: +91 98765 43210 | Location: Bangalore, India
LinkedIn: linkedin.com/in/ananya-verma-ai | GitHub: github.com/ananya-verma-ai

EDUCATION
B.Tech in Artificial Intelligence and Machine Learning
BMS College of Engineering, Bangalore | 2022 - 2026 | CGPA: 8.7/10

TECHNICAL SKILLS
Programming: Python, Java, C++, SQL
AI / ML: Machine Learning, Scikit-Learn, TensorFlow, PyTorch
NLP: NLP, NLTK, spaCy, TF-IDF

INTERNSHIP
AI & Machine Learning Intern | Kaveri Analytics Labs | Jan 2026 - Jun 2026
- Built TF-IDF document matching pipelines using Python and Scikit-Learn.

PROJECTS
AI Resume Screening System
- Built end-to-end web app with FastAPI and Scikit-Learn.
- Technologies: Python, FastAPI, Scikit-Learn, SQLite

CERTIFICATIONS
- Machine Learning Specialization - DeepLearning.AI (2025)
"""
    data = extract_full_resume_data(sample_text)
    assert data["candidate_info"]["name"] == "Ananya Verma"
    assert data["candidate_info"]["email"] == "ananya.verma.ai@example.com"
    assert "98765" in data["candidate_info"]["phone"]
    assert "Bangalore" in data["candidate_info"]["location"]
    assert data["education"][0]["degree"] == "B.Tech"
    assert "BMS College of Engineering" in data["education"][0]["institution"]
    assert data["education"][0]["graduation_year"] == "2026"
    assert "Artificial Intelligence" in data["education"][0]["specialization"]
    # Internship duration (Jan 2026 - Jun 2026 = 6 months = 0.5 yrs), NOT 4 yrs from education 2022-2026!
    assert data["years_of_experience"] == 0.5
    assert "Kaveri Analytics Labs" in data["experience"][0]["company"]
    assert len(data["projects"]) == 1
    assert len(data["certifications"]) == 1
    assert "Python" in data["flat_skills"]
    assert "C++" in data["flat_skills"]
    assert "spaCy" in data["flat_skills"]


def test_sparse_resume_with_no_skills_returns_honest_empty_fields_and_warning():
    text = """John Plain
Some general notes about hobbies like reading books, hiking, playing chess, and cooking."""
    data = extract_full_resume_data(text)
    assert data["skill_count"] == 0
    assert data["candidate_info"]["email"] == ""
    assert data["candidate_info"]["phone"] == ""
    assert data["education"] == []
    assert data["projects"] == []
    assert data["certifications"] == []
    assert any("No technical skills" in w for w in data["warnings"])
