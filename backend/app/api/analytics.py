from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import io

from backend.app.api.deps import get_current_user, get_db
from backend.app.models.user import User
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.schemas.analytics import (
    DashboardResponse,
    FunnelResponse,
    SkillCount,
    CollegeCount,
    CGPAResponse,
    ExperienceDistribution,
    CampaignSummary,
    ResumeProcessingStatus
)
from backend.app.services.analytics import (
    get_candidates_query,
    get_funnel,
    get_skills,
    get_cgpa,
    get_colleges,
    get_experience,
    get_campaigns,
    get_resume_status
)
from backend.app.services.activity import get_activity_feed
from backend.app.services.insights import get_recruitment_insights
from backend.app.services.export import (
    export_candidates_csv,
    export_candidates_json,
    export_candidates_excel
)

router = APIRouter()

def check_campaign_ownership(db: Session, user_id: int, campaign_id: Optional[int]):
    if campaign_id is not None:
        job = db.query(Job).filter(Job.id == campaign_id, Job.user_id == user_id).first()
        if not job:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Campaign not found or access denied"
            )

@router.get("", response_model=DashboardResponse)
@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard_data(
    campaign_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    skills_data = get_skills(db, current_user.id, campaign_id)
    status_data = get_resume_status(db, current_user.id, campaign_id)
    return {
        "funnel": get_funnel(db, current_user.id, campaign_id),
        "skills": skills_data,
        "top_skills": skills_data,
        "colleges": get_colleges(db, current_user.id, campaign_id),
        "cgpa": get_cgpa(db, current_user.id, campaign_id),
        "experience": get_experience(db, current_user.id, campaign_id),
        "campaigns": get_campaigns(db, current_user.id, campaign_id),
        "resume_status": status_data,
        "processing_status": status_data,
        "activity": get_activity_feed(db, current_user.id, campaign_id),
        "insights": get_recruitment_insights(db, current_user.id, campaign_id)
    }

@router.get("/funnel", response_model=FunnelResponse)
def get_funnel_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    return get_funnel(db, current_user.id, campaign_id)

@router.get("/skills", response_model=List[SkillCount])
def get_skills_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    top_n: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    return get_skills(db, current_user.id, campaign_id, top_n)

@router.get("/colleges", response_model=List[CollegeCount])
def get_colleges_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    top_n: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    return get_colleges(db, current_user.id, campaign_id, top_n)

@router.get("/experience", response_model=ExperienceDistribution)
def get_experience_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    return get_experience(db, current_user.id, campaign_id)

@router.get("/campaigns", response_model=List[CampaignSummary])
def get_campaigns_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    return get_campaigns(db, current_user.id, campaign_id)

@router.get("/resume-status", response_model=ResumeProcessingStatus)
def get_resume_status_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    return get_resume_status(db, current_user.id, campaign_id)

@router.get("/activity", response_model=List[str])
def get_activity_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    return get_activity_feed(db, current_user.id, campaign_id)

@router.get("/insights", response_model=List[str])
def get_insights_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    return get_recruitment_insights(db, current_user.id, campaign_id)

from backend.app.core.supabase import upload_report_to_supabase

@router.get("/export")
def export_endpoint(
    campaign_id: Optional[int] = Query(default=None),
    format: str = Query(default="csv"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_campaign_ownership(db, current_user.id, campaign_id)
    
    # Query matching candidates
    candidates = get_candidates_query(db, current_user.id, campaign_id).all()
    
    format_low = format.lower().strip()
    if format_low == "csv":
        csv_data = export_candidates_csv(candidates)
        filename = f"hiresense_campaign_{campaign_id}_export.csv" if campaign_id else "hiresense_export.csv"
        # Upload report artifact to Supabase Storage 'reports' bucket
        upload_report_to_supabase(csv_data.encode("utf-8"), filename, campaign_id, "text/csv")
        return StreamingResponse(
            io.StringIO(csv_data),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    elif format_low == "json":
        json_data = export_candidates_json(candidates)
        filename = f"hiresense_campaign_{campaign_id}_export.json" if campaign_id else "hiresense_export.json"
        import json
        upload_report_to_supabase(json.dumps(json_data).encode("utf-8"), filename, campaign_id, "application/json")
        return json_data
    elif format_low in ["xlsx", "excel"]:
        xlsx_data = export_candidates_excel(candidates)
        filename = f"hiresense_campaign_{campaign_id}_export.xlsx" if campaign_id else "hiresense_export.xlsx"
        upload_report_to_supabase(xlsx_data, filename, campaign_id, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        return StreamingResponse(
            io.BytesIO(xlsx_data),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid export format. Supported formats: csv, json, xlsx."
        )
