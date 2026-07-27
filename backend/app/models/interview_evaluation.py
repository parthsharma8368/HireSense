"""
InterviewEvaluation — SQLAlchemy ORM Model

Persists recruiter debrief scores and notes for each candidate-job pair.
Stored in PostgreSQL (or SQLite for dev); never in volatile frontend state.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Text, ForeignKey, DateTime, JSON
)
from sqlalchemy.orm import relationship
from backend.app.core.database import Base


class InterviewEvaluation(Base):
    __tablename__ = "interview_evaluations"

    id = Column(Integer, primary_key=True, index=True)

    # Foreign keys
    candidate_id = Column(Integer, ForeignKey("candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    campaign_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    recruiter_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    # Recruiter debrief ratings (1-5 scale)
    technical_rating = Column(Float, default=0.0, nullable=False)
    communication_rating = Column(Float, default=0.0, nullable=False)
    problem_solving_rating = Column(Float, default=0.0, nullable=False)

    # Composite recommendation
    overall_recommendation = Column(String, default="Not Evaluated", nullable=False)
    # Allowed values: "Strong Recommend", "Recommend", "Consider", "Reject", "Not Evaluated"

    # Free-text recruiter notes
    recruiter_notes = Column(Text, nullable=True)

    # Optional: per-question ratings stored as JSON
    # {"question_id": {"rating": 4, "note": "strong answer"}}
    question_ratings = Column(JSON, nullable=True, default=dict)

    # Audit timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    candidate = relationship("Candidate", backref="evaluations")
    campaign = relationship("Job", backref="evaluations")
