import os
import shutil
import logging
import uuid
import time
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks, Response, Request, Query
from sqlalchemy.orm import Session
from cachetools import TTLCache

from backend.app.core.config import settings
from backend.app.core.database import get_db, SessionLocal
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.schemas.candidate import CandidateResponse, CandidateUpdate
from backend.app.services.ingestion import process_and_ingest_resume
from backend.app.api.deps import get_current_user
from backend.app.models.user import User
from backend.app.services.intelligence.embeddings_provider import EmbeddingManager
from backend.app.services.intelligence.retrieval import retrieve_candidates
from backend.app.services.intelligence.ranking import compute_hybrid_score

logger = logging.getLogger(__name__)

# Sliding-window rate limiter using TTLCache to prevent memory leaks in production.
SEARCH_RATE_LIMITS = TTLCache(maxsize=1024, ttl=60)

def check_rate_limit(request: Request, limit: int = 60, window: int = 60):
    """
    Sliding-window rate limiter using TTLCache to prevent memory growth.
    """
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    
    if client_ip in SEARCH_RATE_LIMITS:
        timestamps = SEARCH_RATE_LIMITS[client_ip]
    else:
        timestamps = []
        
    timestamps = [t for t in timestamps if now - t < window]
    
    if len(timestamps) >= limit:
        SEARCH_RATE_LIMITS[client_ip] = timestamps
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before executing another search."
        )
        
    timestamps.append(now)
    SEARCH_RATE_LIMITS[client_ip] = timestamps
router = APIRouter()

UPLOAD_DIR = settings.UPLOAD_DIR
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Helper function run in FastAPI BackgroundTasks
def bg_parse_resume(db_session_factory, campaign_id: int, file_path: str, candidate_id: int = None):
    """
    Background worker task running resume extraction & structured ingestion.
    On failure: marks candidate FAILED, records error reason, and cleans up temp file.
    """
    db = db_session_factory()
    try:
        # Run async parsing pipeline
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(process_and_ingest_resume(db, campaign_id, file_path))
        loop.close()
    except Exception as e:
        logger.error(f"Async background parser failed for {file_path}: {e}", exc_info=True)
        # Mark any candidate record tied to this file as FAILED
        try:
            failed_candidate = db.query(Candidate).filter(
                Candidate.campaign_id == campaign_id,
                Candidate.resume_file_path == file_path
            ).first()
            if failed_candidate:
                failed_candidate.embedding_status = "FAILED"
                failed_candidate.status = "Failed"
                failed_candidate.match_details = {
                    **(failed_candidate.match_details or {}),
                    "error": str(e)
                }
                db.commit()
        except Exception as db_err:
            logger.error(f"Failed to mark candidate as FAILED in DB: {db_err}")
        # Remove orphaned upload file on permanent failure
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Cleaned up failed upload file: {file_path}")
        except Exception as cleanup_err:
            logger.warning(f"Could not remove file {file_path}: {cleanup_err}")
    finally:
        db.close()

@router.post("/upload", status_code=status.HTTP_202_ACCEPTED)
def upload_resumes(
    background_tasks: BackgroundTasks,
    campaign_id: int = Form(...),
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Upload bulk candidate resumes (PDF, DOCX) for a specific hiring campaign.
    Processing is offloaded asynchronously in background workers.
    """
    # Verify Job Campaign exists and user owns it
    job = db.query(Job).filter(Job.id == campaign_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job Campaign not found or access denied"
        )

    saved_files = []
    
    for file in files:
        # Check file extension validity
        _, ext = os.path.splitext(file.filename.lower())
        if ext not in [".pdf", ".docx", ".doc"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format: {file.filename}. Only PDF and DOCX files are allowed."
            )
        
        # Save file to upload directory
        campaign_dir = os.path.join(UPLOAD_DIR, str(campaign_id))
        os.makedirs(campaign_dir, exist_ok=True)
        safe_filename = f"{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(campaign_dir, safe_filename)
        
        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            saved_files.append(file_path)
        except Exception as e:
            logger.error(f"Failed to write file {file.filename} to disk: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error uploading resume {file.filename}"
            )
            
    # Trigger background tasks using SessionLocal factory for thread-safety
    for file_path in saved_files:
        background_tasks.add_task(bg_parse_resume, SessionLocal, campaign_id, file_path)
        
    return {
        "message": f"Successfully uploaded {len(saved_files)} resumes. Processing started in the background.",
        "campaign_id": campaign_id,
        "files": [os.path.basename(f) for f in saved_files]
    }

@router.get("/search", response_model=List[CandidateResponse])
async def search_candidates(
    campaign_id: int,
    query: str,
    request: Request,
    min_experience: Optional[float] = None,
    limit: int = Query(default=50, ge=1, le=500),
    similarity_threshold: float = 0.60,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Search candidates semantically within a campaign using natural language queries,
    pre-filtering parameters, similarity thresholds, and hybrid ranking scoring.
    """
    # 1. Enforce API rate limits
    check_rate_limit(request)
    
    # 2. Verify Job Campaign exists and user owns it
    job = db.query(Job).filter(Job.id == campaign_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job Campaign not found or access denied"
        )
        
    if not query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query string cannot be empty"
        )
        
    # 3. Generate query vector embedding using polymorphic manager
    manager = EmbeddingManager()
    query_vector, _ = await manager.get_embedding(query)
    
    # 4. Perform vector similarity matches (Qdrant with NumPy fallback)
    results = await retrieve_candidates(
        db,
        campaign_id,
        query_vector,
        min_experience=min_experience,
        limit=limit,
        similarity_threshold=similarity_threshold
    )
    if not results:
        return []
        
    score_map = {cid: score for cid, score in results}
    
    # 5. Fetch candidate details from database
    candidates = db.query(Candidate).filter(Candidate.id.in_(score_map.keys())).all()
    
    # 6. Apply hybrid scoring and scoring breakdown
    ranked_candidates = []
    for candidate in candidates:
        semantic_sim = score_map[candidate.id]
        hybrid_score, breakdown = compute_hybrid_score(candidate, job, semantic_sim)
        
        candidate.score = hybrid_score
        
        # Inject detailed score breakdown into candidate response metadata
        m_details = candidate.match_details or {}
        m_details["hybrid_score_breakdown"] = breakdown
        candidate.match_details = m_details
        ranked_candidates.append(candidate)
        
    # 7. Sort descending by hybrid ranking score
    ranked_candidates.sort(key=lambda c: c.score, reverse=True)
    return ranked_candidates

from backend.app.services.intelligence.explainability import generate_candidate_explanation

@router.get("/{id}/explain")
async def explain_candidate_match(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Generate natural-language candidate justifications and scorecards.
    """
    candidate = db.query(Candidate).filter(Candidate.id == id).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found"
        )
        
    job = db.query(Job).filter(Job.id == candidate.campaign_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated job campaign not found or access denied"
        )
        
    # Extract or calculate breakdown on the fly
    breakdown = None
    if candidate.match_details:
        breakdown = candidate.match_details.get("hybrid_score_breakdown")
        
    if not breakdown:
        from backend.app.services.intelligence.ranking import compute_hybrid_score
        # Use candidate's current score as default semantic score
        _, breakdown = compute_hybrid_score(candidate, job, candidate.score or 50.0)
        
    explanation = await generate_candidate_explanation(candidate, job, breakdown)
    return explanation

@router.get("/", response_model=List[CandidateResponse])
def read_candidates(
    campaign_id: Optional[int] = None,
    status: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Retrieve candidate listings, optionally filtered by campaign ID or status.
    """
    query = db.query(Candidate).join(Job).filter(Job.user_id == current_user.id)
    if campaign_id is not None:
        query = query.filter(Candidate.campaign_id == campaign_id)
    if status is not None:
        query = query.filter(Candidate.status == status)
        
    # Sort candidates by score descending and apply pagination parameters
    candidates = query.order_by(Candidate.score.desc()).offset(skip).limit(limit).all()
    return candidates

@router.get("/{id}", response_model=CandidateResponse)
def read_candidate_by_id(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get deep parsed resume structures and match metrics for a candidate.
    """
    candidate = db.query(Candidate).join(Job).filter(
        Candidate.id == id,
        Job.user_id == current_user.id
    ).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found or access denied"
        )
    return candidate

@router.get("/{id}/status", response_model=CandidateResponse)
def read_candidate_status(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get recruiter decision status: Shortlisted, Rejected, Hold, or score details.
    """
    candidate = db.query(Candidate).join(Job).filter(
        Candidate.id == id,
        Job.user_id == current_user.id
    ).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found or access denied"
        )
    return candidate

@router.put("/{id}/status", response_model=CandidateResponse)
def update_candidate_status(
    id: int,
    *,
    db: Session = Depends(get_db),
    candidate_in: CandidateUpdate,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Update recruiter decisions: Shortlisted, Rejected, Hold, or score details.
    """
    candidate = db.query(Candidate).join(Job).filter(
        Candidate.id == id,
        Job.user_id == current_user.id
    ).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found or access denied"
        )
        
    update_data = candidate_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(candidate, field, value)
        
    db.commit()
    db.refresh(candidate)
    return candidate

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def delete_candidate(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Delete a candidate profile and purge the uploaded resume file.
    """
    candidate = db.query(Candidate).join(Job).filter(
        Candidate.id == id,
        Job.user_id == current_user.id
    ).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found or access denied"
        )
        
    # Purge file from local disk if it exists
    if candidate.resume_file_path and os.path.exists(candidate.resume_file_path):
        try:
            os.remove(candidate.resume_file_path)
        except Exception as e:
            logger.error(f"Failed to delete resume file {candidate.resume_file_path}: {e}")
            
    db.delete(candidate)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
