from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr

class CandidateBase(BaseModel):
    campaign_id: int
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    education: Optional[List[Dict[str, Any]]] = []
    experience: Optional[List[Dict[str, Any]]] = []
    projects: Optional[List[Dict[str, Any]]] = []
    skills: Optional[List[str]] = []
    certifications: Optional[List[str]] = []
    summary: Optional[str] = None
    resume_file_path: Optional[str] = None
    embedding_status: Optional[str] = "PENDING"
    embedding_metadata: Optional[Dict[str, Any]] = None

class CandidateCreate(CandidateBase):
    raw_text: Optional[str] = None
    embedding: Optional[List[float]] = None

class CandidateUpdate(BaseModel):
    status: Optional[str] = None
    score: Optional[float] = None
    match_details: Optional[Dict[str, Any]] = None

class CandidateResponse(CandidateBase):
    id: int
    raw_text: Optional[str] = None
    embedding: Optional[List[float]] = None
    score: float
    match_details: Optional[Dict[str, Any]] = None
    status: str

    class Config:
        from_attributes = True
