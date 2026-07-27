"""
PromptVersion — Enterprise Prompt Lifecycle Model

Stores versioned LLM prompt templates, provider configurations, and default models.
Enables instant prompt upgrades without code deployments.
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from backend.app.core.database import Base


class PromptVersion(Base):
    __tablename__ = "prompt_versions"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)        # e.g., "resume_parser", "interview_generator"
    version = Column(String, index=True, nullable=False)     # e.g., "v2.5_production"
    description = Column(Text, nullable=True)
    prompt_template = Column(Text, nullable=False)
    model = Column(String, default="llama-3.3-70b-versatile", nullable=False)
    provider = Column(String, default="Groq", nullable=False)
    is_active = Column(Boolean, default=True, index=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
