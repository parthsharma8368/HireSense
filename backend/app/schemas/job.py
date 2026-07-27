from typing import List, Optional, Dict, Any
from pydantic import BaseModel

class JobBase(BaseModel):
    title: str
    company: str
    department: Optional[str] = None
    experience_years: Optional[int] = 0
    min_cgpa: Optional[float] = 0.0
    required_skills: Optional[List[str]] = []
    preferred_skills: Optional[List[str]] = []
    education_requirements: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[str] = None
    employment_type: Optional[str] = "Full-time"
    description: Optional[str] = None
    custom_weightage: Optional[Dict[str, Any]] = {
        "skills": 0.4,
        "experience": 0.3,
        "education": 0.1,
        "projects": 0.2
    }

class JobCreate(JobBase):
    pass

class JobUpdate(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    department: Optional[str] = None
    experience_years: Optional[int] = None
    min_cgpa: Optional[float] = None
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    education_requirements: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[str] = None
    employment_type: Optional[str] = None
    description: Optional[str] = None
    custom_weightage: Optional[Dict[str, Any]] = None


class JobResponse(JobBase):
    id: int
    user_id: Optional[int] = None

    class Config:
        from_attributes = True
