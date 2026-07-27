from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, JSON, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from backend.app.core.database import Base

class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    
    # Contact & Profile Details
    full_name = Column(String, index=True, nullable=True)
    email = Column(String, index=True, nullable=True)
    phone = Column(String, nullable=True)
    linkedin = Column(String, nullable=True)
    github = Column(String, nullable=True)
    portfolio = Column(String, nullable=True)
    
    # Structured resume categories
    education = Column(JSON, nullable=True)          # [{"school": "", "degree": "", "field_of_study": "", "cgpa": ""}]
    experience = Column(JSON, nullable=True)         # [{"company": "", "role": "", "years": 2.0, "description": ""}]
    projects = Column(JSON, nullable=True)           # [{"title": "", "description": "", "technologies": [], "impact": "", "github": "", "link": ""}]
    skills = Column(JSON, nullable=True)             # ["Python", "FastAPI"]
    categorized_skills = Column(JSON, nullable=True) # {"languages": [], "frameworks": [], "databases": [], "cloud": [], "ai_ml": [], "devops": [], "tools": [], "soft_skills": []}
    certifications = Column(JSON, nullable=True)     # ["AWS Certified Cloud Practitioner"]
    achievements = Column(JSON, nullable=True)        # ["Hackathon Winner"]
    publications = Column(JSON, nullable=True)        # ["IEEE Paper on NLP"]
    languages = Column(JSON, nullable=True)           # ["English", "Hindi"]
    
    # AI generated / parsed outputs
    summary = Column(Text, nullable=True)
    experience_years = Column(Float, default=0.0)
    interview_kit = Column(JSON, nullable=True)
    raw_text = Column(Text, nullable=True)            # Pure text extracted from PDF/Word doc
    embedding = Column(JSON, nullable=True)           # Vector embedding representation (768 floats)
    embedding_status = Column(String, default="PENDING") # PENDING, RUNNING, COMPLETED, FAILED
    embedding_metadata = Column(JSON, nullable=True)  # Model name, dimension, version info
    resume_file_path = Column(String, nullable=True)
    resume_hash = Column(String, index=True, nullable=True)     # SHA-256 hash of extracted resume text
    confidence_metrics = Column(JSON, nullable=True)           # {"skills": 0.95, "experience": 0.90, "education": 0.92, "projects": 0.88, "overall": 0.91}
    
    # Candidate Intelligence & Evaluation Engine
    score = Column(Float, default=0.0, index=True)
    match_details = Column(JSON, nullable=True)      # Hybrid score breakdown & rationale
    technology_depth = Column(JSON, nullable=True)   # [{"tech": "Python", "stars": 5, "reasoning": "..."}]
    resume_quality = Column(JSON, nullable=True)     # {"score": 92.0, "ats_score": 90.0, "suggestions": [], "strengths": []}
    candidate_profile = Column(JSON, nullable=True)  # {"professional_summary": "", "hiring_probability": 0.88, "candidate_category": "Excellent Match"}
    processing_stage = Column(String, default="Pending") # Pending, File Validation, Parsing, Extracting Skills, Generating Embeddings, Scoring Candidate, Completed, Failed
    timeline_events = Column(JSON, default=list)      # [{"event": "Resume Uploaded", "timestamp": "...", "details": "..."}]
    status = Column(String, default="Pending", index=True)        # Pending, Shortlisted, Rejected, Hold

    # ATS Workflow Engine & Collaboration
    ats_stage = Column(String, default="Applied")     # Applied, Resume Uploaded, AI Screening, Shortlisted, Technical Interview, Hiring Manager Interview, HR Interview, Offer Extended, Hired, Rejected
    notes = Column(JSON, default=list)                # [{"id": "...", "text": "...", "author": "...", "created_at": "..."}]
    comments = Column(JSON, default=list)             # [{"id": "...", "text": "...", "author": "...", "created_at": "..."}]
    assigned_recruiter = Column(String, nullable=True)
    assigned_hiring_manager = Column(String, nullable=True)

    # Audit timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    campaign = relationship("Job", backref="candidates")
