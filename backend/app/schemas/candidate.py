from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr

class CandidateBase(BaseModel):
    campaign_id: int
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None
    education: Optional[List[Dict[str, Any]]] = []
    experience: Optional[List[Dict[str, Any]]] = []
    projects: Optional[List[Dict[str, Any]]] = []
    skills: Optional[List[str]] = []
    categorized_skills: Optional[Dict[str, List[str]]] = None
    certifications: Optional[List[str]] = []
    achievements: Optional[List[str]] = []
    publications: Optional[List[str]] = []
    languages: Optional[List[str]] = []
    summary: Optional[str] = None
    experience_years: Optional[float] = 0.0
    interview_kit: Optional[Dict[str, Any]] = None
    resume_file_path: Optional[str] = None
    embedding_status: Optional[str] = "PENDING"
    embedding_metadata: Optional[Dict[str, Any]] = None
    technology_depth: Optional[List[Dict[str, Any]]] = None
    resume_quality: Optional[Dict[str, Any]] = None
    candidate_profile: Optional[Dict[str, Any]] = None
    processing_stage: Optional[str] = "Pending"
    timeline_events: Optional[List[Dict[str, Any]]] = []
    ats_stage: Optional[str] = "Applied"
    notes: Optional[List[Dict[str, Any]]] = []
    comments: Optional[List[Dict[str, Any]]] = []
    assigned_recruiter: Optional[str] = None
    assigned_hiring_manager: Optional[str] = None
    raw_text: Optional[str] = None

class CandidateCreate(CandidateBase):
    raw_text: Optional[str] = None
    embedding: Optional[List[float]] = None

class CandidateUpdate(BaseModel):
    status: Optional[str] = None
    score: Optional[float] = None
    match_details: Optional[Dict[str, Any]] = None
    ats_stage: Optional[str] = None
    notes: Optional[List[Dict[str, Any]]] = None
    comments: Optional[List[Dict[str, Any]]] = None
    assigned_recruiter: Optional[str] = None
    assigned_hiring_manager: Optional[str] = None

class CandidateResponse(CandidateBase):
    id: int
    raw_text: Optional[str] = None
    score: float
    match_details: Optional[Dict[str, Any]] = None
    status: str

    class Config:
        from_attributes = True

        from_attributes = True
