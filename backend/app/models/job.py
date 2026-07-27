from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, JSON, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, index=True, nullable=False)
    company = Column(String, index=True, nullable=False)
    department = Column(String, nullable=True)
    experience_years = Column(Integer, default=0)
    min_cgpa = Column(Float, default=0.0)
    required_skills = Column(JSON, nullable=True)  # List of strings: ["Python", "FastAPI"]
    preferred_skills = Column(JSON, nullable=True) # List of strings: ["Docker", "Kubernetes"]
    education_requirements = Column(Text, nullable=True)
    location = Column(String, nullable=True)
    salary = Column(String, nullable=True)
    employment_type = Column(String, default="Full-time") # Full-time, Internship, etc.
    custom_weightage = Column(JSON, nullable=True) 
    # Example weightage: {"skills": 0.4, "experience": 0.3, "education": 0.2, "projects": 0.1}
    description = Column(Text, nullable=True)

    # Audit timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    owner = relationship("User", backref="jobs")
