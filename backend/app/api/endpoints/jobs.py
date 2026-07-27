import os
import logging
from typing import Any, List, Dict
from fastapi import APIRouter, Depends, HTTPException, status, Response, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.app.core.database import get_db
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.schemas.job import JobResponse, JobCreate, JobUpdate
from backend.app.api.deps import get_current_user
from backend.app.models.user import User

logger = logging.getLogger(__name__)
router = APIRouter()

from backend.app.services.ai_parser import generate_jd_with_llm

class GenerateJDRequest(BaseModel):
    title: str
    company: str = "HireSense AI Partner"
    department: str = "Engineering"
    experience_years: float = 3.0
    location: str = "Bengaluru / Remote"
    salary: str = "₹12,00,000 - ₹18,00,000 LPA"
    required_skills: List[str] = []
    preferred_skills: List[str] = []

@router.post("/generate-jd", response_model=Dict[str, Any])
async def generate_job_description(
    req: GenerateJDRequest,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Generates structured Job Description & skills requirements using AI for Indian recruitment context.
    """
    jd_text = await generate_jd_with_llm(
        title=req.title,
        company=req.company,
        department=req.department,
        experience_years=req.experience_years,
        location=req.location,
        salary=req.salary,
        required_skills=req.required_skills,
        preferred_skills=req.preferred_skills
    )
    return {
        "title": req.title,
        "company": req.company,
        "department": req.department,
        "experience_years": req.experience_years,
        "required_skills": req.required_skills,
        "preferred_skills": req.preferred_skills,
        "description": jd_text,
        "salary": req.salary,
        "location": req.location
    }

@router.get("/", response_model=List[JobResponse])
def read_jobs(
    db: Session = Depends(get_db),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user)
) -> Any:
    jobs = db.query(Job).filter(Job.user_id == current_user.id).offset(skip).limit(limit).all()
    return jobs

@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    *,
    db: Session = Depends(get_db),
    job_in: JobCreate,
    current_user: User = Depends(get_current_user)
) -> Any:
    job = Job(
        user_id=current_user.id,
        title=job_in.title,
        company=job_in.company,
        department=job_in.department,
        experience_years=job_in.experience_years,
        min_cgpa=job_in.min_cgpa,
        required_skills=job_in.required_skills,
        preferred_skills=job_in.preferred_skills,
        education_requirements=job_in.education_requirements,
        location=job_in.location,
        salary=job_in.salary,
        employment_type=job_in.employment_type,
        custom_weightage=job_in.custom_weightage,
        description=job_in.description
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job

@router.get("/{id}", response_model=JobResponse)
def read_job_by_id(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    job = db.query(Job).filter(Job.id == id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job campaign not found"
        )
    return job

@router.put("/{id}", response_model=JobResponse)
def update_job(
    id: int,
    *,
    db: Session = Depends(get_db),
    job_in: JobUpdate,
    current_user: User = Depends(get_current_user)
) -> Any:
    job = db.query(Job).filter(Job.id == id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job campaign not found"
        )
    
    update_data = job_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(job, field, value)
        
    db.commit()
    db.refresh(job)
    return job

from backend.app.models.interview_evaluation import InterviewEvaluation
from backend.app.models.ai_generation_log import AIGenerationLog

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_job(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Deletes a job campaign and all associated candidates, evaluations, logs, and resume files.
    """
    job = db.query(Job).filter(Job.id == id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job campaign not found"
        )
    
    # 1. Clean up associated interview evaluations & AI logs for this campaign
    db.query(InterviewEvaluation).filter(InterviewEvaluation.campaign_id == id).delete(synchronize_session=False)
    db.query(AIGenerationLog).filter(AIGenerationLog.job_id == id).delete(synchronize_session=False)

    # 2. Clean up associated candidates and physical resume files on disk
    candidates = db.query(Candidate).filter(Candidate.campaign_id == id).all()
    for c in candidates:
        db.query(InterviewEvaluation).filter(InterviewEvaluation.candidate_id == c.id).delete(synchronize_session=False)
        db.query(AIGenerationLog).filter(AIGenerationLog.candidate_id == c.id).delete(synchronize_session=False)
        if c.resume_file_path and os.path.exists(c.resume_file_path):
            try:
                os.remove(c.resume_file_path)
            except Exception as e:
                logger.error(f"Failed to delete candidate resume file {c.resume_file_path}: {e}")
        db.delete(c)

    db.delete(job)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

