import logging
from typing import List, Tuple, Optional
from sqlalchemy.orm import Session
from backend.app.models.candidate import Candidate
from backend.app.services.intelligence.retrieval import (
    retrieve_candidates,
    upsert_vector_to_qdrant as new_upsert
)

logger = logging.getLogger(__name__)

async def upsert_vector_to_qdrant(collection_name: str, point_id: int, vector: List[float]) -> bool:
    """
    Deprecated backwards-compatible wrapper for ingestion.py calls.
    """
    # Try parsing campaign_id from collection_name 'campaign_X'
    try:
        campaign_id = int(collection_name.replace("campaign_", ""))
    except Exception:
        campaign_id = 1
        
    # We run ingestion dynamically
    from backend.app.core.database import SessionLocal
    with SessionLocal() as db:
        candidate = db.query(Candidate).filter(Candidate.id == point_id).first()
        if not candidate:
            return False
        return await new_upsert(campaign_id, candidate, vector)

async def search_candidates_by_vector(
    db: Session,
    campaign_id: int,
    query_vector: List[float],
    limit: int = 50
) -> List[Tuple[int, float]]:
    """
    Deprecated backwards-compatible wrapper.
    """
    return await retrieve_candidates(db, campaign_id, query_vector, limit=limit)
