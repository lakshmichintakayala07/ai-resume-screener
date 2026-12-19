"""Database CRUD and CSV seeding integration tests."""

from backend.app.config import SAMPLE_RESUMES_DIR
from backend.app.database.models import Job, JobMatch, Resume, ResumeSkill, Skill, User
from backend.app.services.resume_service import (
    compute_and_store_job_matches,
    save_and_analyze_resume,
)
from backend.app.utils.auth_utils import hash_password
from data.generate_sample_data import load_jobs_from_csv


def test_csv_dataset_and_db_counts(db_session):
    csv_jobs = load_jobs_from_csv()
    assert len(csv_jobs) >= 30
    assert db_session.query(Job).count() >= 30
    assert db_session.query(Skill).count() >= 100
    assert db_session.query(User).filter(User.email == "demo@example.com").first() is not None


def test_resume_skills_and_job_matches_are_persisted(db_session):
    user = User(
        name="DB Test User",
        email="dbtest_user@example.com",
        hashed_password=hash_password("DbPass@123"),
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    sample = SAMPLE_RESUMES_DIR / "sample_btech_ai_fresher_ananya.pdf"
    resume = save_and_analyze_resume(
        db=db_session,
        user_id=user.id,
        filename=sample.name,
        file_bytes=sample.read_bytes(),
        save_file_to_disk=False,
    )
    assert resume.id is not None
    assert db_session.query(ResumeSkill).filter(ResumeSkill.resume_id == resume.id).count() >= 10

    ranked = compute_and_store_job_matches(db_session, resume)
    assert len(ranked) >= 30
    assert db_session.query(JobMatch).filter(JobMatch.resume_id == resume.id).count() == len(ranked)

    # Cleanup
    db_session.delete(user)
    db_session.commit()
    assert db_session.query(Resume).filter(Resume.id == resume.id).first() is None
