import os
import shutil
import logging
import uuid
import time
import asyncio
from datetime import datetime
from typing import List, Optional, Any
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, BackgroundTasks, Response, Request, Query
from fastapi.responses import FileResponse, RedirectResponse, StreamingResponse
from sqlalchemy.orm import Session
from cachetools import TTLCache
from pydantic import BaseModel
import httpx

from backend.app.core.config import settings
from backend.app.core.database import get_db, SessionLocal
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.schemas.candidate import CandidateResponse, CandidateUpdate
from backend.app.services.ingestion import process_and_ingest_resume
from backend.app.api.deps import get_current_user
from backend.app.models.user import User
from backend.app.services.intelligence.embeddings_provider import EmbeddingManager
from backend.app.services.intelligence.retrieval import retrieve_candidates, calculate_total_experience
from backend.app.services.intelligence.ranking import compute_hybrid_score
from backend.app.services.intelligence.explainability import generate_candidate_explanation

logger = logging.getLogger(__name__)

SEARCH_RATE_LIMITS = TTLCache(maxsize=1024, ttl=60)

def check_rate_limit(request: Request, limit: int = 60, window: int = 60):
    client_ip = (request.client.host if request.client else None) or request.headers.get("x-forwarded-for") or "unknown_client"
    now = time.time()
    
    timestamps = SEARCH_RATE_LIMITS.get(client_ip, [])
    timestamps = [t for t in timestamps if now - t < window]
    
    if len(timestamps) >= limit:
        SEARCH_RATE_LIMITS[client_ip] = list(timestamps)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait before executing another search."
        )
        
    timestamps.append(now)
    SEARCH_RATE_LIMITS[client_ip] = list(timestamps)

router = APIRouter()

UPLOAD_DIR = settings.UPLOAD_DIR
os.makedirs(UPLOAD_DIR, exist_ok=True)

def bg_parse_resume(
    db_session_factory,
    campaign_id: int,
    file_path: str,
    file_bytes: Optional[bytes] = None,
    original_filename: Optional[str] = None,
):
    db = db_session_factory()
    try:
        asyncio.run(process_and_ingest_resume(db, campaign_id, file_path, file_bytes, original_filename))
    except Exception as e:
        logger.error(f"Async background parser failed for {original_filename or file_path}: {e}", exc_info=True)
        try:
            failed_candidate = db.query(Candidate).filter(
                Candidate.campaign_id == campaign_id,
                Candidate.processing_stage.in_(["Parsing", "File Validation", "Pending"])
            ).order_by(Candidate.id.desc()).first()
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
    job = db.query(Job).filter(Job.id == campaign_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job Campaign not found or access denied"
        )

    queued_files = []
    
    for file in files:
        _, ext = os.path.splitext(file.filename.lower())
        if ext not in [".pdf", ".docx", ".doc"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format: {file.filename}. Only PDF and DOCX files are allowed."
            )

        content = file.file.read()
        if len(content) > settings.MAX_UPLOAD_BYTES:
            max_size_mb = settings.MAX_UPLOAD_BYTES / (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"File {file.filename} exceeds the maximum upload size of {max_size_mb:.0f} MB."
            )
        
        # Save fallback local copy while streaming to Supabase Storage
        campaign_dir = os.path.join(UPLOAD_DIR, str(campaign_id))
        os.makedirs(campaign_dir, exist_ok=True)
        safe_filename = f"{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(campaign_dir, safe_filename)
        
        try:
            with open(file_path, "wb") as buffer:
                buffer.write(content)
        except Exception as e:
            logger.warning(f"Fallback disk write note: {e}")

        queued_files.append({
            "path": file_path,
            "bytes": content,
            "filename": file.filename
        })

    for f in queued_files:
        background_tasks.add_task(
            bg_parse_resume, SessionLocal, campaign_id, f["path"], f["bytes"], f["filename"]
        )

    return {
        "message": f"Successfully queued {len(queued_files)} resume file(s) for Supabase Storage & AI parsing.",
        "campaign_id": campaign_id,
        "files_count": len(queued_files)
    }

class SearchRequest(BaseModel):
    campaign_id: int
    query: str
    min_experience: Optional[float] = None
    similarity_threshold: Optional[float] = None
    limit: int = 10

@router.post("/search", response_model=List[CandidateResponse])
async def post_search_candidates(
    request: Request,
    body: SearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await search_candidates(
        request=request,
        campaign_id=body.campaign_id,
        query=body.query,
        min_experience=body.min_experience,
        similarity_threshold=body.similarity_threshold,
        limit=body.limit,
        db=db,
        current_user=current_user
    )

@router.get("/search", response_model=List[CandidateResponse])
async def search_candidates(
    request: Request,
    campaign_id: int = Query(...),
    query: str = Query(...),
    min_experience: Optional[float] = Query(default=None),
    similarity_threshold: Optional[float] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    check_rate_limit(request, limit=60, window=60)
    
    if not query or not query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Query parameter cannot be empty or blank."
        )

    
    job = db.query(Job).filter(Job.id == campaign_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job Campaign not found or access denied"
        )

    # 1. Generate query embedding vector
    manager = EmbeddingManager()
    try:
        vector, _ = await manager.get_embedding(query)
    except Exception as emb_err:
        logger.error(f"Failed to generate query embedding: {emb_err}")
        # Default flat-scan matching if embedding provider is completely down
        vector = [0.1] * 768

    # 2. Determine similarity threshold mapping
    threshold = 0.30
    if similarity_threshold is not None:
        if similarity_threshold > 1.0:
            threshold = similarity_threshold / 100.0
        else:
            threshold = similarity_threshold

    # 3. Retrieve matched candidates using hybrid vector search (Qdrant or local NumPy flat-scan fallback)
    try:
        retrieved = await retrieve_candidates(
            db=db,
            campaign_id=campaign_id,
            query_vector=vector,
            min_experience=min_experience,
            limit=limit,
            similarity_threshold=threshold
        )
    except Exception as ret_err:
        logger.error(f"Failed to retrieve candidates: {ret_err}")
        retrieved = []

    if retrieved:
        retrieved_ids = [r[0] for r in retrieved]
        logger.info(f"Retrieved candidate IDs: {retrieved_ids}")
        candidates = db.query(Candidate).filter(Candidate.id.in_(retrieved_ids)).all()
        logger.info(f"Candidates fetched from database: {[c.id for c in candidates]}")
        
        # Build scores mapping and compute hybrid score for each
        scores_map = {r[0]: r[1] for r in retrieved}
        scored_candidates = []
        for cand in candidates:
            # retrieved score is normalized percentage [0.0 - 100.0]
            semantic_score = scores_map.get(cand.id, 75.0)
            h_score, details = compute_hybrid_score(cand, job, semantic_score)
            cand.score = h_score
            cand.match_details = {"hybrid_score_breakdown": details}
            scored_candidates.append(cand)
            
        scored_candidates.sort(key=lambda x: x.score, reverse=True)
        return scored_candidates[:limit]

    # 3. Complete fallback if retrieve_candidates returned absolutely nothing
    if similarity_threshold is not None and threshold > 0.8:
        return []

    candidates = db.query(Candidate).filter(Candidate.campaign_id == campaign_id).all()
    scored_candidates = []
    for cand in candidates:
        total_exp = calculate_total_experience(cand.experience)
        if min_experience is not None and total_exp < min_experience:
            continue
        h_score, details = compute_hybrid_score(cand, job, 70.0) # default fallback semantic score
        cand.score = h_score
        cand.match_details = {"hybrid_score_breakdown": details}
        scored_candidates.append(cand)

    scored_candidates.sort(key=lambda x: x.score, reverse=True)
    return scored_candidates[:limit]

@router.get("/")
def get_candidates(
    campaign_id: Optional[int] = Query(None),
    limit: int = Query(default=100, le=1000),
    offset: int = Query(default=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    logger.info(f"[CANDIDATE FETCH] User ID {current_user.id} requested candidates for campaign_id={campaign_id}")
    query = db.query(Candidate).join(Job).filter(Job.user_id == current_user.id)
    if campaign_id and campaign_id > 0:
        query = query.filter(Candidate.campaign_id == campaign_id)
    limit_val = limit if isinstance(limit, int) else 100
    offset_val = offset if isinstance(offset, int) else 0
    candidates = query.order_by(Candidate.score.desc(), Candidate.id.desc()).offset(offset_val).limit(limit_val).all()

    if campaign_id and campaign_id > 0:
        mismatched = [c for c in candidates if c.campaign_id != campaign_id]
        if mismatched:
            logger.error(f"[DATA INTEGRITY FAILURE] Found {len(mismatched)} candidates belonging to wrong campaign! Mismatches: {[c.id for c in mismatched]}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Data integrity error: Query for campaign {campaign_id} returned candidates from another campaign!"
            )
    
    return [
        {
            "id": c.id,
            "campaign_id": c.campaign_id,
            "full_name": c.full_name,
            "email": c.email,
            "phone": c.phone,
            "skills": c.skills or [],
            "categorized_skills": c.categorized_skills,
            "summary": c.summary,
            "raw_text": c.raw_text,
            "experience_years": c.experience_years or 0.0,
            "experience": c.experience or [],
            "education": c.education or [],
            "projects": c.projects or [],
            "linkedin": c.linkedin,
            "github": c.github,
            "portfolio": c.portfolio,
            "resume_file_path": c.resume_file_path,
            "status": c.status or "Pending",
            "ats_stage": c.ats_stage or "Applied",
            "score": c.score or 75.0,
            "match_details": c.match_details,
            "technology_depth": c.technology_depth,
            "resume_quality": c.resume_quality,
            "candidate_profile": c.candidate_profile
        }
        for c in candidates
    ]




@router.get("/{id}/resume-url")
def get_candidate_resume_url(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns a signed/public URL to the candidate's resume in Supabase Storage for direct iframe embedding."""
    candidate = db.query(Candidate).filter(Candidate.id == id).first()
    if not candidate or not candidate.resume_file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate resume not found"
        )

    file_path = candidate.resume_file_path

    # If it's already a full URL, return as-is (public Supabase URL)
    if file_path.startswith("http://") or file_path.startswith("https://"):
        # Try to generate a signed URL if we can extract the storage path
        try:
            from backend.app.core.supabase import create_signed_url_for_resume, get_supabase_admin_client
            # Extract storage path from URL: campaigns/{id}/{file}
            # URL format: https://.../storage/v1/object/public/resumes/campaigns/{id}/{file}
            if "/resumes/" in file_path:
                storage_path = file_path.split("/resumes/")[-1]
                signed = create_signed_url_for_resume(storage_path, expires_in_seconds=3600)
                return {"url": signed, "type": "signed", "filename": os.path.basename(file_path)}
        except Exception as e:
            logger.warning(f"Could not generate signed URL, returning public URL: {e}")
        return {"url": file_path, "type": "public", "filename": os.path.basename(file_path)}

    # Local file path
    if os.path.exists(file_path):
        return {"url": f"/api/v1/candidates/{id}/resume", "type": "local", "filename": os.path.basename(file_path)}

    raise HTTPException(status_code=404, detail="Resume file not accessible")


@router.get("/{id}/resume")
def serve_candidate_resume(
    id: int,
    db: Session = Depends(get_db)
):
    """Serve candidate resume. Handles both local files and Supabase Storage URLs."""
    candidate = db.query(Candidate).filter(Candidate.id == id).first()
    if not candidate or not candidate.resume_file_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate resume file not found"
        )

    file_path = candidate.resume_file_path

    # Handle Supabase Storage URLs — stream the PDF through the backend proxy
    if file_path.startswith("http://") or file_path.startswith("https://"):
        try:
            # Try to get signed URL for non-public buckets
            from backend.app.core.supabase import create_signed_url_for_resume
            if "/resumes/" in file_path:
                storage_path = file_path.split("/resumes/")[-1]
                try:
                    signed_url = create_signed_url_for_resume(storage_path, expires_in_seconds=3600)
                    fetch_url = signed_url
                except Exception:
                    fetch_url = file_path
            else:
                fetch_url = file_path

            # Stream the file content from Supabase and return to browser
            with httpx.Client(timeout=30.0, follow_redirects=True) as http:
                remote_resp = http.get(fetch_url)
                if remote_resp.status_code == 200:
                    content_type = remote_resp.headers.get("content-type", "application/pdf")
                    fname = candidate.full_name or "Candidate"
                    fname = fname.replace(" ", "_").replace("/", "_")
                    _, ext = os.path.splitext(file_path)
                    return Response(
                        content=remote_resp.content,
                        media_type=content_type,
                        headers={
                            "Content-Disposition": f'inline; filename="{fname}_Resume{ext}"',
                            "Cache-Control": "no-store"
                        }
                    )
        except Exception as proxy_err:
            logger.warning(f"Supabase proxy stream failed: {proxy_err}")
            # Fall back to redirect
            return RedirectResponse(url=file_path, status_code=302)

    # Handle local disk files
    if os.path.exists(file_path):
        _, ext = os.path.splitext(file_path.lower())
        media_type = "application/pdf" if ext == ".pdf" else "application/octet-stream"
        fname = (candidate.full_name or "Candidate").replace(" ", "_")
        return FileResponse(
            path=file_path,
            media_type=media_type,
            filename=f"{fname}_Resume{ext}"
        )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Resume file not found on server or storage"
    )

@router.get("/{id}", response_model=CandidateResponse)
def get_candidate(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    candidate = db.query(Candidate).join(Job).filter(
        Candidate.id == id,
        Job.user_id == current_user.id
    ).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found or access denied"
        )

    # Auto-repair raw_text if it is missing or empty
    if not candidate.raw_text or len(candidate.raw_text.strip()) < 10:
        if candidate.resume_file_path:
            try:
                from backend.app.services.pipeline.stage2_extraction import extract_and_validate_resume_text
                if candidate.resume_file_path.startswith("http"):
                    import httpx
                    with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                        resp = client.get(candidate.resume_file_path)
                        if resp.status_code == 200:
                            extracted, _, _ = extract_and_validate_resume_text(file_bytes=resp.content, filename=candidate.resume_file_path)
                            if extracted and len(extracted.strip()) > 10:
                                candidate.raw_text = extracted
                                db.commit()
                elif os.path.exists(candidate.resume_file_path):
                    extracted, _, _ = extract_and_validate_resume_text(file_path=candidate.resume_file_path)
                    if extracted and len(extracted.strip()) > 10:
                        candidate.raw_text = extracted
                        db.commit()
            except Exception as e:
                logger.warning(f"Auto re-extraction of raw_text for candidate {id} note: {e}")

    # Auto-repair candidate_profile verified_strengths & qualification_gaps if missing
    prof = dict(candidate.candidate_profile or {})
    if not prof.get("verified_strengths") or not prof.get("qualification_gaps"):
        job = db.query(Job).filter(Job.id == candidate.campaign_id).first()
        if job:
            from backend.app.services.pipeline.stage4_scoring import ensure_factual_strengths_and_gaps
            prof = ensure_factual_strengths_and_gaps(candidate, job, prof, candidate.match_details or {})
            candidate.candidate_profile = prof
            db.commit()

    return candidate

@router.put("/{id}/status", response_model=CandidateResponse)
def update_candidate_status(
    id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    candidate = db.query(Candidate).join(Job).filter(
        Candidate.id == id,
        Job.user_id == current_user.id
    ).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found or access denied"
        )
        
    status_val = payload.get("status")
    ats_stage = payload.get("ats_stage")
    
    if status_val:
        candidate.status = status_val
    if ats_stage:
        candidate.ats_stage = ats_stage
        
    db.commit()
    db.refresh(candidate)
    return candidate

@router.put("/{id}", response_model=CandidateResponse)
def update_candidate(
    id: int,
    candidate_in: CandidateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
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

    new_stage = update_data.get("ats_stage")
    if new_stage and new_stage != candidate.ats_stage:
        events = list(candidate.timeline_events or [])
        events.append({
            "event": f"Moved to {new_stage}",
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "details": f"Stage transitioned from '{candidate.ats_stage}' to '{new_stage}' by {current_user.full_name}"
        })
        candidate.timeline_events = events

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
    candidate = db.query(Candidate).join(Job).filter(
        Candidate.id == id,
        Job.user_id == current_user.id
    ).first()
    if not candidate:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate profile not found or access denied"
        )
        
    if candidate.resume_file_path and os.path.exists(candidate.resume_file_path):
        try:
            os.remove(candidate.resume_file_path)
        except Exception as e:
            logger.error(f"Failed to delete resume file {candidate.resume_file_path}: {e}")
            
    db.delete(candidate)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

@router.get("/{id}/explain")
async def explain_candidate(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Generates transparent, evidence-based scorecard explanation for candidate score.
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
        
    job = db.query(Job).filter(Job.id == candidate.campaign_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job campaign not found"
        )
        
    breakdown = {}
    if candidate.match_details and isinstance(candidate.match_details, dict):
        breakdown = candidate.match_details.get("hybrid_score_breakdown", {})
        
    explanation = await generate_candidate_explanation(candidate, job, breakdown)
    return explanation
