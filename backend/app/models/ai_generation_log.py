"""
AIGenerationLog — Immutable AI Audit & Observability Trail

Persists complete generation telemetry for every AI execution attempt:
latency, token counts, estimated cost, retry count, provider info, and output JSON.
Never overwrites historical analysis — enables full version comparison.
"""
import uuid
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, JSON, ForeignKey, DateTime
from backend.app.core.database import Base


class AIGenerationLog(Base):
    __tablename__ = "ai_generation_logs"

    id = Column(Integer, primary_key=True, index=True)
    generation_id = Column(String, default=lambda: uuid.uuid4().hex, index=True, nullable=False)
    candidate_id = Column(Integer, ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)

    provider = Column(String, nullable=False)            # e.g., Groq, OpenAI, Gemini
    model = Column(String, nullable=False)               # e.g., llama-3.3-70b-versatile
    temperature = Column(Float, default=0.0)
    prompt_version = Column(String, nullable=False)
    generation_source = Column(String, nullable=False)   # "LLM", "rule_fallback", "cache_hit"

    prompt_hash = Column(String, nullable=True)
    resume_hash = Column(String, nullable=True)
    job_hash = Column(String, nullable=True)

    processing_time_ms = Column(Float, default=0.0)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    estimated_cost = Column(Float, default=0.0)
    retry_count = Column(Integer, default=0)
    status = Column(String, default="COMPLETED", index=True) # COMPLETED, FAILED, FALLBACK

    response_json = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
