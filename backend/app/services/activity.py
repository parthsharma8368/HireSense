from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job

def get_activity_feed(db: Session, user_id: int, campaign_id: Optional[int] = None) -> List[str]:
    # Query candidates owned by user
    cand_query = db.query(Candidate).join(Job, Candidate.campaign_id == Job.id).filter(Job.user_id == user_id)
    if campaign_id is not None:
        cand_query = cand_query.filter(Candidate.campaign_id == campaign_id)
    candidates = cand_query.order_by(Candidate.id.desc()).limit(15).all()

    
    # Query jobs owned by user
    job_query = db.query(Job).filter(Job.user_id == user_id)
    if campaign_id is not None:
        job_query = job_query.filter(Job.id == campaign_id)
    jobs = job_query.all()
    
    events = []
    
    # 1. Process candidate events
    for c in candidates:
        name = c.full_name or "Candidate"
        
        # Candidate uploaded resume
        events.append((c.created_at, f"{name} uploaded resume"))
        
        # Resume parsing completion
        if c.embedding_status == "COMPLETED":
            events.append((c.updated_at, "Resume parsing completed"))
        elif c.embedding_status == "FAILED":
            events.append((c.updated_at, "Resume parsing failed"))
            
        # Status change
        status = (c.status or "").lower()
        if status == "shortlisted":
            events.append((c.updated_at, "Candidate shortlisted"))
        elif status == "rejected":
            events.append((c.updated_at, "Candidate rejected"))
            
    # 2. Process job/campaign events
    for job in jobs:
        events.append((job.created_at, "Campaign created"))
        # If job was updated after creation
        if job.updated_at and (job.updated_at - job.created_at).total_seconds() > 1:
            events.append((job.updated_at, "Campaign updated"))
            
    # Sort events by timestamp descending
    events.sort(key=lambda x: x[0], reverse=True)
    
    # Return top 20 activity strings
    return [e[1] for e in events[:20]]
