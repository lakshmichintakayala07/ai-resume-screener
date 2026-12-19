"""
Sample Data Generation and Database Seeding Script.
- Loads 32 sample/demo jobs from data/jobs.csv (and keeps data/jobs.json synced).
- Loads 180+ technical skills from data/skills.csv.
- Generates 11 synthetic sample resumes (.pdf and .docx) in data/sample_resumes/,
  including a realistic B.Tech AI fresher resume (`sample_btech_ai_fresher_ananya.pdf`).
- Idempotently populates SQLite/PostgreSQL tables: users, skills, jobs, resumes, resume_skills, job_matches.
"""

import csv
import json
from pathlib import Path
from typing import Any, Dict, List

import docx
try:
    import pymupdf
except ImportError:  # pragma: no cover
    import fitz as pymupdf

from backend.app.config import (
    JOBS_CSV_PATH,
    JOBS_JSON_PATH,
    SAMPLE_RESUMES_DIR,
    SKILLS_CSV_PATH,
)
from backend.app.database.connection import Base, SessionLocal, engine
from backend.app.database.models import Job, Resume, Skill, User
from backend.app.nlp.skill_dictionary import SKILL_CATEGORIES, load_skills_from_csv
from backend.app.services.resume_service import (
    compute_and_store_job_matches,
    save_and_analyze_resume,
)
from backend.app.utils.auth_utils import hash_password

SAMPLE_PROFILES: List[Dict[str, str]] = [
    {
        "filename": "sample_btech_ai_fresher_ananya.pdf",
        "text": """Ananya Verma
Email: ananya.verma.ai@example.com | Phone: +91 98765 43210 | Location: Bangalore, India
LinkedIn: linkedin.com/in/ananya-verma-ai | GitHub: github.com/ananya-verma-ai

CAREER OBJECTIVE
Final-year B.Tech Artificial Intelligence and Machine Learning student passionate about building practical NLP, machine learning, and data-driven web applications. Seeking an entry-level AI/ML Engineer or Internship role.

EDUCATION
B.Tech in Artificial Intelligence and Machine Learning
BMS College of Engineering, Bangalore | 2022 - 2026 | CGPA: 8.7/10

TECHNICAL SKILLS
Programming: Python, Java, C++, SQL, JavaScript
AI / ML: Machine Learning, Deep Learning, Scikit-Learn, TensorFlow, PyTorch, XGBoost, Feature Engineering
NLP: NLP, NLTK, spaCy, TF-IDF, Cosine Similarity, Hugging Face, Transformers
Data Science: Pandas, NumPy, Matplotlib, Seaborn, Statistics, Data Analysis
Databases & Web: SQLite, PostgreSQL, FastAPI, HTML, CSS, Git, GitHub

INTERNSHIP
AI & Machine Learning Intern | Kaveri Analytics Labs [Sample Demo] | Jan 2026 - Jun 2026
- Built a text preprocessing and TF-IDF document matching pipeline using Python, NLTK, and Scikit-Learn, improving search relevance by 22%.
- Developed FastAPI REST endpoints to serve classification predictions and documented APIs using Swagger/OpenAPI.
- Performed exploratory data analysis and cleaned 45,000+ customer feedback records using Pandas and SQL.

PROJECTS
AI Resume Screening & Job Recommendation System
- Engineered an end-to-end web app to parse PDF/DOCX resumes, extract categorized technical skills, and rank jobs using TF-IDF Cosine Similarity and skill overlap.
- Technologies: Python, FastAPI, Scikit-Learn, PyMuPDF, SQLite, HTML, CSS, JavaScript

Smart Traffic Sign Classifier
- Trained a CNN image classifier using TensorFlow and OpenCV on 39,000 traffic sign images achieving 95.4% test accuracy.
- Technologies: Python, TensorFlow, Keras, OpenCV, NumPy

Campus Placement Predictor
- Created an XGBoost and Scikit-Learn classification dashboard analyzing academic metrics and internship impact.
- Technologies: Python, XGBoost, Pandas, Streamlit, Matplotlib

CERTIFICATIONS
- Machine Learning Specialization - DeepLearning.AI / Coursera (2025)
- Python for Data Science - NPTEL Elite Certificate (2024)
- Generative AI Fundamentals - Google Cloud Skills Boost (2025)
""",
    },
    {
        "filename": "sample_ai_engineer.pdf",
        "text": """Alex Mercer
Email: alex.mercer@example.com | Phone: +91 98450 11223 | Location: Bangalore, India
LinkedIn: linkedin.com/in/alex-mercer-ai | GitHub: github.com/alex-mercer-ai

PROFESSIONAL SUMMARY
Artificial Intelligence Engineer with 2 years of experience developing machine learning models, deep neural networks, and scalable FastAPI backend services.

EDUCATION
B.Tech in Computer Science and Engineering (Specialization in Artificial Intelligence)
PES University, Bangalore | 2020 - 2024 | CGPA: 8.9/10

TECHNICAL SKILLS
Programming: Python, Java, C++, JavaScript
AI / ML: Machine Learning, Deep Learning, Scikit-Learn, TensorFlow, PyTorch, Keras, Neural Networks
NLP & Vision: NLP, spaCy, NLTK, Transformers, OpenCV, CNN
Cloud & DevOps: Docker, AWS, Git, GitHub, Linux
Data & Web: SQL, PostgreSQL, Pandas, NumPy, FastAPI, REST API

EXPERIENCE
AI Engineer | Apex AI Systems [Sample Demo] | Jul 2024 - Present
- Designed deep neural network architectures using PyTorch and TensorFlow for document classification.
- Built async FastAPI REST endpoints for real-time inference and containerized services with Docker on AWS.
- Reduced model inference latency by 35% through batching and feature optimization.

PROJECTS
AI Document Understanding Engine
- Built an NLP parser with transformer embeddings and FastAPI deployment serving 1,000+ daily requests.
- Technologies: Python, PyTorch, Transformers, FastAPI, Docker, PostgreSQL

Deep Learning Image Classifier
- Developed a CNN image classifier achieving 94% validation accuracy on a custom industrial dataset.
- Technologies: Python, PyTorch, OpenCV, NumPy

CERTIFICATIONS
- Machine Learning Specialization - DeepLearning.AI
- TensorFlow Developer Certificate - Google
""",
    },
    {
        "filename": "sample_ml_engineer.docx",
        "text": """Priya Sharma
Email: priya.sharma@example.com | Phone: +91 97654 22334 | Location: Hyderabad, India
LinkedIn: linkedin.com/in/priya-sharma-ml | GitHub: github.com/priya-sharma-ml

SUMMARY
Machine Learning Engineer focused on predictive modeling, hyperparameter optimization, MLOps, and reliable data pipelines.

EDUCATION
B.Tech in Artificial Intelligence and Data Science
National Institute of Technology, Warangal | 2020 - 2024 | CGPA: 8.6/10

TECHNICAL SKILLS
ML: Machine Learning, Scikit-Learn, XGBoost, LightGBM, Random Forest, SVM, Decision Trees, Gradient Boosting, Feature Engineering, Hyperparameter Tuning
Data Science: Python, SQL, Pandas, NumPy, SciPy, Matplotlib, Seaborn, Statistics
DevOps & Cloud: Docker, Git, Linux, MLOps, MLflow, AWS

EXPERIENCE
Machine Learning Engineer | NeuralMetrics Labs [Sample Demo] | Jun 2024 - Present
- Built tabular classification and regression pipelines using XGBoost and Scikit-Learn on 500k+ rows.
- Tracked experiments and model versions with MLflow and deployed Docker containers to AWS.

PROJECTS
Predictive Customer Churn Analytics
- Developed churn prediction pipeline using XGBoost achieving 0.89 AUC-ROC score.
- Technologies: Python, Pandas, XGBoost, Scikit-Learn, Matplotlib

Automated Data Quality Validator
- Engineered reusable outlier detection and schema validation scripts in Python and SQL.
- Technologies: Python, SQL, Pandas, Pytest

CERTIFICATIONS
- AWS Certified Machine Learning - Specialty
- Python for Data Science and AI - IBM
""",
    },
    {
        "filename": "sample_data_scientist.pdf",
        "text": """David Chen
Email: david.chen@example.com | Phone: +91 98200 33445 | Location: Mumbai, India
LinkedIn: linkedin.com/in/david-chen-ds | GitHub: github.com/david-chen-ds

SUMMARY
Data Scientist with strong grounding in statistics, SQL analytics, data visualization, and predictive modeling.

EDUCATION
M.Sc in Data Science and Statistics
University of Mumbai | 2022 - 2024 | GPA: 8.8/10

TECHNICAL SKILLS
Analytics: SQL, Python, R, Pandas, NumPy, Statistics, Probability, Data Analysis, Exploratory Data Analysis, Time Series, A/B Testing
Visualization: Power BI, Tableau, Matplotlib, Seaborn, Excel, Plotly
ML & Databases: Scikit-Learn, PostgreSQL, MySQL, SQLite, Git

EXPERIENCE
Data Scientist | DataPulse Analytics [Sample Demo] | Jul 2024 - Dec 2025
- Authored complex SQL queries with window functions to track retention and revenue KPIs.
- Designed A/B tests and interactive Power BI dashboards for leadership reviews.

PROJECTS
Retail Sales Forecasting Model
- Applied time-series forecasting models to predict quarterly store demand with 8.2% MAPE.
- Technologies: Python, Pandas, Statsmodels, Power BI

Customer Segmentation Engine
- Implemented K-Means clustering and PCA visualization to define five buyer personas.
- Technologies: Python, Scikit-Learn, Matplotlib, SQL

CERTIFICATIONS
- Google Data Analytics Professional Certificate
- Microsoft Certified: Power BI Data Analyst Associate
""",
    },
    {
        "filename": "sample_python_dev.docx",
        "text": """Sarah Jenkins
Email: sarah.j@example.com | Phone: +91 99100 44556 | Location: Chennai, India
LinkedIn: linkedin.com/in/sarah-jenkins-dev | GitHub: github.com/sarah-jenkins-dev

SUMMARY
Backend Software Developer specializing in Python microservices, FastAPI REST APIs, PostgreSQL, and Docker deployments.

EDUCATION
B.Tech in Computer Science and Engineering
Anna University, Chennai | 2020 - 2024 | CGPA: 8.4/10

TECHNICAL SKILLS
Languages & Web: Python, FastAPI, Flask, Django, REST API, HTML, CSS, JavaScript
Databases: PostgreSQL, SQLite, MySQL, Redis, SQLAlchemy
DevOps & Cloud: Docker, Git, Linux, CI/CD, AWS, Pytest

EXPERIENCE
Python Backend Developer | PyCloud Systems [Sample Demo] | May 2024 - Present
- Built async REST APIs using FastAPI, Pydantic validation, and JWT authentication.
- Managed PostgreSQL schemas via SQLAlchemy ORM and automated pytest checks in GitHub Actions.

PROJECTS
Authentication & Rate-Limiting Microservice
- Built token-based authentication and Redis sliding-window rate limiter.
- Technologies: Python, FastAPI, PostgreSQL, Redis, Docker

Automated Job Queue Processor
- Implemented background task processing with retry queues and structured logging.
- Technologies: Python, Flask, SQLite, Docker

CERTIFICATIONS
- Certified Associate in Python Programming (PCAP)
- Docker Essentials Developer Certificate
""",
    },
    {
        "filename": "sample_nlp_engineer.pdf",
        "text": """Rohan Gupta
Email: rohan.gupta@example.com | Phone: +91 98111 55667 | Location: Bangalore, India
LinkedIn: linkedin.com/in/rohan-gupta-nlp | GitHub: github.com/rohan-gupta-nlp

SUMMARY
NLP Engineer specializing in Transformers, BERT fine-tuning, Named Entity Recognition, RAG pipelines, and LLMs.

EDUCATION
B.Tech in Computer Science (Artificial Intelligence)
IIIT Bangalore | 2020 - 2024 | CGPA: 9.0/10

TECHNICAL SKILLS
NLP & AI: NLP, spaCy, NLTK, Transformers, BERT, Hugging Face, LLM, LangChain, RAG, TF-IDF, Tokenization, Named Entity Recognition, Sentiment Analysis
Deep Learning: PyTorch, TensorFlow, Scikit-Learn
Backend & Data: Python, FastAPI, Docker, SQL, Vector Databases, ChromaDB, FAISS, Git

EXPERIENCE
NLP Engineer | LingoAI Technologies [Sample Demo] | Jun 2024 - Present
- Fine-tuned BERT models for multi-class intent and NER extraction achieving 91% F1-score.
- Built RAG document QA pipelines with LangChain, ChromaDB, and FastAPI.

PROJECTS
Multilingual Sentiment Classifier
- Fine-tuned transformer models across English and Hindi product reviews.
- Technologies: Python, PyTorch, Hugging Face, Transformers, FastAPI

Automated Resume Skill Extractor
- Created spaCy and regex-based NLP extraction pipeline covering 180+ technical skills.
- Technologies: Python, spaCy, NLTK, Scikit-Learn

CERTIFICATIONS
- Natural Language Processing Specialization - DeepLearning.AI
""",
    },
    {
        "filename": "sample_cv_engineer.pdf",
        "text": """Elena Rostova
Email: elena.rostova@example.com | Phone: +91 97400 66778 | Location: Pune, India
LinkedIn: linkedin.com/in/elena-rostova-cv | GitHub: github.com/elena-rostova-cv

SUMMARY
Computer Vision Engineer focused on real-time object detection, OpenCV pipelines, CNN architectures, and YOLOv8 deployment.

EDUCATION
B.Tech in Computer Engineering
Pune Institute of Computer Technology | 2020 - 2024 | CGPA: 8.5/10

TECHNICAL SKILLS
Computer Vision: Computer Vision, OpenCV, CNN, Convolutional Neural Networks, YOLO, YOLOv8, Object Detection, Image Processing, Image Segmentation, OCR, Tesseract
Core & DL: Python, C++, PyTorch, TensorFlow, NumPy, Matplotlib, CUDA, Docker, Git, Linux

EXPERIENCE
Computer Vision Engineer | Visionary Robotics [Sample Demo] | Jul 2024 - Present
- Trained YOLOv8 object detection models for automated quality inspection on edge cameras.
- Built OpenCV preprocessing pipelines for skew correction and OCR enhancement.

PROJECTS
Real-Time Helmet & Safety Detection
- Deployed YOLOv8 detector running at 45 FPS with OpenCV annotation and alerts.
- Technologies: Python, OpenCV, YOLOv8, PyTorch, Docker

OCR Invoice Scanner
- Combined OpenCV thresholding with Tesseract OCR to digitize scanned receipts.
- Technologies: Python, OpenCV, Tesseract, OCR

CERTIFICATIONS
- Deep Learning for Computer Vision - Coursera
""",
    },
    {
        "filename": "sample_fullstack_dev.docx",
        "text": """Michael Chang
Email: michael.chang@example.com | Phone: +91 99800 77889 | Location: Bangalore, India
LinkedIn: linkedin.com/in/michael-chang-fs | GitHub: github.com/michael-chang-fs

SUMMARY
Full Stack Developer experienced with React, JavaScript, TypeScript, Tailwind CSS, Python, FastAPI, and PostgreSQL.

EDUCATION
B.Tech in Information Technology
Manipal Institute of Technology | 2020 - 2024 | CGPA: 8.3/10

TECHNICAL SKILLS
Frontend: JavaScript, TypeScript, React, HTML, HTML5, CSS, CSS3, Tailwind CSS, Bootstrap
Backend: Python, FastAPI, Node.js, REST API, SQL, PostgreSQL, SQLite
Tools: Git, GitHub, Docker, AWS, JSON

EXPERIENCE
Full Stack Developer | OmniStack Cloud [Sample Demo] | Jun 2024 - Present
- Built responsive React dashboards styled with Tailwind CSS consuming FastAPI endpoints.
- Implemented JWT authentication, role-based guards, and PostgreSQL migrations.

PROJECTS
SaaS Analytics Portal
- Full-stack platform featuring user auth, interactive Chart.js visuals, and dark mode UI.
- Technologies: React, JavaScript, Tailwind CSS, FastAPI, Python, PostgreSQL

Task Tracker Web App
- Built Kanban task board with REST API backend and Docker Compose setup.
- Technologies: React, Node.js, SQL, Docker

CERTIFICATIONS
- Meta Front-End Developer Professional Certificate
""",
    },
    {
        "filename": "sample_data_analyst.pdf",
        "text": """Samantha Reed
Email: samantha.reed@example.com | Phone: +91 98333 88990 | Location: Remote
LinkedIn: linkedin.com/in/samantha-reed-da | GitHub: github.com/samantha-reed-da

SUMMARY
Detail-oriented Data Analyst skilled in SQL querying, Power BI and Tableau dashboards, Excel modeling, and Python analytics.

EDUCATION
B.Sc in Data Analytics
Christ University, Bangalore | 2021 - 2024 | GPA: 8.6/10

TECHNICAL SKILLS
Analytics & DB: SQL, PostgreSQL, Excel, Data Analysis, Data Cleaning, Exploratory Data Analysis, Statistics
Visualization: Power BI, Tableau, Data Visualization, Matplotlib, Seaborn
Programming: Python, Pandas, NumPy, Git

EXPERIENCE
Data Analyst | InsightTech Solutions [Sample Demo] | Jun 2024 - Dec 2025
- Built weekly automated SQL and Power BI KPI dashboards for operations teams.
- Audited and cleaned 200k+ CRM records improving reporting accuracy.

PROJECTS
Executive Revenue Dashboard
- Connected 5 normalized SQL tables to an interactive Power BI revenue tracker.
- Technologies: SQL, Power BI, PostgreSQL, Excel

Survey Sentiment Report
- Analyzed 10,000 customer survey rows in Python Pandas and visualized top issues.
- Technologies: Python, Pandas, Matplotlib, Seaborn

CERTIFICATIONS
- Google Data Analytics Certificate
""",
    },
    {
        "filename": "sample_ai_intern.pdf",
        "text": """Aryan Patel
Email: aryan.patel@example.com | Phone: +91 98250 99001 | Location: Bangalore, India
LinkedIn: linkedin.com/in/aryan-patel-ai | GitHub: github.com/aryan-patel-ai

OBJECTIVE
Third-year B.Tech Artificial Intelligence student seeking an AI / ML Summer Internship.

EDUCATION
B.Tech in Artificial Intelligence and Machine Learning
VIT Vellore | 2023 - 2027 | CGPA: 8.5/10

TECHNICAL SKILLS
Programming: Python, C++, Java, Data Structures, Algorithms
AI / ML: Machine Learning, Scikit-Learn, Pandas, NumPy, Matplotlib, Neural Networks
Web & Tools: HTML, CSS, FastAPI, SQL, Git, GitHub

PROJECTS
Handwritten Digit Recognizer
- Trained a CNN neural network in PyTorch achieving 98.1% accuracy on MNIST.
- Technologies: Python, PyTorch, NumPy, Matplotlib

Movie Recommendation Prototype
- Implemented TF-IDF cosine similarity recommender across 5,000 movie plots.
- Technologies: Python, Scikit-Learn, Pandas, FastAPI

CERTIFICATIONS
- Python for Data Science - NPTEL
""",
    },
    {
        "filename": "sample_backend_dev.docx",
        "text": """Jason Vance
Email: jason.vance@example.com | Phone: +91 98711 00112 | Location: Noida, India
LinkedIn: linkedin.com/in/jason-vance-be | GitHub: github.com/jason-vance-be

SUMMARY
Backend Software Developer skilled in Python, Java, REST API design, PostgreSQL, Redis, and Docker containerization.

EDUCATION
B.Tech in Computer Science and Engineering
Delhi Technological University | 2020 - 2024 | CGPA: 8.2/10

TECHNICAL SKILLS
Languages: Python, Java, C++, SQL
Frameworks & DB: FastAPI, Flask, PostgreSQL, Redis, SQLite, SQLAlchemy, REST API
DevOps: Docker, Git, Linux, CI/CD, Bash, Pytest

EXPERIENCE
Backend Developer | ServerScale Systems [Sample Demo] | Jul 2024 - Present
- Built REST API endpoints with Redis caching reducing average latency by 40%.
- Wrote automated pytest suites achieving 88% unit test coverage.

PROJECTS
Distributed Rate Limiter API
- Implemented token-bucket rate limiter microservice using Redis and FastAPI.
- Technologies: Python, FastAPI, Redis, Docker

API Gateway Simulator
- Built request routing and health-check proxy with structured logging.
- Technologies: Python, Docker, Linux, CI/CD

CERTIFICATIONS
- Oracle Certified Associate, Java SE Programmer
""",
    },
]


def load_jobs_from_csv(csv_path: Path = JOBS_CSV_PATH) -> List[Dict[str, Any]]:
    """Loads job listings from data/jobs.csv."""
    jobs: List[Dict[str, Any]] = []
    if not csv_path.exists():
        return jobs

    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            req = [s.strip() for s in (row.get("required_skills") or "").split("|") if s.strip()]
            pref = [s.strip() for s in (row.get("preferred_skills") or "").split("|") if s.strip()]
            jobs.append({
                "id": int(row["id"]),
                "title": row["title"].strip(),
                "company": row["company"].strip(),
                "location": row["location"].strip(),
                "employment_type": row.get("employment_type", "Full-time").strip(),
                "experience_years": float(row.get("experience_years") or 0.0),
                "education": row.get("education", "").strip(),
                "description": row.get("description", "").strip(),
                "responsibilities": row.get("responsibilities", "").strip(),
                "required_skills": req,
                "preferred_skills": pref,
                "salary": row.get("salary", "Sample / Negotiable").strip(),
                "application_url": row.get("application_url", "https://example.com/demo-apply").strip(),
            })
    return jobs


def sync_jobs_json(jobs: List[Dict[str, Any]]) -> None:
    """Keeps data/jobs.json synced with data/jobs.csv."""
    JOBS_JSON_PATH.write_text(json.dumps(jobs, indent=2, ensure_ascii=False), encoding="utf-8")


def generate_pdf_resume(filepath: Path, text: str) -> None:
    """Creates a clean, multi-line text-extractable PDF using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)  # A4
    margin_x, margin_y = 42, 42
    rect = pymupdf.Rect(margin_x, margin_y, 595 - margin_x, 842 - margin_y)
    rc = page.insert_textbox(rect, text.strip(), fontsize=9.2, fontname="helv", lineheight=1.28)
    # If text overflows one page, add a second page automatically
    if rc < 0:
        lines = text.strip().splitlines()
        mid = len(lines) // 2
        doc.close()
        doc = pymupdf.open()
        for chunk in ("\n".join(lines[:mid]), "\n".join(lines[mid:])):
            p = doc.new_page(width=595, height=842)
            p.insert_textbox(rect, chunk, fontsize=9.2, fontname="helv", lineheight=1.28)
    doc.save(str(filepath))
    doc.close()


def generate_docx_resume(filepath: Path, text: str) -> None:
    """Creates a clean text-extractable DOCX using python-docx."""
    document = docx.Document()
    for line in text.strip().splitlines():
        if line.strip():
            document.add_paragraph(line.strip())
    document.save(str(filepath))


def generate_sample_resume_files() -> List[Path]:
    """Generates all synthetic sample resume PDF/DOCX files on disk."""
    SAMPLE_RESUMES_DIR.mkdir(parents=True, exist_ok=True)
    created: List[Path] = []
    for prof in SAMPLE_PROFILES:
        target = SAMPLE_RESUMES_DIR / prof["filename"]
        if prof["filename"].endswith(".pdf"):
            generate_pdf_resume(target, prof["text"])
        else:
            generate_docx_resume(target, prof["text"])
        created.append(target)
    return created


def seed_database_and_resumes(force_regenerate_files: bool = False) -> None:
    """Initializes schema and idempotently seeds skills, jobs, demo user, and sample resumes."""
    Base.metadata.create_all(bind=engine)
    load_skills_from_csv()

    # Generate sample resume files if missing (or forced)
    if force_regenerate_files or not all(
        (SAMPLE_RESUMES_DIR / p["filename"]).exists() for p in SAMPLE_PROFILES
    ):
        generate_sample_resume_files()

    jobs_data = load_jobs_from_csv()
    if jobs_data:
        sync_jobs_json(jobs_data)

    db = SessionLocal()
    try:
        # 1. Seed skills table from data/skills.csv
        for cat, skill_list in SKILL_CATEGORIES.items():
            for sk in skill_list:
                if not db.query(Skill).filter(Skill.name == sk).first():
                    db.add(Skill(name=sk, category=cat))
        db.commit()

        # 2. Seed jobs table from data/jobs.csv
        for j in jobs_data:
            existing_job = db.query(Job).filter(Job.id == j["id"]).first()
            if not existing_job:
                db.add(Job(**j))
            else:
                for field, val in j.items():
                    if field != "id":
                        setattr(existing_job, field, val)
        db.commit()

        # 3. Seed demo user account for quick classroom/viva demonstration
        demo_email = "demo@example.com"
        demo_user = db.query(User).filter(User.email == demo_email).first()
        if not demo_user:
            demo_user = User(
                name="Demo Student",
                email=demo_email,
                hashed_password=hash_password("DemoPass@123"),
            )
            db.add(demo_user)
            db.commit()
            db.refresh(demo_user)

        # 4. Seed one demo fresher resume (plus resume_skills & job_matches) if demo user has none
        if db.query(Resume).filter(Resume.user_id == demo_user.id).count() == 0:
            fresher_file = SAMPLE_RESUMES_DIR / "sample_btech_ai_fresher_ananya.pdf"
            if fresher_file.exists():
                seeded = save_and_analyze_resume(
                    db=db,
                    user_id=demo_user.id,
                    filename=fresher_file.name,
                    file_bytes=fresher_file.read_bytes(),
                    save_file_to_disk=False,
                )
                compute_and_store_job_matches(db, seeded)

        print(
            f"[Seed] Skills: {db.query(Skill).count()} | "
            f"Jobs: {db.query(Job).count()} | "
            f"Sample Files: {len(SAMPLE_PROFILES)} | "
            f"Demo Resumes: {db.query(Resume).filter(Resume.user_id == demo_user.id).count()}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    seed_database_and_resumes(force_regenerate_files=True)
