from datetime import datetime
from typing import Dict, Any, List

def evaluate_technology_depth(candidate_skills: List[str], projects: List[Dict[str, Any]], experience: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Evaluates technology depth (1-5 stars) based on evidence in projects and work experience.
    """
    tech_depth = []
    projects_text = " ".join([f"{p.get('title', '')} {p.get('description', '')} {' '.join(p.get('technologies', []))}" for p in (projects or [])]).lower()
    exp_text = " ".join([f"{e.get('role', '')} {e.get('company', '')} {e.get('description', '')}" for e in (experience or [])]).lower()

    for idx, tech in enumerate(candidate_skills or []):
        tech_lower = tech.lower()
        in_proj = tech_lower in projects_text
        in_exp = tech_lower in exp_text
        
        if in_proj and in_exp:
            stars = 5
            reasoning = f"Extensive evidence in both production experience & project portfolio for {tech}."
        elif in_proj:
            stars = 4
            reasoning = f"Demonstrated in project descriptions and portfolio code for {tech}."
        elif in_exp:
            stars = 3
            reasoning = f"Applied during professional employment experience for {tech}."
        elif idx < 3:
            stars = 2
            reasoning = f"Listed as key technical skill in candidate summary."
        else:
            stars = 1
            reasoning = f"Listed in candidate skills list without direct project context."

        tech_depth.append({
            "tech": tech,
            "stars": stars,
            "reasoning": reasoning
        })

    return tech_depth[:8]  # Top 8 technologies

def evaluate_resume_quality(candidate: Any) -> Dict[str, Any]:
    """
    Evaluates ATS readability, formatting, and completeness of resume text.
    """
    raw_text = candidate.raw_text or ""
    skills = candidate.skills or []
    experience = candidate.experience or []
    education = candidate.education or []
    projects = candidate.projects or []

    score = 70.0
    suggestions = []
    strengths = []

    if len(raw_text) > 400:
        score += 10.0
        strengths.append("Sufficient content length for ATS indexing.")
    else:
        suggestions.append("Expand section details to improve ATS parsing depth.")

    if skills:
        score += 5.0
        strengths.append(f"Clear skills section containing {len(skills)} extracted tags.")

    if experience:
        score += 5.0
        strengths.append(f"Detailed employment experience section ({len(experience)} position(s)).")

    if projects:
        score += 5.0
        strengths.append("Includes detailed project portfolio with technical descriptions.")
    else:
        suggestions.append("Add 1-2 quantified projects with GitHub or live demo links.")

    if education:
        score += 5.0

    score = min(score, 98.0)

    return {
        "score": round(score, 1),
        "ats_score": round(score - 2.0, 1),
        "formatting": "Good" if score >= 80 else "Needs Improvement",
        "grammar": "Clean",
        "readability": "High" if len(raw_text) > 500 else "Medium",
        "suggestions": suggestions or ["Include quantified impact metrics (e.g., 'improved query speed by 30%')."],
        "strengths": strengths
    }

def generate_candidate_profile(candidate: Any, overall_score: float) -> Dict[str, Any]:
    """
    Generates Candidate Category, Hiring Probability, and Interview Focus Areas.
    """
    if overall_score >= 85:
        category = "Excellent Match"
        prob = min(round(overall_score / 100.0, 2), 0.95)
    elif overall_score >= 70:
        category = "Good Match"
        prob = round(overall_score / 100.0, 2)
    elif overall_score >= 50:
        category = "Average Match"
        prob = round(overall_score / 100.0, 2)
    else:
        category = "Low Match"
        prob = max(round(overall_score / 100.0, 2), 0.25)

    confidence = 0.90 if candidate.skills else 0.75

    skills = candidate.skills or []
    projects = candidate.projects or []
    exp = candidate.experience_years or 0

    return {
        "candidate_category": category,
        "hiring_probability": prob,
        "confidence_score": confidence,
        "professional_summary": candidate.summary or f"{candidate.full_name} is a software engineer with {exp} years of experience.",
        "top_skills": skills[:5],
        "strongest_projects": [p.get("title") for p in (projects or []) if p.get("title")][:3],
        "recommended_interview_focus": [
            f"Deep dive into production deployment of {skills[0] if skills else 'core stack'}",
            "System design architecture and database optimization",
            "Behavioral leadership and technical problem-solving approach"
        ]
    }
