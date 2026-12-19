"""Pydantic Schemas for Jobs, Skills, Recommendations, and Dashboard."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    company: str
    location: str
    employment_type: str
    experience_years: float
    education: str
    description: str
    responsibilities: Optional[str] = ""
    required_skills: List[str]
    preferred_skills: List[str]
    salary: str
    application_url: str


class SkillItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str


class SkillRecommendationItem(BaseModel):
    skill: str
    priority: str = "Required"
    recommendation: str


class JobMatchResponse(BaseModel):
    job_id: int
    job_title: str
    company: str
    location: str
    employment_type: str
    experience_years: float
    education: str
    description: str
    responsibilities: str
    required_skills: List[str]
    preferred_skills: List[str]
    salary: str
    application_url: str
    match_percentage: float
    matching_skills: List[str]
    missing_skills: List[str]
    skill_gap_recommendations: List[SkillRecommendationItem]
    score_details: Dict[str, float]


class RecommendationListResponse(BaseModel):
    resume_id: int
    candidate_name: Optional[str] = None
    total_jobs_evaluated: int
    top_recommended_role: str
    top_match_percentage: float
    note: str
    recommendations: List[JobMatchResponse]


class DashboardStatsResponse(BaseModel):
    resume_id: int
    resume_score: float
    score_label: str
    skills_count: int
    projects_count: int
    certifications_count: int
    years_of_experience: float
    top_recommended_role: str
    top_match_percentage: float
    skills_distribution: Dict[str, int]
    top_matching_jobs: List[Dict[str, Any]]
    skill_gap_summary: Dict[str, Any]
