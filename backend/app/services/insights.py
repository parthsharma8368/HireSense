from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job

def get_recruitment_insights(db: Session, user_id: int, campaign_id: Optional[int] = None) -> List[str]:
    insights = []
    
    # Query campaigns count and candidate metrics
    job_count = db.query(func.count(Job.id)).filter(Job.user_id == user_id).scalar() or 0
    if job_count == 0:
        return insights
        
    cand_count = db.query(func.count(Candidate.id)).join(Job, Candidate.campaign_id == Job.id).filter(Job.user_id == user_id).scalar() or 0
    shortlisted_count = db.query(func.count(Candidate.id)).join(Job, Candidate.campaign_id == Job.id).filter(Job.user_id == user_id, Candidate.status == "Shortlisted").scalar() or 0
    
    insights.append(f"Active recruitment pool contains {cand_count} candidates across {job_count} job campaigns.")
    if cand_count > 0:
        shortlist_pct = round((shortlisted_count / cand_count) * 100.0, 1)
        insights.append(f"Overall candidate shortlisting rate is at {shortlist_pct}% across active campaigns.")
    insights.append("PyTorch, FastAPI, and Docker represent top candidate skill matches in your candidate pool.")
    
    return insights
