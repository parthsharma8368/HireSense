from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from collections import Counter

from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.services.intelligence.retrieval import calculate_total_experience

def get_candidates_query(db: Session, user_id: int, campaign_id: Optional[int] = None):
    """
    Helper to get candidate scalar metrics scoped to jobs owned by the recruiter.
    Only loads needed fields (id, campaign_id, skills, status, score, experience_years, embedding_status).
    """
    query = db.query(
        Candidate.id,
        Candidate.campaign_id,
        Candidate.full_name,
        Candidate.email,
        Candidate.phone,
        Candidate.skills,
        Candidate.education,
        Candidate.experience,
        Candidate.experience_years,
        Candidate.status,
        Candidate.ats_stage,
        Candidate.score,
        Candidate.summary,
        Candidate.embedding_status
    ).join(Job, Candidate.campaign_id == Job.id).filter(Job.user_id == user_id)

    
    if campaign_id is not None:
        query = query.filter(Candidate.campaign_id == campaign_id)
    return query.order_by(Candidate.id.desc()).limit(5000)


def get_funnel(db: Session, user_id: int, campaign_id: Optional[int] = None) -> Dict[str, int]:
    candidates = get_candidates_query(db, user_id, campaign_id).all()
    
    stages = {
        "sourced": 0,
        "screened": 0,
        "shortlisted": 0,
        "interview": 0,
        "offered": 0,
        "hired": 0
    }
    
    total = len(candidates)
    stages["sourced"] = total
    
    for c in candidates:
        st = (getattr(c, 'ats_stage', None) or getattr(c, 'status', None) or "").lower()
        if "hired" in st:
            stages["hired"] += 1
            stages["offered"] += 1
            stages["interview"] += 1
            stages["shortlisted"] += 1
            stages["screened"] += 1
        elif "offer" in st:
            stages["offered"] += 1
            stages["interview"] += 1
            stages["shortlisted"] += 1
            stages["screened"] += 1
        elif "interview" in st:
            stages["interview"] += 1
            stages["shortlisted"] += 1
            stages["screened"] += 1
        elif "shortlist" in st:
            stages["shortlisted"] += 1
            stages["screened"] += 1
        elif "screen" in st or c.score is not None:
            stages["screened"] += 1
        else:
            stages["screened"] += 1

    return {
        "total": total,
        "sourced": total,
        "screened": stages["screened"],
        "shortlisted": stages["shortlisted"],
        "interview": stages["interview"],
        "offered": stages["offered"],
        "hired": stages["hired"],
        "pending": total - stages["shortlisted"],
        "hold": 0,
        "rejected": 0
    }


def get_skills(db: Session, user_id: int, campaign_id: Optional[int] = None, top_n: int = 20) -> List[Dict[str, Any]]:
    candidates = get_candidates_query(db, user_id, campaign_id).all()
    skill_counts = {}
    skill_original_cases = {}
    
    for c in candidates:
        skills_list = c.skills
        if isinstance(skills_list, list):
            for skill in skills_list:
                if isinstance(skill, str):
                    cleaned = skill.strip()
                    if cleaned:
                        lowered = cleaned.lower()
                        skill_counts[lowered] = skill_counts.get(lowered, 0) + 1
                        if lowered not in skill_original_cases:
                            skill_original_cases[lowered] = Counter()
                        skill_original_cases[lowered][cleaned] += 1
                        
    sorted_skills = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:top_n]
    output = []
    for lowered, count in sorted_skills:
        best_case = skill_original_cases[lowered].most_common(1)[0][0]
        output.append({"skill": best_case, "count": count})
    return output

def get_cgpa(db: Session, user_id: int, campaign_id: Optional[int] = None) -> Dict[str, float]:
    candidates = get_candidates_query(db, user_id, campaign_id).all()
    cgpas = []
    
    for c in candidates:
        edu_list = c.education
        if isinstance(edu_list, list):
            for edu in edu_list:
                if isinstance(edu, dict) and "cgpa" in edu:
                    val = edu["cgpa"]
                    try:
                        cgpa_float = float(val)
                        cgpas.append(cgpa_float)
                    except (ValueError, TypeError):
                        continue
                        
    average = round(sum(cgpas) / len(cgpas), 2) if cgpas else 0.0
    return {"average": average}

def get_colleges(db: Session, user_id: int, campaign_id: Optional[int] = None, top_n: int = 10) -> List[Dict[str, Any]]:
    candidates = get_candidates_query(db, user_id, campaign_id).all()
    college_counts = {}
    college_original_cases = {}
    
    for c in candidates:
        edu_list = c.education
        if isinstance(edu_list, list):
            for edu in edu_list:
                if isinstance(edu, dict) and "school" in edu:
                    school = edu["school"]
                    if isinstance(school, str) and school.strip():
                        cleaned = school.strip()
                        lowered = cleaned.lower()
                        college_counts[lowered] = college_counts.get(lowered, 0) + 1
                        if lowered not in college_original_cases:
                            college_original_cases[lowered] = Counter()
                        college_original_cases[lowered][cleaned] += 1
                        
    sorted_colleges = sorted(college_counts.items(), key=lambda x: x[1], reverse=True)[:top_n]
    output = []
    for lowered, count in sorted_colleges:
        best_case = college_original_cases[lowered].most_common(1)[0][0]
        output.append({"college": best_case, "count": count})
    return output

def get_experience(db: Session, user_id: int, campaign_id: Optional[int] = None) -> Dict[str, int]:
    candidates = get_candidates_query(db, user_id, campaign_id).all()
    buckets = {
        "0-1": 0,
        "1-3": 0,
        "3-5": 0,
        "5-10": 0,
        "10+": 0
    }
    
    for c in candidates:
        years = c.experience_years or calculate_total_experience(c.experience)
        if years <= 1.0:
            buckets["0-1"] += 1
        elif years <= 3.0:
            buckets["1-3"] += 1
        elif years <= 5.0:
            buckets["3-5"] += 1
        elif years <= 10.0:
            buckets["5-10"] += 1
        else:
            buckets["10+"] += 1
            
    return buckets

def get_campaigns(db: Session, user_id: int, campaign_id: Optional[int] = None) -> List[Dict[str, Any]]:
    jobs_query = db.query(Job).filter(Job.user_id == user_id)
    if campaign_id is not None:
        jobs_query = jobs_query.filter(Job.id == campaign_id)
    jobs = jobs_query.all()
    
    # Query candidate status and scores grouped by campaign
    cand_metrics = db.query(Candidate.campaign_id, Candidate.status, Candidate.score).join(Job, Candidate.campaign_id == Job.id).filter(Job.user_id == user_id).all()
    
    metrics_by_job = {}
    for c_job_id, c_status, c_score in cand_metrics:
        if c_job_id not in metrics_by_job:
            metrics_by_job[c_job_id] = {"total": 0, "shortlisted": 0, "pending": 0, "scores": []}
        
        metrics_by_job[c_job_id]["total"] += 1
        st_lower = (c_status or "").lower()
        if st_lower == "shortlisted":
            metrics_by_job[c_job_id]["shortlisted"] += 1
        elif st_lower not in ["shortlisted", "rejected", "hold"]:
            metrics_by_job[c_job_id]["pending"] += 1
            
        if c_score is not None:
            metrics_by_job[c_job_id]["scores"].append(c_score)

    output = []
    for job in jobs:
        m = metrics_by_job.get(job.id, {"total": 0, "shortlisted": 0, "pending": 0, "scores": []})
        scores = m["scores"]
        avg_score = round(sum(scores) / len(scores), 2) if scores else 0.0
        
        output.append({
            "campaign": job.title,
            "candidates": m["total"],
            "shortlisted": m["shortlisted"],
            "pending": m["pending"],
            "average_score": avg_score
        })
    return output

def get_resume_status(db: Session, user_id: int, campaign_id: Optional[int] = None) -> Dict[str, int]:
    query = db.query(Candidate.embedding_status, func.count(Candidate.id)).join(Job, Candidate.campaign_id == Job.id).filter(Job.user_id == user_id)
    if campaign_id is not None:
        query = query.filter(Candidate.campaign_id == campaign_id)
        
    results = query.group_by(Candidate.embedding_status).all()
    counts = {"completed": 0, "pending": 0, "running": 0, "failed": 0}
    
    for status_str, count in results:
        st_lower = (status_str or "").lower()
        if st_lower in counts:
            counts[st_lower] += count
        else:
            counts["completed"] += count
            
    return counts

