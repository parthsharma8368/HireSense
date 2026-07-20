import os
import asyncio
import logging
from sqlalchemy.orm import Session
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.services.parser import extract_text
from backend.app.services.ai_parser import parse_resume_text_with_gemini
from backend.app.services.intelligence.embeddings_provider import EmbeddingManager
from backend.app.services.intelligence.retrieval import upsert_vector_to_qdrant

logger = logging.getLogger(__name__)

async def retry_with_backoff(coro_fn, *args, max_attempts: int = 3, base_delay: float = 1.0, **kwargs):
    """
    Retries an async coroutine function with exponential backoff on exception.
    Gives up after max_attempts and re-raises the last exception.
    """
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            return await coro_fn(*args, **kwargs)
        except Exception as e:
            last_exc = e
            if attempt < max_attempts:
                delay = base_delay * (2 ** (attempt - 1))  # 1s, 2s, 4s ...
                logger.warning(f"Attempt {attempt}/{max_attempts} failed: {e}. Retrying in {delay:.1f}s...")
                await asyncio.sleep(delay)
            else:
                logger.error(f"All {max_attempts} attempts failed. Last error: {e}")
    raise last_exc

def calculate_initial_score(candidate_skills, required_skills) -> tuple:
    """
    Computes simple skill overlap score between candidate profile and campaign criteria.
    Returns: (score_percentage, match_details_dict)
    """
    if not required_skills:
        return 100.0, {"matching_skills": [], "missing_skills": [], "message": "No required skills specified for this job."}
    
    cand_set = {s.lower().strip() for s in candidate_skills if s}
    req_set = {s.lower().strip() for s in required_skills if s}
    
    matching_skills = list(cand_set.intersection(req_set))
    missing_skills = list(req_set.difference(cand_set))
    
    # Simple percentage overlap
    score = (len(matching_skills) / len(req_set)) * 100.0
    
    # Capitalize matching/missing skills back based on input casing for display
    display_matching = []
    display_missing = []
    
    for s in required_skills:
        if s.lower().strip() in matching_skills:
            display_matching.append(s)
        else:
            display_missing.append(s)
            
    return round(score, 2), {
        "matching_skills": display_matching,
        "missing_skills": display_missing
    }

async def process_and_ingest_resume(
    db: Session,
    campaign_id: int,
    file_path: str
) -> Candidate:
    """
    Processes and ingests an uploaded resume file:
    1. Extracts text from PDF/Word doc.
    2. Uses AI (Gemini/Groq) to parse structured fields (education, skills, etc.).
    3. Generates vector embeddings for candidate summary and skills (concentrated context).
    4. Calculates initial matching score based on job campaign requirements.
    5. Saves Candidate record and embedding to SQLite/PostgreSQL.
    6. Indexes vector embedding in Qdrant collection with payload (if online).
    """
    # 1. Verify job campaign exists
    job = db.query(Job).filter(Job.id == campaign_id).first()
    if not job:
        raise ValueError(f"Job Campaign with ID {campaign_id} does not exist.")
        
    # 2. Extract plain text
    logger.info(f"Extracting text from: {file_path}")
    raw_text = extract_text(file_path)
    
    # 3. Call structured parser (Gemini/Groq/Fallback) with retry
    logger.info("Parsing resume text using AI service...")
    parsed_data = await retry_with_backoff(parse_resume_text_with_gemini, raw_text)
    
    # 4. Perform initial matching score check
    skills_list = parsed_data.get("skills", [])
    req_skills = job.required_skills or []
    initial_score, match_details = calculate_initial_score(skills_list, req_skills)
    
    # 5. Initialize Candidate database record
    candidate = Candidate(
        campaign_id=campaign_id,
        full_name=parsed_data.get("full_name"),
        email=parsed_data.get("email"),
        phone=parsed_data.get("phone"),
        linkedin=parsed_data.get("linkedin"),
        github=parsed_data.get("github"),
        education=parsed_data.get("education"),
        experience=parsed_data.get("experience"),
        projects=parsed_data.get("projects"),
        skills=parsed_data.get("skills"),
        certifications=parsed_data.get("certifications"),
        summary=parsed_data.get("summary"),
        raw_text=raw_text,
        resume_file_path=file_path,
        score=initial_score,
        match_details=match_details,
        status="Pending",
        embedding_status="RUNNING"
    )
    
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    
    # 6. Generate vector embedding using polymorphic manager
    logger.info("Generating candidate text embedding...")
    try:
        from backend.app.services.intelligence.summary_builder import build_standardized_profile
        embed_text = build_standardized_profile(candidate)
        
        manager = EmbeddingManager()
        vector, metadata = await retry_with_backoff(manager.get_embedding, embed_text)
        candidate.embedding = vector
        candidate.embedding_status = "COMPLETED"
        candidate.embedding_metadata = metadata
        db.commit()
        db.refresh(candidate)
        
        # 8. Index vector in Qdrant with payload details
        logger.info("Indexing vector in Qdrant vector database...")
        await upsert_vector_to_qdrant(campaign_id, candidate, vector)
        
    except Exception as emb_err:
        logger.error(f"Failed to generate or index candidate embedding: {emb_err}")
        candidate.embedding_status = "FAILED"
        db.commit()
        
    logger.info(f"Successfully ingested candidate: {candidate.full_name} (ID: {candidate.id})")
    return candidate
