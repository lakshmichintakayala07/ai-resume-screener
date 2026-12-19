"""Pydantic Schemas for Resume Operations."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class CandidateInfoSchema(BaseModel):
    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    linkedin: str = ""
    github: str = ""


class EducationSchema(BaseModel):
    degree: str = ""
    institution: str = ""
    graduation_year: str = ""
    specialization: str = ""
    grade: str = ""


class ExperienceSchema(BaseModel):
    role: str = ""
    company: str = ""
    duration: str = ""
    responsibilities: str = ""


class ProjectSchema(BaseModel):
    name: str = ""
    technologies: str = ""
    description: str = ""


class ResumeListItem(BaseModel):
    id: int
    filename: str
    candidate_name: Optional[str] = None
    resume_score: float
    uploaded_at: Optional[str] = None


class ResumeAnalysisResponse(BaseModel):
    resume_id: int
    filename: str
    candidate_info: CandidateInfoSchema
    education: List[EducationSchema]
    skills_by_category: Dict[str, List[str]]
    flat_skills: List[str]
    skill_count: int
    years_of_experience: float
    experience: List[ExperienceSchema]
    projects: List[ProjectSchema]
    certifications: List[str]
    resume_score: float
    score_label: str
    score_breakdown: Dict[str, Any]
    recommendations: List[str]
    warnings: List[str] = []
