"""
AI Cache Service — Deterministic SHA-256 Hashing & Retrieval

Implements SHA-256 fingerprinting for resume text, job descriptions, and prompt templates.
Checks the 'ai_cache' table before calling LLM providers.
Invalidates cache automatically if resume, job description, prompt version, or model changes.
"""
import hashlib
import json
import logging
from typing import Optional, Dict, Any, Tuple
from sqlalchemy.orm import Session
from backend.app.models.ai_cache import AICache

logger = logging.getLogger(__name__)


def compute_sha256(text: str) -> str:
    """Computes SHA-256 digest of normalized text."""
    clean = (text or "").strip().encode("utf-8")
    return hashlib.sha256(clean).hexdigest()


def compute_cache_key(resume_hash: str, job_hash: str, prompt_hash: str, model: str) -> str:
    """Combines digests into a deterministic unique cache key."""
    combined = f"{resume_hash}:{job_hash}:{prompt_hash}:{model}"
    return hashlib.sha256(combined.encode("utf-8")).hexdigest()


def get_cached_ai_analysis(
    db: Session,
    resume_text: str,
    job_description: str,
    prompt_template: str,
    model: str
) -> Optional[Tuple[Dict[str, Any], str]]:
    """
    Checks if a valid cached LLM output exists for this exact resume/job/prompt tuple.
    Returns (response_json, prompt_version) if hit, else None.
    """
    resume_hash = compute_sha256(resume_text)
    job_hash = compute_sha256(job_description)
    prompt_hash = compute_sha256(prompt_template)
    key = compute_cache_key(resume_hash, job_hash, prompt_hash, model)

    try:
        entry = db.query(AICache).filter(AICache.cache_key == key).first()
        if entry and entry.response_json:
            logger.info(f"[AICache] Cache HIT for key: {key[:12]}... (Model: {model})")
            return entry.response_json, entry.prompt_version
    except Exception as e:
        logger.warning(f"[AICache] Error querying cache: {e}")

    logger.info(f"[AICache] Cache MISS for key: {key[:12]}...")
    return None


def store_in_ai_cache(
    db: Session,
    resume_text: str,
    job_description: str,
    prompt_template: str,
    model: str,
    provider: str,
    prompt_version: str,
    response_json: Dict[str, Any]
) -> None:
    """
    Persists a successful LLM output to the 'ai_cache' table.
    """
    resume_hash = compute_sha256(resume_text)
    job_hash = compute_sha256(job_description)
    prompt_hash = compute_sha256(prompt_template)
    key = compute_cache_key(resume_hash, job_hash, prompt_hash, model)

    try:
        existing = db.query(AICache).filter(AICache.cache_key == key).first()
        if not existing:
            cache_record = AICache(
                cache_key=key,
                resume_hash=resume_hash,
                job_hash=job_hash,
                prompt_hash=prompt_hash,
                response_json=response_json,
                model_used=model,
                provider=provider,
                prompt_version=prompt_version,
            )
            db.add(cache_record)
            db.commit()
            logger.info(f"[AICache] Successfully stored cache entry: {key[:12]}")
    except Exception as e:
        db.rollback()
        logger.warning(f"[AICache] Could not store entry in cache: {e}")
