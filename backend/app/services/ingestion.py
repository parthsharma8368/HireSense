"""
Resume Ingestion Pipeline — HireSense AI

Processes uploaded resume files through the full Candidate Intelligence Pipeline:
1. File Validation
2. Text Extraction (PyMuPDF / python-docx)
3. AI Parsing (Groq LLM)
4. Skills & Quality Scoring
5. Vector Embeddings
6. Candidate Ranking
7. Executive Summary Generation
"""
import os
import asyncio
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.services.parser import extract_text
from backend.app.services.ai_parser import (
    parse_resume_text_with_gemini,
    generate_candidate_suitability_summary_with_llm,
)
from backend.app.services.intelligence.embeddings_provider import EmbeddingManager
from backend.app.services.intelligence.retrieval import upsert_vector_to_qdrant
from backend.app.services.intelligence.profile_generator import (
    evaluate_technology_depth,
    evaluate_resume_quality,
    generate_candidate_profile,
)

logger = logging.getLogger(__name__)


async def retry_with_backoff(coro_fn, *args, max_attempts: int = 3, base_delay: float = 1.0, **kwargs):
    """
    Retries an async coroutine function with exponential backoff on exception.
    """
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            return await coro_fn(*args, **kwargs)
        except Exception as e:
            last_exc = e
            if attempt < max_attempts:
                delay = base_delay * (2 ** (attempt - 1))
                logger.warning(f"Attempt {attempt}/{max_attempts} failed: {e}. Retrying in {delay:.1f}s...")
                await asyncio.sleep(delay)
            else:
                logger.error(f"All {max_attempts} attempts failed. Last error: {e}")
    raise last_exc


def add_timeline_event(candidate: Candidate, event_title: str, details: str):
    """
    Appends a structured event to candidate timeline events history.
    """
    events = list(candidate.timeline_events or [])
    events.append({
        "event": event_title,
        "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
        "details": details
    })
    candidate.timeline_events = events


from backend.app.services.parser import extract_text, extract_text_from_bytes
from backend.app.core.supabase import upload_resume_to_supabase

from backend.app.services.pipeline.stage1_hashing import compute_text_sha256, check_duplicate_candidate
from backend.app.services.pipeline.stage2_extraction import extract_and_validate_resume_text
from backend.app.services.pipeline.stage3_intelligence import execute_ai_resume_analysis
from backend.app.services.pipeline.stage4_scoring import compute_candidate_scoring_and_confidence
from backend.app.services.pipeline.stage5_persistence import persist_ai_analysis_results

async def process_and_ingest_resume(
    db: Session,
    campaign_id: int,
    file_path: str,
    file_bytes: Optional[bytes] = None,
    original_filename: Optional[str] = None,
    force_regenerate: bool = False,
) -> Candidate:
    """
    Processes and ingests an uploaded resume file through the Enterprise Modular AI Pipeline.
    Stores binary assets in Supabase Storage and evaluation data in Supabase PostgreSQL.
    """
    # 1. Verify job campaign exists
    job = db.query(Job).filter(Job.id == campaign_id).first()
    if not job:
        raise ValueError(f"Job Campaign with ID {campaign_id} does not exist.")

    # Stage 2: Parse JD description into structured requirements if not cached yet
    if not job.custom_weightage or "_parsed_requirements" not in job.custom_weightage:
        from backend.app.services.ai_parser import parse_job_description_with_llm
        from sqlalchemy.orm.attributes import flag_modified
        logger.info(f"Parsing and caching JD requirements for job ID {job.id}...")
        parsed_jd = await parse_job_description_with_llm(job.description or job.title)
        if not job.custom_weightage:
            job.custom_weightage = {}
        job.custom_weightage["_parsed_requirements"] = parsed_jd
        flag_modified(job, "custom_weightage")
        db.commit()

    display_name = original_filename or os.path.basename(file_path)

    # Stage 1 & 2: Extract text & calculate SHA-256 hash
    raw_text, ocr_quality, contact_fallback = extract_and_validate_resume_text(
        file_bytes=file_bytes, file_path=file_path, filename=display_name
    )
    text_hash = compute_text_sha256(raw_text)

    # Upload file to Supabase Storage 'resumes' bucket
    storage_url = file_path
    if file_bytes:
        try:
            mime = "application/pdf" if display_name.lower().endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            _, storage_url = upload_resume_to_supabase(file_bytes, display_name, campaign_id, mime)
        except Exception as st_err:
            logger.warning(f"Supabase storage upload fallback note: {st_err}")
    elif os.path.exists(file_path):
        try:
            with open(file_path, "rb") as f:
                content = f.read()
            mime = "application/pdf" if file_path.lower().endswith(".pdf") else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            _, storage_url = upload_resume_to_supabase(content, display_name, campaign_id, mime)
        except Exception as st_err:
            logger.warning(f"Supabase storage upload fallback note: {st_err}")

    # Create Candidate record
    candidate = Candidate(
        campaign_id=campaign_id,
        full_name="Parsing in progress...",
        resume_file_path=storage_url,
        resume_hash=text_hash,
        raw_text=raw_text,
        processing_stage="File Validation",
        status="Pending",
        embedding_status="RUNNING",
        timeline_events=[]
    )
    add_timeline_event(candidate, "Resume Uploaded", f"Uploaded to Supabase Storage: {display_name}")
    db.add(candidate)
    db.commit()
    db.refresh(candidate)

    try:
        # Build Job Description context
        if job.description and len(job.description.strip()) > 50:
            job_desc_str = job.description
        else:
            job_desc_str = (
                f"Job Title: {job.title}\n"
                f"Company: {job.company}\n"
                f"Department: {job.department or 'Engineering'}\n"
                f"Required Skills: {', '.join(job.required_skills or [])}\n"
                f"Preferred Skills: {', '.join(job.preferred_skills or [])}\n"
                f"Minimum Experience: {job.experience_years} years\n"
                f"Location: {job.location or 'Remote'}\n"
            )

        # Stage 3: Structured AI Analysis (Cache → Provider → Fallback)
        candidate.processing_stage = "Parsing"
        add_timeline_event(candidate, "AI Pipeline Execution", "Invoking Multi-Model Intelligence Engine")
        db.commit()

        parsed_data, telemetry = await execute_ai_resume_analysis(
            db, raw_text, job_desc_str, force_regenerate=force_regenerate
        )

        # Populate Candidate Structured Fields
        parsed_name = parsed_data.get("full_name", "")
        if parsed_name and parsed_name not in ("Not found in resume", "Parsing in progress..."):
            candidate.full_name = parsed_name
        else:
            candidate.full_name = "Unknown Candidate"

        candidate.email = parsed_data.get("email") or contact_fallback.get("email")
        candidate.phone = parsed_data.get("phone") or contact_fallback.get("phone")
        candidate.linkedin = parsed_data.get("linkedin")
        candidate.github = parsed_data.get("github")
        candidate.portfolio = parsed_data.get("portfolio")
        candidate.education = parsed_data.get("education", [])
        candidate.experience = parsed_data.get("experience", [])
        candidate.projects = parsed_data.get("projects", [])
        candidate.skills = parsed_data.get("skills", [])
        candidate.categorized_skills = parsed_data.get("categorized_skills")
        candidate.certifications = parsed_data.get("certifications", [])
        candidate.achievements = parsed_data.get("achievements", [])
        candidate.publications = parsed_data.get("publications", [])
        candidate.summary = parsed_data.get("summary")
        candidate.interview_kit = parsed_data.get("interview_kit")

        candidate.email = parsed_data.get("email")
        candidate.phone = parsed_data.get("phone")
        candidate.linkedin = parsed_data.get("linkedin")
        candidate.github = parsed_data.get("github")
        candidate.portfolio = parsed_data.get("portfolio")
        candidate.education = parsed_data.get("education", [])
        candidate.experience = parsed_data.get("experience", [])
        candidate.projects = parsed_data.get("projects", [])
        candidate.skills = parsed_data.get("skills", [])
        candidate.categorized_skills = parsed_data.get("categorized_skills")
        candidate.certifications = parsed_data.get("certifications", [])
        candidate.achievements = parsed_data.get("achievements", [])
        candidate.publications = parsed_data.get("publications", [])
        candidate.languages = parsed_data.get("languages", ["English"])
        candidate.summary = parsed_data.get("summary")
        candidate.interview_kit = parsed_data.get("interview_kit")

        # Calculate total experience years
        exp_list = parsed_data.get("experience", [])
        exp_years = sum([float(e.get("years", 1.0)) for e in exp_list]) if exp_list else 0.0
        candidate.experience_years = round(exp_years, 1)

        add_timeline_event(candidate, "Resume Parsed", f"Extracted profile for: {candidate.full_name}")

        # Stage 4: Extracting Skills & Intelligence Engine
        candidate.processing_stage = "Extracting Skills"
        db.commit()

        candidate.technology_depth = evaluate_technology_depth(
            candidate.skills, candidate.projects, candidate.experience
        )
        candidate.resume_quality = evaluate_resume_quality(candidate)

        # Stage 5: Generating Embeddings
        candidate.processing_stage = "Generating Embeddings"
        db.commit()

        try:
            from backend.app.services.intelligence.summary_builder import build_standardized_profile
            embed_text = build_standardized_profile(candidate)
            manager = EmbeddingManager()
            vector, metadata = await retry_with_backoff(manager.get_embedding, embed_text)
            meta_info = parsed_data.get("meta", {})
            metadata_dict = dict(metadata or {})
            metadata_dict.update({
                "model_used": meta_info.get("model_used", "llama-3.3-70b-versatile"),
                "provider": meta_info.get("provider", "Groq"),
                "prompt_version": "v2.5_production",
                "generation_source": meta_info.get("source", "LLM"),
                "generation_timestamp": datetime.utcnow().isoformat(),
                "generation_status": "COMPLETED",
            })
            candidate.embedding = vector
            candidate.embedding_status = "COMPLETED"
            candidate.embedding_metadata = metadata_dict
            await upsert_vector_to_qdrant(campaign_id, candidate, vector)
            add_timeline_event(candidate, "Vector Embeddings Generated", "Indexed in Qdrant")
        except Exception as emb_err:
            logger.error(f"Embedding failed: {emb_err}")
            candidate.embedding_status = "FAILED"

        # Stage 4: Scoring Candidate & Category Confidence Evaluation
        candidate.processing_stage = "Scoring Candidate"
        db.commit()

        overall_score, match_details, profile, confidence_metrics = compute_candidate_scoring_and_confidence(
            candidate, job, parsed_data, ocr_quality
        )
        add_timeline_event(candidate, "Candidate Ranked", f"Match score: {overall_score}%")

        # Stage 5: Persistence to PostgreSQL & History Trail
        candidate.processing_stage = "Persisting Analysis"
        db.commit()

        candidate = persist_ai_analysis_results(
            db=db,
            candidate=candidate,
            parsed_data=parsed_data,
            telemetry=telemetry,
            overall_score=overall_score,
            match_details=match_details,
            profile=profile,
            confidence_metrics=confidence_metrics,
            text_hash=text_hash
        )

        logger.info(f"✅ Enterprise AI Pipeline completed for: {candidate.full_name} (ID: {candidate.id})")
        return candidate

    except Exception as e:
        logger.error(f"❌ Pipeline failed for {file_path}: {e}", exc_info=True)
        candidate.processing_stage = "Failed"
        candidate.status = "Failed"
        candidate.embedding_status = "FAILED"
        add_timeline_event(candidate, "Processing Failed", str(e))
        db.commit()
        raise e
