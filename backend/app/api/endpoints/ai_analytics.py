"""
Enterprise AI Observability, Telemetry & Cost Analytics Endpoints

Provides recruiters and platform administrators with real-time insight into:
- Total AI generations & model breakdown
- Token consumption & accumulated cost ($)
- Stage-by-stage processing latencies (ms)
- Success, retry, and fallback rates
- Candidate AI generation history & version comparison
"""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.core.database import get_db
from backend.app.api.deps import get_current_user
from backend.app.models.user import User
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.models.ai_generation_log import AIGenerationLog
from backend.app.services.ingestion import process_and_ingest_resume

router = APIRouter()


@router.get("/ai-metrics")
def get_ai_observability_metrics(
    campaign_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Returns real-time AI pipeline telemetry: tokens, cost ($), average latency (ms),
    success rate (%), and model breakdown.
    """
    query = db.query(AIGenerationLog)
    if campaign_id:
        # Verify campaign ownership
        job = db.query(Job).filter(Job.id == campaign_id, Job.user_id == current_user.id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Campaign not found or access denied")
        query = query.filter(AIGenerationLog.job_id == campaign_id)

    total_generations = query.count()
    if total_generations == 0:
        return {
            "total_generations": 0,
            "total_tokens_consumed": 0,
            "total_estimated_cost_usd": 0.0,
            "avg_processing_time_ms": 0.0,
            "success_rate_pct": 100.0,
            "fallback_rate_pct": 0.0,
            "cost_per_candidate_usd": 0.0,
            "models_used": {},
            "providers_used": {}
        }

    total_tokens = db.query(func.sum(AIGenerationLog.total_tokens)).scalar() or 0
    total_cost = db.query(func.sum(AIGenerationLog.estimated_cost)).scalar() or 0.0
    avg_latency = db.query(func.avg(AIGenerationLog.processing_time_ms)).scalar() or 0.0

    completed_count = query.filter(AIGenerationLog.status == "COMPLETED").count()
    fallback_count = query.filter(AIGenerationLog.status == "FALLBACK").count()

    success_rate = round((completed_count / total_generations) * 100.0, 1)
    fallback_rate = round((fallback_count / total_generations) * 100.0, 1)
    cost_per_candidate = round(total_cost / max(total_generations, 1), 4)

    return {
        "total_generations": total_generations,
        "total_tokens_consumed": total_tokens,
        "total_estimated_cost_usd": round(total_cost, 4),
        "avg_processing_time_ms": round(avg_latency, 1),
        "success_rate_pct": success_rate,
        "fallback_rate_pct": fallback_rate,
        "cost_per_candidate_usd": cost_per_candidate,
        "active_provider": "Groq",
        "primary_model": "llama-3.3-70b-versatile"
    }


@router.get("/candidates/{candidate_id}/ai-history")
def get_candidate_ai_history(
    candidate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """
    Retrieves versioned historical AI analysis logs for a candidate.
    Enables recruiters to compare previous outputs across prompt upgrades.
    """
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    job = db.query(Job).filter(Job.id == candidate.campaign_id, Job.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=403, detail="Access denied")

    logs = db.query(AIGenerationLog).filter(
        AIGenerationLog.candidate_id == candidate_id
    ).order_by(AIGenerationLog.created_at.desc()).all()

    return [
        {
            "generation_id": log.generation_id,
            "provider": log.provider,
            "model": log.model,
            "prompt_version": log.prompt_version,
            "generation_source": log.generation_source,
            "processing_time_ms": log.processing_time_ms,
            "total_tokens": log.total_tokens,
            "estimated_cost": log.estimated_cost,
            "status": log.status,
            "created_at": log.created_at.isoformat(),
            "summary": (log.response_json or {}).get("summary"),
            "score": (log.response_json or {}).get("match_details", {}).get("hybrid_score_breakdown", {}).get("skills_match_score")
        }
        for log in logs
    ]
