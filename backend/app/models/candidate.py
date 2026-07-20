from sqlalchemy import Column, Integer, String, Text, Float, JSON, ForeignKey
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    
    # Contact Details
    full_name = Column(String, index=True, nullable=True)
    email = Column(String, index=True, nullable=True)
    phone = Column(String, nullable=True)
    linkedin = Column(String, nullable=True)
    github = Column(String, nullable=True)
    
    # Structured resume categories
    education = Column(JSON, nullable=True)      # [{"school": "", "degree": "", "cgpa": 8.5}]
    experience = Column(JSON, nullable=True)     # [{"company": "", "role": "", "years": 2.0}]
    projects = Column(JSON, nullable=True)       # [{"title": "", "description": ""}]
    skills = Column(JSON, nullable=True)         # ["Python", "FastAPI"]
    certifications = Column(JSON, nullable=True) # ["AWS Cloud Practitioner"]
    
    # AI generated / parsed outputs
    summary = Column(Text, nullable=True)
    raw_text = Column(Text, nullable=True)        # Pure text extracted from PDF/Word doc
    embedding = Column(JSON, nullable=True)       # Vector embedding representation (768 floats)
    embedding_status = Column(String, default="PENDING") # PENDING, RUNNING, COMPLETED, FAILED
    embedding_metadata = Column(JSON, nullable=True)     # Model name, dimension, version info
    resume_file_path = Column(String, nullable=True)
    
    # Evaluation states
    score = Column(Float, default=0.0)
    match_details = Column(JSON, nullable=True)  # {"matching_skills": [], "missing_skills": []}
    status = Column(String, default="Pending")    # Pending, Shortlisted, Rejected, Hold

    # Relationships
    campaign = relationship("Job", backref="candidates")
