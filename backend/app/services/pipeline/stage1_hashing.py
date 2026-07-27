"""
Stage 1: Hashing & Duplicate Detection Service

Computes SHA-256 digests of resume files and text strings.
Performs pre-ingestion check to identify duplicate candidates based on:
- Resume text SHA-256 hash
- Candidate email
- Candidate phone
"""
import hashlib
import logging
from typing import Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from backend.app.models.candidate import Candidate

logger = logging.getLogger(__name__)


def compute_file_sha256(file_bytes: bytes) -> str:
    """Computes SHA-256 hash of raw binary file bytes."""
    return hashlib.sha256(file_bytes).hexdigest()


def compute_text_sha256(text: str) -> str:
    """Computes SHA-256 hash of normalized text string."""
    return hashlib.sha256((text or "").strip().encode("utf-8")).hexdigest()


def check_duplicate_candidate(
    db: Session,
    campaign_id: int,
    text_hash: str,
    email: Optional[str] = None,
    phone: Optional[str] = None
) -> Tuple[bool, Optional[int], str]:
    """
    Checks if an identical candidate already exists in the same job campaign.
    Returns Tuple[is_duplicate, existing_candidate_id, match_reason].
    """
    if not campaign_id:
        return False, None, ""

    # 1. Exact text hash match
    match_hash = db.query(Candidate).filter(
        Candidate.campaign_id == campaign_id,
        Candidate.resume_hash == text_hash
    ).first()
    if match_hash:
        return True, match_hash.id, f"Identical resume content (SHA-256: {text_hash[:8]}...)"

    # 2. Email match
    if email and len(email.strip()) > 3:
        match_email = db.query(Candidate).filter(
            Candidate.campaign_id == campaign_id,
            Candidate.email == email.strip()
        ).first()
        if match_email:
            return True, match_email.id, f"Matching email address ({email})"

    # 3. Phone match
    if phone and len(phone.strip()) > 6:
        match_phone = db.query(Candidate).filter(
            Candidate.campaign_id == campaign_id,
            Candidate.phone == phone.strip()
        ).first()
        if match_phone:
            return True, match_phone.id, f"Matching phone number ({phone})"

    return False, None, ""
