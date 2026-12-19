"""Unit tests for TF-IDF similarity, resume scoring, and multi-factor job ranking."""

from backend.app.ml.matcher import (
    compute_corpus_tfidf_similarities,
    compute_tfidf_similarity,
    rank_recommended_jobs,
)
from backend.app.ml.scorer import calculate_resume_score


def test_tfidf_similarity_is_real_and_ordered():
    resume = "Python developer experienced in Machine Learning, Scikit-Learn, PyTorch, and FastAPI."
    ml_job = "AI Engineer needing Python, Machine Learning, PyTorch, Scikit-Learn, and FastAPI."
    accounting_job = "Chartered accountant handling payroll, auditing, taxation, and bookkeeping."
    sim_ml = compute_tfidf_similarity(resume, ml_job)
    sim_acc = compute_tfidf_similarity(resume, accounting_job)
    assert sim_ml > 0.25
    assert sim_ml > sim_acc
    assert sim_acc == 0.0


def test_resume_scoring_and_disclaimer_label():
    parsed = {
        "flat_skills": [
            "Python", "Machine Learning", "PyTorch", "FastAPI", "Docker", "SQL",
            "Pandas", "Scikit-Learn", "NLTK", "OpenCV", "Git", "NumPy",
        ],
        "years_of_experience": 1.0,
        "experience": [{"role": "AI Intern", "company": "Demo", "duration": "1 yr"}],
        "projects": [
            {"name": "P1", "technologies": "Python, FastAPI", "description": "Built a complete end-to-end NLP API service."},
            {"name": "P2", "technologies": "PyTorch", "description": "Trained a CNN classifier achieving 95% accuracy."},
        ],
        "education": [{"degree": "B.Tech", "institution": "College", "graduation_year": "2026", "specialization": "AI"}],
        "certifications": ["ML Specialization", "NPTEL Python"],
        "candidate_info": {
            "name": "Test User",
            "email": "test@example.com",
            "phone": "+91 98765 43210",
            "location": "Bangalore",
            "linkedin": "https://linkedin.com/in/test",
            "github": "https://github.com/test",
        },
    }
    res = calculate_resume_score(parsed)
    assert 80.0 <= res["overall_score"] <= 100.0
    assert "not an industry-standard ats score" in res["score_label"].lower()
    assert set(res["breakdown"].keys()) == {
        "skills", "education", "experience", "projects", "certifications", "completeness"
    }


def test_job_matching_is_deterministic_and_ranks_relevant_first():
    resume_data = {
        "raw_text": "Python Machine Learning Scikit-Learn SQL Pandas FastAPI NLP TF-IDF",
        "flat_skills": ["Python", "Machine Learning", "Scikit-Learn", "SQL", "Pandas", "FastAPI", "NLP", "TF-IDF"],
        "years_of_experience": 0.5,
        "education": [{"degree": "B.Tech", "specialization": "Artificial Intelligence"}],
    }
    jobs = [
        {
            "id": 1,
            "title": "Junior AI Engineer",
            "company": "Demo A",
            "location": "Bangalore",
            "employment_type": "Full-time",
            "experience_years": 0.0,
            "education": "B.Tech in AI",
            "description": "Build NLP and ML FastAPI web apps using Python, Scikit-Learn, TF-IDF, and SQL.",
            "responsibilities": "",
            "required_skills": ["Python", "Machine Learning", "NLP", "Scikit-Learn", "FastAPI", "SQL"],
            "preferred_skills": ["Docker", "React"],
        },
        {
            "id": 2,
            "title": "React Frontend Engineer",
            "company": "Demo B",
            "location": "Remote",
            "employment_type": "Full-time",
            "experience_years": 3.0,
            "education": "B.Tech in CS",
            "description": "Build UI components in React, TypeScript, CSS, Tailwind, HTML, and Redux.",
            "responsibilities": "",
            "required_skills": ["JavaScript", "React", "HTML", "CSS", "Tailwind CSS"],
            "preferred_skills": ["TypeScript"],
        },
    ]

    run1 = rank_recommended_jobs(resume_data, jobs)
    run2 = rank_recommended_jobs(resume_data, jobs)
    assert run1 == run2  # strictly deterministic, never random
    assert run1[0]["job_title"] == "Junior AI Engineer"
    assert run1[0]["match_percentage"] > run1[1]["match_percentage"]
    assert "Docker" in run1[0]["missing_skills"]
    assert any(g["skill"] == "Docker" for g in run1[0]["skill_gap_recommendations"])
    assert len(compute_corpus_tfidf_similarities(resume_data["raw_text"], jobs)) == 2
