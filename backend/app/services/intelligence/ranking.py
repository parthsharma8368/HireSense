import logging
from typing import Dict, Any, Tuple
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.services.intelligence.retrieval import calculate_total_experience

logger = logging.getLogger(__name__)

def calculate_skills_score(candidate_skills, required_skills) -> float:
    """
    Calculates direct skill matching score [0.0 - 100.0].
    """
    if not required_skills:
        return 100.0
        
    cand_set = {s.lower().strip() for s in candidate_skills if s}
    req_set = {s.lower().strip() for s in required_skills if s}
    
    matching_skills = cand_set.intersection(req_set)
    return round((len(matching_skills) / len(req_set)) * 100.0, 2)

def calculate_experience_score(candidate: Candidate, job: Job) -> float:
    """
    Scores how closely a candidate's experience fits the job requirements [0.0 - 100.0].
    """
    min_exp = job.experience_years or 0.0
    if min_exp <= 0.0:
        return 100.0
        
    cand_exp = calculate_total_experience(candidate.experience)
    if cand_exp >= min_exp:
        return 100.0
        
    score = (cand_exp / min_exp) * 100.0
    return round(score, 2)

def calculate_education_score(candidate: Candidate, job: Job) -> float:
    """
    Scores education fit: 100% if candidate has degrees or if job doesn't specify requirements,
    falling back to 50% if candidate degree listing is completely empty.
    """
    req_edu = job.education_requirements
    if not req_edu or not req_edu.strip():
        return 100.0
        
    if not candidate.education:
        return 50.0
        
    return 100.0

def calculate_projects_score(candidate: Candidate) -> float:
    """
    Scores based on quantity/presence of technical projects [0.0 - 100.0].
    """
    projs = candidate.projects or []
    return min(len(projs) * 50.0, 100.0)

def calculate_certifications_score(candidate: Candidate) -> float:
    """
    Scores based on presence of professional certifications [0.0 - 100.0].
    """
    certs = candidate.certifications or []
    return min(len(certs) * 50.0, 100.0)

def compute_hybrid_score(
    candidate: Candidate,
    job: Job,
    semantic_score: float
) -> Tuple[float, Dict[str, Any]]:
    """
    Applies custom weight config to calculate a unified hybrid ranking score.
    Returns: (final_score, breakdown_dict)
    """
    # 1. Fetch individual component scores
    skills_score = calculate_skills_score(candidate.skills or [], job.required_skills or [])
    exp_score = calculate_experience_score(candidate, job)
    edu_score = calculate_education_score(candidate, job)
    proj_score = calculate_projects_score(candidate)
    cert_score = calculate_certifications_score(candidate)
    
    # 2. Extract or apply default weights
    weights = job.custom_weightage or {}
    
    w_semantic = float(weights.get("semantic", 0.30))
    w_skills = float(weights.get("skills", 0.30))
    w_experience = float(weights.get("experience", 0.15))
    w_education = float(weights.get("education", 0.10))
    w_projects = float(weights.get("projects", 0.10))
    w_certifications = float(weights.get("certifications", 0.05))
    
    # Normalize weights to sum to 1.0
    total_w = (w_semantic + w_skills + w_experience + w_education + 
               w_projects + w_certifications)
               
    if total_w > 0:
        w_semantic /= total_w
        w_skills /= total_w
        w_experience /= total_w
        w_education /= total_w
        w_projects /= total_w
        w_certifications /= total_w
    else:
        w_semantic, w_skills, w_experience, w_education, w_projects, w_certifications = (
            0.30, 0.30, 0.15, 0.10, 0.10, 0.05
        )
        
    # 3. Compute final weighted score
    final_score = (
        (w_semantic * semantic_score) +
        (w_skills * skills_score) +
        (w_experience * exp_score) +
        (w_education * edu_score) +
        (w_projects * proj_score) +
        (w_certifications * cert_score)
    )
    final_score = round(final_score, 2)
    
    # 4. Generate structured breakdown payload
    breakdown = {
        "skills_match_score": skills_score,
        "experience_match_score": exp_score,
        "education_match_score": edu_score,
        "projects_match_score": proj_score,
        "certifications_match_score": cert_score,
        "semantic_similarity_score": semantic_score,
        "weights_applied": {
            "semantic": round(w_semantic, 2),
            "skills": round(w_skills, 2),
            "experience": round(w_experience, 2),
            "education": round(w_education, 2),
            "projects": round(w_projects, 2),
            "certifications": round(w_certifications, 2)
        }
    }
    
    return final_score, breakdown
