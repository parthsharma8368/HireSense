from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field, ConfigDict

class FunnelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    total: int = 0
    pending: int = 0
    shortlisted: int = 0
    hold: int = 0
    rejected: int = 0

class SkillCount(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    skill: str
    count: int

class CGPAResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    average: float = 0.0

class CollegeCount(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    college: str
    count: int

class ExperienceDistribution(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)
    
    zero_to_one: int = Field(default=0, alias="0-1")
    one_to_three: int = Field(default=0, alias="1-3")
    three_to_five: int = Field(default=0, alias="3-5")
    five_to_ten: int = Field(default=0, alias="5-10")
    ten_plus: int = Field(default=0, alias="10+")

class CampaignSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    campaign: str
    candidates: int = 0
    shortlisted: int = 0
    pending: int = 0
    average_score: float = 0.0

class ResumeProcessingStatus(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    completed: int = 0
    pending: int = 0
    running: int = 0
    failed: int = 0

class DashboardResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True, from_attributes=True)
    
    funnel: FunnelResponse
    skills: List[SkillCount]
    top_skills: Optional[List[SkillCount]] = None
    colleges: List[CollegeCount]
    cgpa: CGPAResponse
    experience: ExperienceDistribution
    campaigns: List[CampaignSummary]
    resume_status: ResumeProcessingStatus
    processing_status: Optional[ResumeProcessingStatus] = None
    activity: List[str]
    insights: List[str]

