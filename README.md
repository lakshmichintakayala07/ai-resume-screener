# AI Resume Screening & Job Recommendation System

A complete, working **B.Tech Artificial Intelligence final-year project** that parses uploaded **PDF / DOCX** resumes, extracts candidate details and **180+ technical skills** using section-aware NLP, calculates an **application-generated resume score (0–100)**, ranks **32 sample/demo job roles** using **corpus-wide TF-IDF + Cosine Similarity**, identifies **skill gaps** with learning advice, and displays analytics with **Chart.js**.

> **Important Disclaimers**
> - **Resume Score**: The score (0–100) is an **application-generated heuristic estimate** for educational demonstration. It is **not** an industry-standard ATS score.
> - **Job Dataset**: All 32 jobs and company names (marked `[Sample Demo]`) and all 11 sample resumes are **synthetic demo data** created for testing and viva presentations — not real job postings or real people.

---

## Features

- **Authentication & Privacy**: Register, Login, Logout (server-side JWT revocation via `RevokedToken`), bcrypt password hashing, and strict per-user ownership (User A cannot open User B's resume, analysis, recommendations, or dashboard).
- **Resume Upload & Validation**: Drag-and-drop PDF/DOCX uploader with progress bar, file type/size/empty validation, magic-byte validation (catches `.txt` renamed to `.pdf` and corrupted files), and optional Tesseract OCR fallback with a clear notice when Tesseract is not installed.
- **Section-Aware NLP Extraction**: Extracts Name, Email, Phone, Location, LinkedIn, GitHub, Education (degree, college, specialization, graduation year, CGPA), Experience/Internships (company, role, duration, responsibilities, years), Projects (name, tech stack, description), Certifications, and **180+ skills across 11 categories** loaded from `data/skills.csv`. No fake fallback candidate info is invented when a field is missing.
- **Application-Generated Resume Score (0–100)**:
  - Skills: **30%**
  - Education: **15%**
  - Experience: **20%**
  - Projects: **20%**
  - Certifications: **10%**
  - Resume Completeness: **5%**
  - Includes personalized improvement tips.
- **Job Matching & Top 10 Recommendations**:
  - `Final Score = 45% Text Similarity (TF-IDF Cosine) + 35% Skill Match (80% required, 20% preferred) + 10% Experience Match + 10% Education Match`
  - Scores are deterministic and calculated from actual resume and job text — never random or hard-coded.
- **Skill Gap Analysis**: Shows **You Have**, **You Need**, and **Recommended Learning** prioritized across top matches.
- **Job Search & Filters**: Filter 32 sample jobs by keyword, location, required skill, employment type, and maximum experience.
- **Analytics Dashboard**: 6 KPI cards + 3 interactive Chart.js charts (Skills Distribution, Top 5 Job Matches, Skill Gap Chart).

---

## Technologies Used

| Layer | Technology |
| :--- | :--- |
| **Frontend** | HTML5, Tailwind CSS (CDN), Vanilla JavaScript (ES6), Chart.js, Font Awesome |
| **Backend** | Python 3.13, FastAPI, Uvicorn, Pydantic v2 |
| **AI / ML / NLP** | scikit-learn (TF-IDF Vectorizer + Cosine Similarity), NumPy, Pandas, custom section-aware NLP + `data/skills.csv` |
| **Document Parsing & OCR** | PyMuPDF (`pymupdf`), `python-docx`, optional Tesseract OCR (`pytesseract` + Pillow) |
| **Database** | SQLite via SQLAlchemy ORM (`users`, `resumes`, `skills`, `resume_skills`, `jobs`, `job_matches`, `revoked_tokens`) — switch to PostgreSQL by changing `DATABASE_URL` |
| **Security** | `bcrypt` password hashing, `PyJWT` tokens, environment-driven secrets via `.env` |
| **Testing** | `pytest` + FastAPI `TestClient` (`httpx`) |

### Why Plain HTML + Tailwind CSS + JavaScript Instead of React?
Node.js/npm was not installed on the development machine, so building the UI with **HTML5, Tailwind CSS, vanilla ES6 JavaScript, and Chart.js** allowed the entire project to run locally with **one Python command (`python run.py`)** and zero Node build step — making it much easier to share, deploy on Render, and demonstrate during a project viva. The FastAPI backend exposes clean JSON REST APIs, so a React frontend can be dropped in later with no backend changes.

---

## Installation & Setup (Windows)

Open **PowerShell** inside the project folder:

```powershell
# 1. Create a virtual environment
python -m venv venv

# 2. Activate the virtual environment
.\venv\Scripts\Activate.ps1

# (If PowerShell blocks script execution, run this once:)
# Set-ExecutionPolicy -Scope CurrentUser RemoteSigned

# 3. Upgrade pip and install exact pinned dependencies
python -m pip install --upgrade pip
pip install -r requirements.txt

# 4. Create your local environment file
copy .env.example .env

# 5. Generate a strong secret key and paste it into JWT_SECRET_KEY in .env
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Running the Application

```powershell
python run.py
```

The script automatically seeds `ai_resume_screener.db` from `data/jobs.csv` and `data/skills.csv`, generates the 11 sample resumes in `data/sample_resumes/` if missing, starts the FastAPI server at **http://127.0.0.1:8000**, and opens your browser.

**Demo login account** (seeded automatically on startup):
- Email: `demo@example.com`
- Password: `DemoPass@123`

*(You can also register your own account using the Register tab.)*

### Optional: Tesseract OCR (Only for Scanned/Image PDFs)
Text-based PDFs and DOCX files work without Tesseract. To enable OCR for scanned PDFs on Windows:
1. Install Tesseract OCR (UB Mannheim build).
2. Add it to `PATH` or set `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe` in `.env`.

If Tesseract is missing, the app prints a clear message and continues with normal text extraction.

### Running the Tests

```powershell
python -m pytest -v
```

---

## Datasets Included

- **`data/jobs.csv`** *(primary, synced to `data/jobs.json`)*: 32 synthetic sample/demo jobs with `id`, `title`, `company`, `location`, `employment_type`, `experience_years`, `education`, `required_skills`, `preferred_skills`, `description`, `responsibilities`, `salary`, and `application_url`.
- **`data/skills.csv`**: 180+ technical skills across 11 categories (`Programming`, `AI`, `ML`, `Deep Learning`, `NLP`, `Computer Vision`, `Data Science`, `Databases`, `Cloud`, `DevOps`, `Web Development`).
- **`data/sample_resumes/`**: 11 synthetic PDF/DOCX profiles including a realistic fresher B.Tech AI student resume (`sample_btech_ai_fresher_ananya.pdf`).

---

## REST API Endpoints

- **Auth**: `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`
- **Resume** *(requires Bearer token + ownership)*: `GET /api/resume`, `POST /api/resume/upload`, `GET /api/resume/{id}`, `GET /api/resume/{id}/analysis`, `DELETE /api/resume/{id}`
- **Sample Resumes**: `GET /api/resume/samples/list`, `POST /api/resume/samples/{filename}/analyze` *(auth)*
- **Jobs**: `GET /api/jobs`, `GET /api/jobs/search`, `GET /api/jobs/{id}`
- **Skills**: `GET /api/skills`, `GET /api/skills/{category}`
- **Recommendations & Dashboard** *(auth + ownership)*: `GET /api/recommendations/{resume_id}`, `GET /api/dashboard/stats/{resume_id}`
- **Health**: `GET /api/health`

Interactive API docs (Swagger UI): **http://127.0.0.1:8000/docs**

---

## AI / ML Methodology

1. **Text Preprocessing**: Lowercasing, whitespace/ASCII cleanup, stopword filtering, and tech-token-aware tokenization (keeps tokens like `c++`, `c#`, `scikit-learn`, `node.js`, `ci/cd`, `tf-idf`).
2. **Skill Extraction**: Matches against `data/skills.csv` using boundary-aware regex with case-sensitive checks for ambiguous short skills (`C`, `R`, `Go`) to avoid false positives.
3. **TF-IDF Vectorization**: Fits `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)` across `[resume_text, *all_job_texts]` so rare domain skills carry higher IDF weight.
4. **Cosine Similarity**: Computes directional similarity between the resume vector and every job vector (`0.0` to `1.0`).
5. **Hybrid Match Formula**:
   $$\text{Match Score} = 0.45 \times \text{Text Similarity} + 0.35 \times \text{Skill Match} + 0.10 \times \text{Experience Match} + 0.10 \times \text{Education Match}$$
   *(Skill Match weights required skills at 80% and preferred skills at 20%.)*
6. **Future Transformer Upgrade**: `compute_corpus_tfidf_similarities()` in `backend/app/ml/matcher.py` is cleanly isolated so semantic embeddings (e.g., `sentence-transformers/all-MiniLM-L6-v2`) can replace TF-IDF without changing API routes.

---

## Project Architecture

```text
project-root/
├── backend/app/
│   ├── main.py              # FastAPI app, lifespan seeding, exception handlers
│   ├── config.py            # Env-driven config & secret management
│   ├── database/            # SQLAlchemy engine & ORM models
│   ├── schemas/             # Pydantic request/response schemas
│   ├── routes/              # auth, resume, jobs, skills, recommendations, dashboard
│   ├── services/            # PDF, DOCX, OCR parsers & resume persistence service
│   ├── nlp/                 # skills.csv loader, text cleaner, section-aware extractor
│   ├── ml/                  # TF-IDF matcher & application-generated resume scorer
│   └── utils/               # bcrypt hashing, JWT auth, token revocation
├── frontend/
│   ├── templates/index.html # Responsive SPA UI
│   └── static/              # main.css, api.js, app.js
├── data/
│   ├── jobs.csv             # Primary 32 sample/demo jobs dataset
│   ├── jobs.json            # Synced JSON mirror
│   ├── skills.csv           # 180+ skills across 11 categories
│   ├── generate_sample_data.py
│   └── sample_resumes/      # 11 synthetic PDF/DOCX resumes
├── tests/                   # Automated pytest suites
├── uploads/                 # Stored user uploads (gitignored)
├── .env.example
├── .gitignore
├── Procfile
├── render.yaml
├── requirements.txt
└── run.py
```

---

## Deployment (GitHub + Render)

This project includes both `render.yaml` and `Procfile` for one-click deployment on [Render](https://render.com).

### 1. Push to GitHub
```powershell
git init
git add .
git commit -m "Initial commit: AI Resume Screening & Job Recommendation System"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo-name>.git
git push -u origin main
```
*(The `.gitignore` already excludes `.env`, `*.db`, `uploads/`, `__pycache__/`, and `venv/`.)*

### 2. Deploy on Render
1. Sign in to [Render](https://render.com) and click **New → Blueprint** (or **New → Web Service**).
2. Connect your GitHub repository.
   - **If using Blueprint**: Render detects `render.yaml` automatically, generates a secure `JWT_SECRET_KEY`, sets `APP_ENV=production`, installs `requirements.txt`, and starts Uvicorn.
   - **If using Web Service manually**:
     - Runtime: `Python 3`
     - Build Command: `pip install --upgrade pip && pip install -r requirements.txt`
     - Start Command: `uvicorn backend.app.main:app --host 0.0.0.0 --port $PORT`
     - Environment Variables: `APP_ENV=production`, `JWT_SECRET_KEY=<long random string>`, `CORS_ORIGINS=*`
3. Wait for build to finish and open the public `https://<your-app>.onrender.com` URL.
4. *(Optional for persistent database)*: On Render's free tier, SQLite resets when the container restarts. To persist user data, attach a Render PostgreSQL database and set `DATABASE_URL` to its connection string.

---

## Future Enhancements

- Semantic embeddings / LLM-based resume summarization (e.g., Sentence-Transformers, Mistral, or GPT APIs)
- Live job board API integrations
- Multilingual resume parsing
- Persistent PostgreSQL + cloud object storage (S3/R2) for uploads
- Personalized course links per skill gap
