from typing import Any, List
from fastapi import APIRouter, Depends, HTTPException, status, Response, Query
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.models.job import Job
from backend.app.schemas.job import JobResponse, JobCreate, JobUpdate
from backend.app.api.deps import get_current_user
from backend.app.models.user import User

router = APIRouter()

@router.get("/", response_model=List[JobResponse])
def read_jobs(
    db: Session = Depends(get_db),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Retrieve all job campaigns.
    """
    jobs = db.query(Job).filter(Job.user_id == current_user.id).offset(skip).limit(limit).all()
    return jobs

@router.post("/", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    *,
    db: Session = Depends(get_db),
    job_in: JobCreate,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Create a new job campaign.
    """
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
        custom_weightage=job_in.custom_weightage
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
    """
    Get a specific job campaign details.
    """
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
    """
    Update a job campaign.
    """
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

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_job(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a job campaign.
    """
    job = db.query(Job).filter(Job.id == id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job campaign not found"
        )
    db.delete(job)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
