"""
AICache — Deterministic AI Output Cache

Caches structured LLM outputs indexed by SHA-256 hashes of
(resume_text + job_description + prompt_template + model).
Prevents expensive redundant LLM calls when processing identical resumes.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, JSON, DateTime
from backend.app.core.database import Base


class AICache(Base):
    __tablename__ = "ai_cache"

    id = Column(Integer, primary_key=True, index=True)
    cache_key = Column(String, unique=True, index=True, nullable=False) # sha256(resume_hash + job_hash + prompt_hash + model)
    resume_hash = Column(String, index=True, nullable=False)
    job_hash = Column(String, index=True, nullable=False)
    prompt_hash = Column(String, index=True, nullable=False)
    
    response_json = Column(JSON, nullable=False)
    model_used = Column(String, nullable=False)
    provider = Column(String, nullable=False)
    prompt_version = Column(String, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
