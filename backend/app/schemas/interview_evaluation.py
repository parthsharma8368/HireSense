"""
Pydantic schemas for InterviewEvaluation API.
"""
from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class InterviewEvaluationCreate(BaseModel):
    candidate_id: int
    campaign_id: int
    technical_rating: float = Field(default=0.0, ge=0.0, le=5.0)
    communication_rating: float = Field(default=0.0, ge=0.0, le=5.0)
    problem_solving_rating: float = Field(default=0.0, ge=0.0, le=5.0)
    overall_recommendation: str = "Not Evaluated"
    recruiter_notes: Optional[str] = None
    question_ratings: Optional[Dict[str, Any]] = None


class InterviewEvaluationUpdate(BaseModel):
    technical_rating: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    communication_rating: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    problem_solving_rating: Optional[float] = Field(default=None, ge=0.0, le=5.0)
    overall_recommendation: Optional[str] = None
    recruiter_notes: Optional[str] = None
    question_ratings: Optional[Dict[str, Any]] = None


class InterviewEvaluationResponse(BaseModel):
    id: int
    candidate_id: int
    campaign_id: int
    recruiter_id: Optional[int] = None
    technical_rating: float
    communication_rating: float
    problem_solving_rating: float
    overall_recommendation: str
    recruiter_notes: Optional[str] = None
    question_ratings: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
