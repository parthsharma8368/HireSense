"""
Stage 5: Database & History Persistence Service

Persists candidate evaluation data in Supabase PostgreSQL:
- 'candidates' table update
- Immutable telemetry record in 'ai_generation_logs'
- Security audit log entry in 'audit_events'
"""
import logging
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.app.models.candidate import Candidate
from backend.app.models.ai_generation_log import AIGenerationLog
from backend.app.services.intelligence.prompt_service import log_audit_event

logger = logging.getLogger(__name__)


def persist_ai_analysis_results(
    db: Session,
    candidate: Candidate,
    parsed_data: Dict[str, Any],
    telemetry: Dict[str, Any],
    overall_score: float,
    match_details: Dict[str, Any],
    profile: Dict[str, Any],
    confidence_metrics: Dict[str, Any],
    text_hash: str
) -> Candidate:
    """
    Saves candidate intelligence, generation log, and audit event into PostgreSQL.
    """
    # 1. Update candidate record
    candidate.score = overall_score
    candidate.match_details = match_details
    candidate.candidate_profile = profile
    candidate.confidence_metrics = confidence_metrics
    candidate.resume_hash = text_hash
    candidate.processing_stage = "Completed"
    candidate.status = "Pending"
    candidate.embedding_status = "COMPLETED"

    meta_dict = dict(candidate.embedding_metadata or {})
    meta_dict.update(telemetry)
    candidate.embedding_metadata = meta_dict

    db.add(candidate)
    db.commit()
    db.refresh(candidate)

    # 2. Store immutable AI generation history log
    try:
        gen_log = AIGenerationLog(
            candidate_id=candidate.id,
            job_id=candidate.campaign_id,
            provider=telemetry.get("provider", "Groq"),
            model=telemetry.get("model", "llama-3.3-70b-versatile"),
            prompt_version=telemetry.get("prompt_version", "v2.5_production"),
            generation_source=telemetry.get("generation_source", "LLM"),
            prompt_hash=telemetry.get("prompt_hash"),
            resume_hash=text_hash,
            job_hash=telemetry.get("job_hash"),
            processing_time_ms=telemetry.get("processing_time_ms", 0.0),
            prompt_tokens=telemetry.get("prompt_tokens", 0),
            completion_tokens=telemetry.get("completion_tokens", 0),
            total_tokens=telemetry.get("total_tokens", 0),
            estimated_cost=telemetry.get("estimated_cost", 0.0),
            retry_count=telemetry.get("retry_count", 0),
            status=telemetry.get("status", "COMPLETED"),
            response_json=parsed_data
        )
        db.add(gen_log)
        db.commit()
        logger.info(f"[Stage5 Persistence] Generation log saved (ID: {gen_log.generation_id})")
    except Exception as e:
        db.rollback()
        logger.warning(f"[Stage5 Persistence] Failed to store generation log: {e}")

    # 3. Log audit event
    log_audit_event(
        db,
        user_id=None,
        action="ai.resume_analysis",
        resource=f"candidate:{candidate.id}",
        metadata={"campaign_id": candidate.campaign_id, "score": overall_score, "source": telemetry.get("generation_source")}
    )

    return candidate
