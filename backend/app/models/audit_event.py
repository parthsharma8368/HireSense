"""
AuditEvent — System Security & Operations Audit Trail

Logs every critical recruiter and system action (resume uploads, AI generations,
candidate evaluations, report exports, model configuration changes).
"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, JSON, DateTime, ForeignKey
from backend.app.core.database import Base


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String, index=True, nullable=False)    # e.g., "resume.upload", "ai.generate", "candidate.evaluate"
    resource = Column(String, nullable=True)               # e.g., "candidate:42", "job:3"
    metadata_json = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
