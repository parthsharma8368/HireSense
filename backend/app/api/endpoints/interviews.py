"""
Interviews API Router — HireSense AI

Endpoints:
- GET  /recommend-kit          → AI Interview Question Kit (from DB or dynamic fallback)
- POST /evaluation             → Save recruiter debrief to PostgreSQL
- GET  /evaluation             → Retrieve saved debrief for candidate + job
- PUT  /evaluation/{id}        → Update existing evaluation
"""
from typing import Any, List, Dict, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel

from backend.app.core.database import get_db
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.models.interview_evaluation import InterviewEvaluation
from backend.app.schemas.interview_evaluation import (
    InterviewEvaluationCreate,
    InterviewEvaluationUpdate,
    InterviewEvaluationResponse,
)
from backend.app.api.deps import get_current_user
from backend.app.models.user import User

router = APIRouter()


# ---------------------------------------------------------------------------
# AI Interview Kit — Recommend Questions
# ---------------------------------------------------------------------------

class RecommendKitResponse(BaseModel):
    candidate_name: str
    job_title: str
    role_fit_score: float
    general_questions: List[Dict[str, Any]]
    candidate_specific_questions: List[Dict[str, Any]]
    combined_questions: List[Dict[str, Any]]
    behavioral_questions: List[Dict[str, Any]]


from backend.app.services.ai_parser import ensure_exact_20_interview_questions

@router.get("/recommend-kit", response_model=RecommendKitResponse)
@router.get("/candidates/{candidate_id}/questions", response_model=RecommendKitResponse)
def get_recommended_interview_kit(
    candidate_id: int,
    job_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Returns the AI-generated interview question kit stored during resume parsing.
    Guarantees exactly 10 Job Requirement Questions and 10 Candidate-Specific Questions.
    """
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    target_job_id = job_id or candidate.campaign_id
    job = db.query(Job).filter(Job.id == target_job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job campaign not found")


    kit = candidate.interview_kit or {}
    cand_qs = kit.get("candidate_specific_questions") or []
    
    # If candidate_specific_questions is empty or low quality (< 5 items or missing evidence), trigger Secondary Groq Deep Question Generator
    if len(cand_qs) < 5 or not any("expected_answer_points" in q for q in cand_qs):
        from backend.app.services.intelligence.question_generator import generate_deep_interview_questions_with_secondary_groq
        validated_kit = generate_deep_interview_questions_with_secondary_groq(candidate, job)
        candidate.interview_kit = validated_kit
        db.add(candidate)
        db.commit()
    else:
        validated_kit = ensure_exact_20_interview_questions(
            interview_kit=kit,
            candidate_name=candidate.full_name,
            skills=candidate.skills or [],
            projects=candidate.projects or [],
            raw_text=candidate.raw_text or "",
            job_description=job.description or job.title
        )

    general_qs = validated_kit.get("job_requirement_questions") or validated_kit.get("general_questions") or []
    candidate_qs = validated_kit.get("candidate_specific_questions") or []
    combined_qs = validated_kit.get("combined_questions") or []
    behavioral_qs = validated_kit.get("behavioral_questions") or _build_behavioral_questions()

    return {
        "candidate_name": candidate.full_name,
        "job_title": job.title,
        "role_fit_score": candidate.score or 80.0,
        "general_questions": general_qs,
        "candidate_specific_questions": candidate_qs,
        "combined_questions": combined_qs,
        "behavioral_questions": behavioral_qs,
    }


def _build_general_questions(job: Any, req_skills: List[str]) -> List[Dict[str, Any]]:
    sk = lambda n: req_skills[n] if len(req_skills) > n else "Python"
    return [
        {
            "id": 1, "category": "System Architecture",
            "question": f"How do you design a scalable, fault-tolerant microservices architecture for a {job.title} role using {sk(0)}?",
            "job_requirement": f"Core {job.title} Architecture",
            "reasoning": "Tests foundational system design skills required for this role."
        },
        {
            "id": 2, "category": "Database Optimization",
            "question": f"Explain connection pooling, query planning, and index strategies for {sk(2) if len(req_skills) > 2 else 'PostgreSQL'} under high concurrency.",
            "job_requirement": f"Database Mastery",
            "reasoning": "Ensures candidate can handle production-scale database workloads."
        },
        {
            "id": 3, "category": "API Security",
            "question": "How do you implement OAuth2 with refresh token rotation, rate limiting, and request signature validation in a REST API?",
            "job_requirement": "API Security & Resilience",
            "reasoning": "Production-grade security is non-negotiable for backend roles."
        },
        {
            "id": 4, "category": "Fault Tolerance",
            "question": "Walk through your approach to designing circuit breakers, retry strategies, and dead-letter queues for distributed services.",
            "job_requirement": "High Availability",
            "reasoning": "Tests understanding of distributed systems failure modes."
        },
        {
            "id": 5, "category": "CI/CD & Engineering Excellence",
            "question": "How do you structure a production CI/CD pipeline with automated tests, blue-green deployments, and rollback strategies?",
            "job_requirement": "Engineering Practices",
            "reasoning": "Evaluates DevOps maturity and release discipline."
        },
        {
            "id": 6, "category": "Observability",
            "question": "Describe your strategy for distributed tracing, structured logging, and alerting across a microservices system.",
            "job_requirement": "Production Observability",
            "reasoning": "Critical for maintaining production reliability."
        },
        {
            "id": 7, "category": "Caching Strategy",
            "question": f"How would you implement a multi-layer caching strategy using Redis for a {job.title} system handling 10K RPS?",
            "job_requirement": "Performance Engineering",
            "reasoning": "Validates cache design knowledge for high-traffic scenarios."
        },
        {
            "id": 8, "category": "Async Processing",
            "question": f"Compare Celery, RQ, and native async/await for background task processing in {sk(0)} applications. When would you use each?",
            "job_requirement": "Async Architecture",
            "reasoning": "Tests depth of knowledge in Python async patterns."
        },
        {
            "id": 9, "category": "Data Modeling",
            "question": "How do you model many-to-many relationships, handle schema migrations, and manage backward compatibility in production?",
            "job_requirement": "Database Schema Design",
            "reasoning": "Ensures candidate can evolve data models safely."
        },
        {
            "id": 10, "category": "Team & Code Quality",
            "question": "How do you enforce code quality standards, conduct architectural design reviews, and mentor junior engineers in your team?",
            "job_requirement": "Engineering Leadership",
            "reasoning": "For senior roles, leadership and code culture matter as much as technical skill."
        },
    ]


def _build_candidate_specific_questions(
    cand_skills: List[str], cand_exp: float, project_titles: List[str], job: Any
) -> List[Dict[str, Any]]:
    sk = lambda n: cand_skills[n] if len(cand_skills) > n else "Python"
    proj = lambda n: project_titles[n] if len(project_titles) > n else f"your project #{n+1}"
    return [
        {
            "id": 101, "category": "Project Architecture",
            "question": f"Walk me through the end-to-end architecture of '{proj(0)}' — what design patterns did you apply and what would you change today?",
            "job_requirement": "System Design Depth",
            "resume_evidence": f"Project: {proj(0)}",
            "reasoning": "Tests genuine architectural thinking from their own work."
        },
        {
            "id": 102, "category": "Production Debugging",
            "question": f"You have {cand_exp} years of experience. Describe the most complex production incident you debugged and how you resolved it.",
            "job_requirement": f"Min {job.experience_years}+ years production experience",
            "resume_evidence": f"{cand_exp} years total experience",
            "reasoning": "Validates depth of real production experience."
        },
        {
            "id": 103, "category": "Tech Stack Deep-Dive",
            "question": f"In your {sk(0)} projects, how did you handle concurrency, connection pool exhaustion, or memory pressure at scale?",
            "job_requirement": "Backend Scalability",
            "resume_evidence": f"Primary skill: {sk(0)}",
            "reasoning": "Tests production-level depth beyond surface-level knowledge."
        },
        {
            "id": 104, "category": "Second Project Drill",
            "question": f"What was the biggest technical challenge in '{proj(1)}' and how did you overcome it?",
            "job_requirement": "Problem-Solving",
            "resume_evidence": f"Project: {proj(1)}",
            "reasoning": "Explores breadth of problem-solving across multiple projects."
        },
        {
            "id": 105, "category": "Database Performance",
            "question": f"In your {sk(1) if len(cand_skills) > 1 else 'backend'} work, how did you identify and resolve N+1 query problems or missing indexes?",
            "job_requirement": "Database Optimization",
            "resume_evidence": f"Skill: {sk(1) if len(cand_skills) > 1 else 'Backend Development'}",
            "reasoning": "Database performance is a key indicator of engineering maturity."
        },
        {
            "id": 106, "category": "Testing Philosophy",
            "question": f"How did you structure unit, integration, and end-to-end tests in '{proj(0) if project_titles else 'your projects'}'?",
            "job_requirement": "Engineering Quality",
            "resume_evidence": f"Project: {proj(0)}",
            "reasoning": "Evaluates testing discipline and coverage standards."
        },
        {
            "id": 107, "category": "Collaboration",
            "question": f"How did you coordinate technical decisions and code reviews across your team in your {sk(0)} projects?",
            "job_requirement": "Team Collaboration",
            "resume_evidence": f"Team-based work involving {sk(0)}",
            "reasoning": "Technical communication and review culture matter for senior roles."
        },
        {
            "id": 108, "category": "Technical Tradeoffs",
            "question": f"In building '{proj(0) if project_titles else 'your most complex system'}', what architectural tradeoffs did you make and why?",
            "job_requirement": "Design Decision Making",
            "resume_evidence": f"Project: {proj(0)}",
            "reasoning": "Tests the candidate's ability to reason about architectural decisions."
        },
        {
            "id": 109, "category": "Growth & Learning",
            "question": f"What is the biggest technical concept you learned while working with {sk(2) if len(cand_skills) > 2 else 'your tech stack'}?",
            "job_requirement": "Growth Mindset",
            "resume_evidence": f"Skill: {sk(2) if len(cand_skills) > 2 else 'Tech Stack'}",
            "reasoning": "Growth mindset and curiosity are key indicators of long-term performance."
        },
        {
            "id": 110, "category": "Failure & Recovery",
            "question": f"Describe a technical decision you made in your work that turned out to be wrong. How did you recover and what did you learn?",
            "job_requirement": "Engineering Maturity",
            "resume_evidence": "Implicit from overall experience",
            "reasoning": "Failure handling reveals engineering maturity and intellectual honesty."
        },
    ]


def _build_combined_questions(
    cand_skills: List[str], req_skills: List[str], project_titles: List[str], job: Any
) -> List[Dict[str, Any]]:
    """Generate questions that bridge resume skills with JD requirements."""
    combined = []
    proj = lambda n: project_titles[n] if len(project_titles) > n else "your projects"

    # Bridge candidate's primary skill with first JD requirement
    if cand_skills and req_skills:
        combined.append({
            "id": 201,
            "category": f"{cand_skills[0]} → {req_skills[0]} Bridge",
            "question": (
                f"You've worked extensively with {cand_skills[0]}. "
                f"The {job.title} role requires {req_skills[0]}. "
                f"How would you apply your {cand_skills[0]} expertise to meet the {req_skills[0]} requirements of this position?"
            ),
            "resume_skill": cand_skills[0],
            "jd_requirement": req_skills[0],
            "reasoning": "Tests the candidate's ability to map existing skills to role requirements."
        })

    # Bridge project experience with JD skill
    if project_titles and len(req_skills) > 1:
        combined.append({
            "id": 202,
            "category": f"Project Experience → {req_skills[1]} Production",
            "question": (
                f"In '{proj(0)}', you built production-grade features. "
                f"This role requires strong {req_skills[1]} expertise. "
                f"Walk through how your project experience translates to a {req_skills[1]} production environment."
            ),
            "resume_skill": f"Project: {proj(0)}",
            "jd_requirement": req_skills[1],
            "reasoning": "Validates how project experience maps to role-specific production needs."
        })

    # Skill overlap analysis
    if len(cand_skills) > 1 and len(req_skills) > 2:
        combined.append({
            "id": 203,
            "category": f"{cand_skills[1]} × {req_skills[2]} Integration",
            "question": (
                f"You have experience with {cand_skills[1]}. "
                f"How would you integrate {cand_skills[1]} with {req_skills[2]} in a production system "
                f"for the {job.title} role? What challenges would you anticipate?"
            ),
            "resume_skill": cand_skills[1],
            "jd_requirement": req_skills[2],
            "reasoning": "Tests cross-technology integration knowledge."
        })

    # Scale bridge
    if project_titles and req_skills:
        combined.append({
            "id": 204,
            "category": "Project Scale → Enterprise Production",
            "question": (
                f"Your projects like '{proj(0)}' demonstrate individual or small-team scale. "
                f"The {job.title} role operates at {job.company} scale. "
                f"How would you adapt your {', '.join(cand_skills[:2])} approach for enterprise-grade systems?"
            ),
            "resume_skill": f"Projects: {', '.join(project_titles[:2])}",
            "jd_requirement": f"Enterprise {job.title} scale",
            "reasoning": "Tests scalability thinking beyond personal/small-team projects."
        })

    # Gap bridge
    missing = [s for s in req_skills if not any(s.lower() in c.lower() for c in cand_skills)]
    if missing and cand_skills:
        combined.append({
            "id": 205,
            "category": f"Skill Gap: {missing[0]} Readiness",
            "question": (
                f"The {job.title} role requires {missing[0]}, which isn't explicitly listed in your resume. "
                f"Given your {cand_skills[0]} background, how would you approach learning and implementing {missing[0]} "
                f"in a production context within your first 90 days?"
            ),
            "resume_skill": cand_skills[0],
            "jd_requirement": missing[0],
            "reasoning": "Tests learning agility and self-awareness about skill gaps."
        })

    return combined


def _build_behavioral_questions() -> List[Dict[str, Any]]:
    return [
        {
            "id": 301, "category": "Conflict Resolution",
            "question": "Tell me about a time you had a strong technical disagreement with a peer or manager. How did you navigate it?",
            "reasoning": "Evaluates communication and professional conflict resolution."
        },
        {
            "id": 302, "category": "Ownership Under Pressure",
            "question": "Describe a situation where you had to deliver a critical feature under extreme time pressure. What decisions did you make?",
            "reasoning": "Tests ownership, prioritization, and delivery under stress."
        },
        {
            "id": 303, "category": "Cross-Team Collaboration",
            "question": "Give an example of working with a non-engineering team (product, design, or data) to ship a feature. What friction did you encounter?",
            "reasoning": "Evaluates cross-functional communication ability."
        },
        {
            "id": 304, "category": "Ambiguity Handling",
            "question": "Describe a project where the requirements were unclear or kept changing. How did you structure your work?",
            "reasoning": "Tests adaptability and structured thinking in ambiguous environments."
        },
        {
            "id": 305, "category": "Failure & Growth",
            "question": "Tell me about a technical decision you made that had a negative impact. What did you learn and how did you change your approach?",
            "reasoning": "Reveals maturity, accountability, and growth mindset."
        },
    ]


# ---------------------------------------------------------------------------
# Interview Evaluation CRUD — Persist to PostgreSQL
# ---------------------------------------------------------------------------

@router.post("/evaluation", response_model=InterviewEvaluationResponse, status_code=status.HTTP_201_CREATED)
def create_or_update_evaluation(
    payload: InterviewEvaluationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Creates a new interview evaluation or updates an existing one for the
    same candidate + campaign pair (upsert behavior).
    """
    # Verify candidate belongs to current user's campaigns
    candidate = (
        db.query(Candidate)
        .join(Job)
        .filter(Candidate.id == payload.candidate_id, Job.user_id == current_user.id)
        .first()
    )
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found or access denied")

    # Check if evaluation already exists (upsert)
    existing = (
        db.query(InterviewEvaluation)
        .filter(
            InterviewEvaluation.candidate_id == payload.candidate_id,
            InterviewEvaluation.campaign_id == payload.campaign_id,
        )
        .first()
    )

    if existing:
        # Update existing record
        existing.technical_rating = payload.technical_rating
        existing.communication_rating = payload.communication_rating
        existing.problem_solving_rating = payload.problem_solving_rating
        existing.overall_recommendation = payload.overall_recommendation
        existing.recruiter_notes = payload.recruiter_notes
        existing.question_ratings = payload.question_ratings
        existing.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(existing)
        return existing
    else:
        # Create new record
        evaluation = InterviewEvaluation(
            candidate_id=payload.candidate_id,
            campaign_id=payload.campaign_id,
            recruiter_id=current_user.id,
            technical_rating=payload.technical_rating,
            communication_rating=payload.communication_rating,
            problem_solving_rating=payload.problem_solving_rating,
            overall_recommendation=payload.overall_recommendation,
            recruiter_notes=payload.recruiter_notes,
            question_ratings=payload.question_ratings,
        )
        db.add(evaluation)
        db.commit()
        db.refresh(evaluation)
        return evaluation


@router.get("/evaluation", response_model=Optional[InterviewEvaluationResponse])
def get_evaluation(
    candidate_id: int = Query(...),
    campaign_id: int = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Retrieves the saved interview evaluation for a specific candidate + campaign.
    Returns null (200) if no evaluation exists yet.
    """
    evaluation = (
        db.query(InterviewEvaluation)
        .filter(
            InterviewEvaluation.candidate_id == candidate_id,
            InterviewEvaluation.campaign_id == campaign_id,
        )
        .first()
    )
    return evaluation


@router.put("/evaluation/{evaluation_id}", response_model=InterviewEvaluationResponse)
def update_evaluation(
    evaluation_id: int,
    payload: InterviewEvaluationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Any:
    """
    Updates specific fields of an existing interview evaluation.
    """
    evaluation = db.query(InterviewEvaluation).filter(InterviewEvaluation.id == evaluation_id).first()
    if not evaluation:
        raise HTTPException(status_code=404, detail="Interview evaluation not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(evaluation, field, value)
    evaluation.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(evaluation)
    return evaluation
