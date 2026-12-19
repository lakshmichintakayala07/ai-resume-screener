"""
Application-Generated Resume Scoring Engine.
IMPORTANT: This is an application-generated heuristic score (0-100), NOT an
industry-standard ATS score.

Weights:
  - Skills:              30%
  - Education:           15%
  - Experience:          20%
  - Projects:            20%
  - Certifications:      10%
  - Resume Completeness:  5%
"""

from typing import Any, Dict, List


def calculate_resume_score(parsed_data: Dict[str, Any]) -> Dict[str, Any]:
    """Calculates a transparent 0-100 application-generated resume score with advice."""
    flat_skills = parsed_data.get("flat_skills", [])
    skill_count = len(flat_skills)
    education = parsed_data.get("education", [])
    years_exp = float(parsed_data.get("years_of_experience", 0.0) or 0.0)
    exp_entries = parsed_data.get("experience", [])
    projects = parsed_data.get("projects", [])
    certs = parsed_data.get("certifications", [])
    info = parsed_data.get("candidate_info", {})

    # 1. Skills (30%) — full marks at 12+ detected technical skills
    skills_score = min(100.0, (skill_count / 12.0) * 100.0)

    # 2. Education (15%) — checks degree, institution, specialization, graduation year
    if education:
        first_edu = education[0]
        edu_parts = [
            bool(first_edu.get("degree")),
            bool(first_edu.get("institution")),
            bool(first_edu.get("graduation_year")),
            bool(first_edu.get("specialization")),
        ]
        edu_score = 40.0 + (sum(edu_parts) / len(edu_parts)) * 60.0
    else:
        edu_score = 0.0

    # 3. Experience (20%) — rewards internships and full-time roles fairly for freshers too
    if years_exp >= 2.0:
        exp_score = 100.0
    elif years_exp >= 1.0:
        exp_score = 85.0
    elif years_exp >= 0.4:
        exp_score = 72.0
    elif exp_entries:
        exp_score = 60.0
    else:
        exp_score = 20.0

    # 4. Projects (20%) — checks project count AND presence of descriptions/technologies
    if not projects:
        projects_score = 0.0
    else:
        base_proj = min(70.0, (len(projects) / 3.0) * 70.0)
        detailed = sum(
            1 for p in projects
            if p.get("description") and len(p["description"]) >= 25
        )
        with_tech = sum(1 for p in projects if p.get("technologies"))
        detail_bonus = (detailed / len(projects)) * 20.0
        tech_bonus = (with_tech / len(projects)) * 10.0
        projects_score = min(100.0, base_proj + detail_bonus + tech_bonus)

    # 5. Certifications (10%) — full marks at 2+ certifications
    if len(certs) >= 2:
        cert_score = 100.0
    elif len(certs) == 1:
        cert_score = 70.0
    else:
        cert_score = 0.0

    # 6. Resume Completeness (5%) — name, email, phone, location, LinkedIn, GitHub
    comp_checks = [
        bool(info.get("name")),
        bool(info.get("email")),
        bool(info.get("phone")),
        bool(info.get("location")),
        bool(info.get("linkedin")),
        bool(info.get("github")),
    ]
    completeness_score = (sum(comp_checks) / len(comp_checks)) * 100.0

    total_score = round(
        (skills_score * 0.30)
        + (edu_score * 0.15)
        + (exp_score * 0.20)
        + (projects_score * 0.20)
        + (cert_score * 0.10)
        + (completeness_score * 0.05),
        1,
    )

    recommendations: List[str] = []
    if skill_count == 0:
        recommendations.append(
            "Add a dedicated Technical Skills section listing programming languages, ML frameworks, databases, and tools."
        )
    elif skill_count < 8:
        recommendations.append(
            f"Add more relevant technical skills (currently {skill_count} detected; aim for 10-12+ across AI/ML, Data, Cloud, and Web)."
        )

    if not education:
        recommendations.append("Add your Education section with degree, college/university, specialization, and graduation year.")
    elif edu_score < 95:
        recommendations.append("Complete your Education entry with institution name, specialization, and graduation year.")

    if not exp_entries:
        recommendations.append(
            "Add internships, research assistantships, or open-source contributions with measurable achievements."
        )
    elif exp_score < 85:
        recommendations.append("Strengthen your experience/internship bullets with metrics (accuracy gains, latency, dataset size).")

    if not projects:
        recommendations.append("Add 2-3 technical projects including project title, tech stack, and measurable outcomes.")
    elif projects_score < 85:
        recommendations.append("Expand project descriptions with technologies used and quantifiable results.")

    if len(certs) < 2:
        recommendations.append(
            "Add relevant certifications (e.g., DeepLearning.AI, AWS Cloud Practitioner, Google Data Analytics, NPTEL)."
        )

    if not info.get("github"):
        recommendations.append("Add your GitHub profile URL to showcase project repositories.")
    if not info.get("linkedin"):
        recommendations.append("Add your LinkedIn profile URL for recruiter verification.")
    if not info.get("phone") or not info.get("email"):
        recommendations.append("Make sure both your email address and phone number are clearly visible at the top.")

    return {
        "overall_score": total_score,
        "score_label": "Application-Generated Resume Score (not an industry-standard ATS score)",
        "breakdown": {
            "skills": {"score": round(skills_score, 1), "weight": "30%"},
            "education": {"score": round(edu_score, 1), "weight": "15%"},
            "experience": {"score": round(exp_score, 1), "weight": "20%"},
            "projects": {"score": round(projects_score, 1), "weight": "20%"},
            "certifications": {"score": round(cert_score, 1), "weight": "10%"},
            "completeness": {"score": round(completeness_score, 1), "weight": "5%"},
        },
        "recommendations": recommendations,
    }
