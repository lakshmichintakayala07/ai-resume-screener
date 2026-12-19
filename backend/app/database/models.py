"""
SQLAlchemy ORM Database Schema.
Tables: users, resumes, skills, resume_skills, jobs, job_matches, revoked_tokens.
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from backend.app.database.connection import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(200), nullable=False)
    created_at = Column(DateTime(timezone=True), default=_utcnow)

    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")


class RevokedToken(Base):
    """Stores revoked JWT IDs (jti) so logout invalidates tokens server-side."""
    __tablename__ = "revoked_tokens"

    id = Column(Integer, primary_key=True, index=True)
    jti = Column(String(128), unique=True, index=True, nullable=False)
    revoked_at = Column(DateTime(timezone=True), default=_utcnow)


class Resume(Base):
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    stored_path = Column(String(500), nullable=True)
    extracted_text = Column(Text, nullable=False)
    candidate_name = Column(String(100), nullable=True)
    candidate_email = Column(String(120), nullable=True)
    candidate_phone = Column(String(50), nullable=True)
    candidate_location = Column(String(100), nullable=True)
    resume_score = Column(Float, default=0.0)
    parsed_json = Column(JSON, nullable=True)
    uploaded_at = Column(DateTime(timezone=True), default=_utcnow)

    user = relationship("User", back_populates="resumes")
    skill_links = relationship("ResumeSkill", back_populates="resume", cascade="all, delete-orphan")
    job_matches = relationship("JobMatch", back_populates="resume", cascade="all, delete-orphan")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    category = Column(String(100), index=True, nullable=False)

    resume_links = relationship("ResumeSkill", back_populates="skill", cascade="all, delete-orphan")


class ResumeSkill(Base):
    __tablename__ = "resume_skills"
    __table_args__ = (UniqueConstraint("resume_id", "skill_id", name="uq_resume_skill"),)

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    skill_id = Column(Integer, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True)

    resume = relationship("Resume", back_populates="skill_links")
    skill = relationship("Skill", back_populates="resume_links")


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), index=True, nullable=False)
    company = Column(String(150), nullable=False)
    location = Column(String(150), nullable=False)
    employment_type = Column(String(50), default="Full-time")
    experience_years = Column(Float, default=1.0)
    education = Column(String(200), default="B.Tech in CS / IT / AI or equivalent")
    description = Column(Text, nullable=False)
    responsibilities = Column(Text, nullable=True)
    required_skills = Column(JSON, nullable=False)
    preferred_skills = Column(JSON, nullable=True)
    salary = Column(String(100), default="Sample / Negotiable")
    application_url = Column(String(255), default="https://example.com/demo-apply")

    job_matches = relationship("JobMatch", back_populates="job", cascade="all, delete-orphan")


class JobMatch(Base):
    __tablename__ = "job_matches"
    __table_args__ = (UniqueConstraint("resume_id", "job_id", name="uq_resume_job_match"),)

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    match_score = Column(Float, nullable=False)
    matching_skills = Column(JSON, nullable=False)
    missing_skills = Column(JSON, nullable=False)
    score_details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=_utcnow)

    resume = relationship("Resume", back_populates="job_matches")
    job = relationship("Job", back_populates="job_matches")
