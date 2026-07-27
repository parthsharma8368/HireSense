"""
Enterprise Prompt Versioning & Security Audit Service

Manages dynamic prompt templates stored in the 'prompt_versions' database table.
Allows instant prompt upgrades without backend code deploys.
Provides security audit logging for all critical platform actions.
"""
import logging
from typing import Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session
from backend.app.models.prompt_version import PromptVersion
from backend.app.models.audit_event import AuditEvent
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

DEFAULT_RESUME_PARSER_PROMPT = """You are an enterprise-grade AI Resume Intelligence Parser for HireSense AI.

Your task is to analyze the candidate's resume text and generate a COMPLETE, STRUCTURED JSON response.

ABSOLUTE RULES:
1. DO NOT HALLUCINATE. Use actual evidence from resume.
2. full_name MUST be the candidate's actual name from the resume header.
3. verified_strengths must cite specific projects, companies, or tools from THIS resume.
4. qualification_gaps must compare resume content against the Target Job Description below.
5. candidate_specific_questions must reference exact project titles and tools found in this resume.

TARGET JOB DESCRIPTION:
{job_description}

Return ONLY valid JSON matching this exact schema:
{
  "full_name": "string",
  "first_name": "string",
  "last_name": "string",
  "email": "string or null",
  "phone": "string or null",
  "linkedin": "string or null",
  "github": "string or null",
  "portfolio": "string or null",
  "education": [{"school": "string", "degree": "string", "field_of_study": "string", "cgpa": "string or null"}],
  "experience": [{"company": "string", "role": "string", "years": 1.5, "description": "string", "technologies": ["string"]}],
  "projects": [{"title": "string", "description": "string", "technologies": ["string"]}],
  "skills": ["string"],
  "categorized_skills": {"programming_languages": [], "frameworks": [], "databases": [], "cloud": [], "ai_ml": [], "devops": [], "tools": [], "soft_skills": []},
  "certifications": ["string"],
  "achievements": ["string"],
  "summary": "string — candidate-specific summary",
  "candidate_profile": {
    "candidate_category": "Excellent Match | Good Match | Average Match | Low Match",
    "hiring_probability": 0.85,
    "confidence_score": 0.90,
    "professional_summary": "string",
    "verified_strengths": [{"strength": "string", "evidence": "string"}],
    "qualification_gaps": [{"gap": "string", "explanation": "string"}],
    "risk_factors": ["string"],
    "recruiter_recommendation": "string"
  },
  "interview_kit": {
    "general_questions": [{"id": 1, "category": "string", "question": "string", "reasoning": "string"}],
    "candidate_specific_questions": [{"id": 101, "category": "string", "question": "string", "reasoning": "string"}],
    "combined_questions": [{"id": 201, "category": "string", "question": "string", "reasoning": "string"}]
  }
}"""


def get_active_prompt(db: Session, name: str = "resume_parser") -> Tuple[str, str, str, str]:
    """
    Fetches the active prompt template from the database.
    Returns Tuple[prompt_template, version, model, provider].
    Initializes default prompt if database has no active version.
    """
    try:
        pv = db.query(PromptVersion).filter(
            PromptVersion.name == name,
            PromptVersion.is_active == True
        ).order_by(PromptVersion.id.desc()).first()

        if pv:
            return pv.prompt_template, pv.version, pv.model, pv.provider
    except Exception as e:
        logger.warning(f"[PromptService] DB query failed, using default prompt: {e}")

    return DEFAULT_RESUME_PARSER_PROMPT, "v2.5_production", settings.GROQ_MODEL or "llama-3.3-70b-versatile", "Groq"


def log_audit_event(
    db: Session,
    user_id: Optional[int],
    action: str,
    resource: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None
) -> None:
    """
    Records an immutable audit event in the 'audit_events' table.
    Redacts sensitive keys (passwords, tokens, API keys) before saving.
    """
    clean_meta = dict(metadata or {})
    for key in list(clean_meta.keys()):
        if any(sec in key.lower() for sec in ["password", "token", "key", "secret", "auth"]):
            clean_meta[key] = "[REDACTED]"

    try:
        event = AuditEvent(
            user_id=user_id,
            action=action,
            resource=resource,
            metadata_json=clean_meta
        )
        db.add(event)
        db.commit()
    except Exception as e:
        db.rollback()
        logger.warning(f"[AuditLogger] Could not record audit event: {e}")
