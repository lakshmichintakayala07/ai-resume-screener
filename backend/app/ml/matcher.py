"""
Job Matching & Recommendation Engine.
Uses real NLP + ML calculations (NO random or hard-coded scores):
  1. Text preprocessing (stopword filtering, tech-token preservation)
  2. TF-IDF Vectorization across the full resume + job description corpus
  3. Cosine Similarity (45% weight)
  4. Weighted Skill Overlap — 80% required skills + 20% preferred skills (35% weight)
  5. Experience Match (10% weight)
  6. Education Match (10% weight)

Architecture note:
  `compute_corpus_tfidf_similarities()` is isolated so a Transformer embedding
  model (e.g., sentence-transformers/all-MiniLM-L6-v2) can be plugged in later
  with zero changes to the ranking formula or API layer.
"""

import re
from typing import Any, Dict, List

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.app.nlp.skill_dictionary import get_canonical_skill_name
from backend.app.nlp.text_cleaner import preprocess_for_tfidf

SKILL_LEARNING_RECOMMENDATIONS: Dict[str, str] = {
    "docker": "Learn Docker fundamentals, containerization, images, containers, Dockerfiles, and Docker Compose.",
    "kubernetes": "Study Kubernetes architecture, pods, deployments, services, and container orchestration basics.",
    "aws": "Explore core AWS services: IAM, EC2, S3, Lambda, and SageMaker for deploying ML models.",
    "gcp": "Learn Google Cloud fundamentals including BigQuery, Cloud Run, and Vertex AI.",
    "azure": "Learn Microsoft Azure basics, Blob Storage, Azure Functions, and Azure Machine Learning.",
    "pytorch": "Practice PyTorch tensors, autograd, nn.Module, DataLoaders, and GPU training loops.",
    "tensorflow": "Learn TensorFlow 2.x, Keras functional API, callbacks, and SavedModel/TFLite deployment.",
    "transformers": "Study Hugging Face Transformers, tokenization, attention mechanisms, and fine-tuning BERT/T5.",
    "bert": "Learn BERT pretraining/fine-tuning workflows for classification and NER using Hugging Face.",
    "hugging face": "Practice loading pretrained models, datasets, and pipelines from the Hugging Face Hub.",
    "llm": "Understand LLM fundamentals, prompt engineering, RAG architectures, and evaluation.",
    "langchain": "Build RAG and agent apps using LangChain chains, prompt templates, and vector stores.",
    "rag": "Learn Retrieval-Augmented Generation: document chunking, embeddings, vector search, and grounding.",
    "vector databases": "Explore ChromaDB or FAISS for storing embeddings and performing semantic similarity search.",
    "chromadb": "Learn ChromaDB collections, metadata filtering, and embedding-based semantic retrieval.",
    "opencv": "Master OpenCV image filtering, edge detection, contour analysis, and video frame processing.",
    "yolo": "Practice dataset labeling, training YOLOv8 custom detectors, and evaluating mAP.",
    "object detection": "Study anchor-based and anchor-free detectors, bounding box regression, IoU, and NMS.",
    "image processing": "Learn resizing, color spaces, thresholding, morphological operations, and augmentation.",
    "cnn": "Study convolution layers, pooling, batch normalization, ResNet skip connections, and transfer learning.",
    "sql": "Practice JOINs, GROUP BY, CTEs, subqueries, window functions, and query indexing.",
    "postgresql": "Learn PostgreSQL schemas, constraints, indexes, transactions, and SQLAlchemy integration.",
    "redis": "Understand in-memory caching, TTL keys, pub/sub queues, and rate-limiting patterns.",
    "fastapi": "Master FastAPI routing, Pydantic validation, dependency injection, JWT auth, and OpenAPI docs.",
    "flask": "Learn Flask blueprints, REST APIs, request validation, and Jinja templates.",
    "react": "Study React components, props, hooks (useState, useEffect), routing, and API fetching.",
    "typescript": "Learn static typing, interfaces, generics, and type-safe React/Node development.",
    "tailwind css": "Practice utility-first responsive layout, flexbox/grid classes, and dark-mode styling.",
    "power bi": "Learn Power Query data cleaning, star-schema data modeling, DAX measures, and report design.",
    "tableau": "Practice calculated fields, level-of-detail expressions, and interactive dashboard storytelling.",
    "excel": "Master pivot tables, XLOOKUP, conditional formulas, charts, and basic data cleaning.",
    "pyspark": "Learn Spark DataFrames, transformations vs actions, lazy evaluation, and distributed ETL.",
    "apache spark": "Study Spark architecture, partitioning, caching, and batch data processing pipelines.",
    "xgboost": "Practice gradient boosting, regularization, early stopping, and hyperparameter tuning with XGBoost.",
    "scikit-learn": "Master Pipelines, ColumnTransformer, cross-validation, GridSearchCV, and evaluation metrics.",
    "spacy": "Learn spaCy pipelines, tokenization, POS tagging, dependency parsing, and custom NER.",
    "nltk": "Practice tokenization, stopword removal, stemming, lemmatization, and corpus processing.",
    "mlops": "Explore experiment tracking (MLflow), data versioning (DVC), model registries, and CI/CD for ML.",
    "mlflow": "Learn MLflow tracking for logging parameters, metrics, artifacts, and registering models.",
    "ci/cd": "Build automated test and deploy pipelines using GitHub Actions and Docker builds.",
    "linux": "Learn shell navigation, file permissions, processes, systemd basics, and SSH.",
    "terraform": "Study Infrastructure as Code (IaC) fundamentals, providers, state, and reusable modules.",
    "cuda": "Understand GPU parallel computing concepts and running PyTorch/CUDA accelerated workloads.",
    "git": "Master branching, rebasing, pull requests, conflict resolution, and clean commit history.",
    "rest api": "Learn HTTP methods, status codes, RESTful resource design, pagination, and API error handling.",
    "statistics": "Review probability distributions, hypothesis testing, p-values, confidence intervals, and A/B tests.",
    "scipy": "Practice statistical tests, optimization routines, and scientific computing with SciPy.",
    "r": "Learn R data frames, dplyr, ggplot2, and statistical modeling workflows.",
}


def get_skill_learning_tip(skill_name: str) -> str:
    """Returns a targeted learning recommendation for a missing skill."""
    key = skill_name.strip().lower()
    if key in SKILL_LEARNING_RECOMMENDATIONS:
        return SKILL_LEARNING_RECOMMENDATIONS[key]
    canonical = get_canonical_skill_name(skill_name)
    return (
        f"Study {canonical} core concepts from official documentation, "
        f"build a small hands-on mini-project using {canonical}, and add it to your GitHub portfolio."
    )


def _job_text(job: Dict[str, Any]) -> str:
    return " ".join([
        str(job.get("title", "")),
        str(job.get("description", "")),
        str(job.get("responsibilities", "")),
        " ".join(job.get("required_skills", []) or []),
        " ".join(job.get("preferred_skills", []) or []),
    ])


def compute_tfidf_similarity(resume_text: str, job_text: str) -> float:
    """Pairwise TF-IDF Cosine Similarity between a resume and a single job (0.0 to 1.0)."""
    clean_resume = preprocess_for_tfidf(resume_text)
    clean_job = preprocess_for_tfidf(job_text)
    if not clean_resume or not clean_job:
        return 0.0
    try:
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            token_pattern=r"(?u)\b[a-zA-Z0-9][a-zA-Z0-9+#./-]*\b",
            sublinear_tf=True,
        )
        matrix = vectorizer.fit_transform([clean_resume, clean_job])
        return float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    except ValueError:
        return 0.0


def compute_corpus_tfidf_similarities(resume_text: str, jobs_list: List[Dict[str, Any]]) -> List[float]:
    """
    Computes TF-IDF Cosine Similarity of one resume against ALL jobs simultaneously
    so IDF weights reflect real rarity across the job dataset.
    """
    if not jobs_list:
        return []

    clean_resume = preprocess_for_tfidf(resume_text)
    clean_jobs = [preprocess_for_tfidf(_job_text(j)) for j in jobs_list]
    if not clean_resume:
        return [0.0] * len(jobs_list)

    try:
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            token_pattern=r"(?u)\b[a-zA-Z0-9][a-zA-Z0-9+#./-]*\b",
            sublinear_tf=True,
            min_df=1,
        )
        corpus = [clean_resume] + clean_jobs
        matrix = vectorizer.fit_transform(corpus)
        sims = cosine_similarity(matrix[0:1], matrix[1:])[0]
        return [float(s) for s in sims]
    except ValueError:
        return [0.0] * len(jobs_list)


def _education_match_score(resume_education: List[Dict[str, Any]], job_education: str) -> float:
    """Evaluates how well the candidate's degree matches the job's education requirement."""
    if not resume_education:
        return 25.0

    deg_text = " ".join(
        f"{e.get('degree', '')} {e.get('specialization', '')}" for e in resume_education
    ).lower()
    req_text = (job_education or "").lower()

    if not req_text:
        return 85.0

    has_masters = any(k in deg_text for k in ("m.tech", "m.e.", "m.sc", "m.s.", "mca", "ph.d", "master"))
    has_bachelors = any(k in deg_text for k in ("b.tech", "b.e.", "b.sc", "b.s.", "bca", "bachelor"))
    relevant_field = any(k in deg_text for k in ("computer", "ai", "artificial", "machine learning", "data", "it", "information", "software", "math", "stat", "robot"))

    accepts_bachelors = any(k in req_text for k in ("b.tech", "b.e", "b.sc", "bachelor", "bca"))
    requires_masters_only = (
        any(k in req_text for k in ("m.tech", "m.sc", "master")) and not accepts_bachelors
    )

    if requires_masters_only:
        if has_masters:
            return 100.0
        if has_bachelors and relevant_field:
            return 85.0
        return 60.0

    if has_masters or (has_bachelors and relevant_field):
        return 100.0
    if has_bachelors:
        return 80.0
    return 50.0


def match_resume_to_job(
    resume_data: Dict[str, Any],
    job_data: Dict[str, Any],
    precomputed_similarity: float | None = None,
) -> Dict[str, Any]:
    """
    Calculates a deterministic multi-factor match score (0-100):
      Final = 45% Text Similarity + 35% Skill Match + 10% Experience Match + 10% Education Match
    """
    resume_text = resume_data.get("raw_text", "")
    similarity = (
        precomputed_similarity
        if precomputed_similarity is not None
        else compute_tfidf_similarity(resume_text, _job_text(job_data))
    )
    text_similarity_score = max(0.0, min(100.0, similarity * 100.0))

    # Candidate & job skill normalization
    candidate_skills = {s.strip().lower() for s in (resume_data.get("flat_skills") or []) if s.strip()}
    required_raw = [s.strip().lower() for s in (job_data.get("required_skills") or []) if s.strip()]
    preferred_raw = [s.strip().lower() for s in (job_data.get("preferred_skills") or []) if s.strip()]
    # Keep preferred unique from required
    preferred_unique = [s for s in preferred_raw if s not in required_raw]

    req_matching = [s for s in required_raw if s in candidate_skills]
    req_missing = [s for s in required_raw if s not in candidate_skills]
    pref_matching = [s for s in preferred_unique if s in candidate_skills]
    pref_missing = [s for s in preferred_unique if s not in candidate_skills]

    if required_raw and preferred_unique:
        req_ratio = len(req_matching) / len(required_raw)
        pref_ratio = len(pref_matching) / len(preferred_unique)
        skill_match_score = (0.80 * req_ratio + 0.20 * pref_ratio) * 100.0
    elif required_raw:
        skill_match_score = (len(req_matching) / len(required_raw)) * 100.0
    else:
        skill_match_score = 0.0

    # Experience match (10%)
    cand_exp = float(resume_data.get("years_of_experience", 0.0) or 0.0)
    req_exp = float(job_data.get("experience_years", 0.0) or 0.0)
    if req_exp <= 0.0:
        exp_score = 100.0
    elif cand_exp >= req_exp:
        exp_score = 100.0
    elif cand_exp > 0:
        exp_score = max(20.0, (cand_exp / req_exp) * 100.0)
    else:
        # Fresher applying to experienced role: partial credit for 1 yr roles, lower for 3+ yr
        exp_score = max(10.0, 55.0 - (req_exp * 15.0))

    # Education match (10%)
    edu_score = _education_match_score(
        resume_data.get("education") or [],
        job_data.get("education", ""),
    )

    final_score = round(
        (text_similarity_score * 0.45)
        + (skill_match_score * 0.35)
        + (exp_score * 0.10)
        + (edu_score * 0.10),
        1,
    )
    final_score = max(0.0, min(100.0, final_score))

    all_matching = [get_canonical_skill_name(s) for s in req_matching + pref_matching]
    # Required missing skills come first so learners prioritize high-impact gaps
    all_missing = [get_canonical_skill_name(s) for s in req_missing + pref_missing]

    skill_gap_recommendations = [
        {
            "skill": get_canonical_skill_name(s),
            "priority": "Required" if s in req_missing else "Preferred",
            "recommendation": get_skill_learning_tip(s),
        }
        for s in (req_missing + pref_missing)
    ]

    return {
        "job_id": job_data.get("id"),
        "job_title": job_data.get("title"),
        "company": job_data.get("company"),
        "location": job_data.get("location"),
        "employment_type": job_data.get("employment_type", "Full-time"),
        "experience_years": req_exp,
        "education": job_data.get("education", ""),
        "description": job_data.get("description", ""),
        "responsibilities": job_data.get("responsibilities", ""),
        "required_skills": [get_canonical_skill_name(s) for s in required_raw],
        "preferred_skills": [get_canonical_skill_name(s) for s in preferred_unique],
        "salary": job_data.get("salary", "Sample / Negotiable"),
        "application_url": job_data.get("application_url", "https://example.com/demo-apply"),
        "match_percentage": final_score,
        "matching_skills": all_matching,
        "missing_skills": all_missing,
        "skill_gap_recommendations": skill_gap_recommendations,
        "score_details": {
            "raw_cosine_similarity": round(similarity, 4),
            "text_similarity": round(text_similarity_score, 1),
            "skill_match": round(skill_match_score, 1),
            "experience_match": round(exp_score, 1),
            "education_match": round(edu_score, 1),
        },
    }


def rank_recommended_jobs(resume_data: Dict[str, Any], jobs_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Scores every job using corpus-wide TF-IDF + multi-factor formula and ranks descending."""
    if not jobs_list:
        return []
    sims = compute_corpus_tfidf_similarities(resume_data.get("raw_text", ""), jobs_list)
    results = [
        match_resume_to_job(resume_data, job, precomputed_similarity=sim)
        for job, sim in zip(jobs_list, sims)
    ]
    results.sort(key=lambda x: (x["match_percentage"], x["score_details"]["skill_match"]), reverse=True)
    return results
