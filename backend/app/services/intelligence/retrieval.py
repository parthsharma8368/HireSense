import httpx
import logging
import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session
from backend.app.core.config import settings
from backend.app.models.candidate import Candidate

logger = logging.getLogger(__name__)

def calculate_total_experience(experience_data: Optional[List[Dict[str, Any]]]) -> float:
    """
    Helper to calculate total experience years from structured resume experience list.
    """
    if not experience_data:
        return 0.0
    total = 0.0
    for exp in experience_data:
        try:
            years = float(exp.get("years", 0))
            if years > 0:
                total += years
        except (ValueError, TypeError):
            continue
    return round(total, 2)

async def is_qdrant_available() -> bool:
    if not settings.QDRANT_HOST:
        return False
    try:
        url = f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}/healthz"
        async with httpx.AsyncClient(timeout=1.0) as client:
            resp = await client.get(url)
            return resp.status_code == 200
    except Exception:
        return False

async def initialize_qdrant_collection(collection_name: str) -> bool:
    if not await is_qdrant_available():
        return False
    url = f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}/collections/{collection_name}"
    headers = {"api-key": settings.QDRANT_API_KEY} if settings.QDRANT_API_KEY else {}

    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                return True
            create_payload = {
                "vectors": {"size": 768, "distance": "Cosine"}
            }
            create_resp = await client.put(url, json=create_payload, headers=headers)
            return create_resp.status_code == 200
    except Exception as e:
        logger.error(f"Failed to initialize Qdrant collection: {e}")
        return False

async def upsert_vector_to_qdrant(
    campaign_id: int,
    candidate: Candidate,
    vector: List[float]
) -> bool:
    """
    Indexes the candidate vector and injects structured metadata payload into Qdrant.
    """
    collection_name = f"campaign_{campaign_id}"
    if not await initialize_qdrant_collection(collection_name):
        return False
        
    url = f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}/collections/{collection_name}/points?wait=true"
    headers = {"api-key": settings.QDRANT_API_KEY} if settings.QDRANT_API_KEY else {}
    
    total_exp = calculate_total_experience(candidate.experience)
    
    payload = {
        "points": [
            {
                "id": candidate.id,
                "vector": vector,
                "payload": {
                    "candidate_id": candidate.id,
                    "campaign_id": campaign_id,
                    "skills": candidate.skills or [],
                    "experience_years": total_exp,
                    "full_name": candidate.full_name or ""
                }
            }
        ]
    }
    
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.put(url, json=payload, headers=headers)
            return resp.status_code == 200
    except Exception as e:
        logger.error(f"Failed to upsert vector to Qdrant: {e}")
        return False

async def search_qdrant_vectors(
    collection_name: str,
    query_vector: List[float],
    min_experience: Optional[float] = None,
    limit: int = 50
) -> List[Tuple[int, float]]:
    """
    Performs cosine similarity search using Qdrant with pre-filtering payloads.
    """
    url = f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}/collections/{collection_name}/points/search"
    headers = {"api-key": settings.QDRANT_API_KEY} if settings.QDRANT_API_KEY else {}
    
    # 1. Build pre-filtering parameters
    filter_must = []
    if min_experience is not None:
        filter_must.append({
            "key": "experience_years",
            "range": {"gte": min_experience}
        })
        
    payload = {
        "vector": query_vector,
        "limit": limit,
        "with_payload": True,
        "with_vector": False
    }
    
    if filter_must:
        payload["filter"] = {"must": filter_must}
        
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code != 200:
                logger.error(f"Qdrant Search API failed with code {resp.status_code}: {resp.text}")
                return []
            results = resp.json().get("result", [])
            return [(point["id"], point["score"]) for point in results]
    except Exception as e:
        logger.error(f"Qdrant vector search failed: {e}")
        return []

def local_numpy_cosine_search(
    candidates: List[Candidate],
    query_vector: List[float],
    min_experience: Optional[float] = None,
    limit: int = 50,
    similarity_threshold: float = 0.60
) -> List[Tuple[int, float]]:
    """
    Local NumPy cosine similarity flat-scan with relational pre-filtering and score thresholds.
    """
    # 1. Apply relational metadata pre-filtering
    filtered_list = []
    for c in candidates:
        if c.embedding is None:
            continue
        if min_experience is not None:
            total_exp = calculate_total_experience(c.experience)
            if total_exp < min_experience:
                continue
        filtered_list.append(c)
        
    if not filtered_list:
        return []
        
    # 2. Vector similarities
    cand_vectors = np.array([c.embedding for c in filtered_list])
    q_vector = np.array(query_vector)
    
    dot_products = np.dot(cand_vectors, q_vector)
    cand_norms = np.linalg.norm(cand_vectors, axis=1)
    q_norm = np.linalg.norm(q_vector)
    
    if q_norm == 0:
        return []
        
    cand_norms[cand_norms == 0] = 1.0
    similarities = dot_products / (cand_norms * q_norm)
    
    results = []
    for i, c in enumerate(filtered_list):
        score = float(similarities[i])
        # Skip results below the absolute similarity threshold
        if score < similarity_threshold:
            continue
        # Convert range [-1.0, 1.0] to a readable percentage [0, 100]
        normalized_score = round(((score + 1.0) / 2.0) * 100.0, 2)
        results.append((c.id, normalized_score))
        
    results.sort(key=lambda x: x[1], reverse=True)
    return results[:limit]

async def retrieve_candidates(
    db: Session,
    campaign_id: int,
    query_vector: List[float],
    min_experience: Optional[float] = None,
    limit: int = 50,
    similarity_threshold: float = 0.60
) -> List[Tuple[int, float]]:
    """
    Main retrieval orchestrator: tries pre-filtered Qdrant search,
    falling back to NumPy with matching criteria and thresholds.
    """
    collection_name = f"campaign_{campaign_id}"
    
    # 1. Try Qdrant search
    if await is_qdrant_available():
        logger.info("Executing metadata pre-filtered vector search in Qdrant...")
        qdrant_results = await search_qdrant_vectors(
            collection_name,
            query_vector,
            min_experience=min_experience,
            limit=limit
        )
        if qdrant_results:
            results = []
            for cid, score in qdrant_results:
                # Filter by similarity threshold
                if score < similarity_threshold:
                    continue
                # Normalize Qdrant similarity score to percentage
                normalized_score = round(score * 100.0, 2)
                results.append((cid, normalized_score))
            return results

    # 2. Local fallback matrix multiply scan
    logger.info("Qdrant unavailable or empty. Performing pre-filtered NumPy scan.")
    candidates = db.query(Candidate).filter(Candidate.campaign_id == campaign_id).all()
    return local_numpy_cosine_search(
        candidates,
        query_vector,
        min_experience=min_experience,
        limit=limit,
        similarity_threshold=similarity_threshold
    )
