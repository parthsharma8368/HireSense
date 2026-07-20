import logging
from typing import Dict, Any, List
from backend.app.models.candidate import Candidate
from backend.app.services.intelligence.retrieval import calculate_total_experience

logger = logging.getLogger(__name__)

def build_standardized_profile(candidate: Candidate) -> str:
    """
    Standardizes a parsed candidate's profile data into a single, cohesive text block.
    This consolidated format concentrates professional details (skills, experience, education,
    projects, certifications) into a standard profile structure, significantly increasing
    embedding query accuracy.
    """
    lines = []
    
    # 1. Full name & Profile summary
    if candidate.full_name:
        lines.append(f"Candidate: {candidate.full_name}")
    if candidate.summary:
        lines.append(f"Professional Summary: {candidate.summary}")
        
    # 2. Total Experience
    exp_years = calculate_total_experience(candidate.experience)
    lines.append(f"Total Experience: {exp_years} years")
    
    # 3. Structured Experience List
    if candidate.experience:
        exp_lines = []
        for exp in candidate.experience:
            role = exp.get("role", "Software Engineer")
            company = exp.get("company", "")
            years = exp.get("years", "")
            company_str = f" at {company}" if company else ""
            years_str = f" ({years} years)" if years else ""
            desc = exp.get("description", "")
            desc_str = f" - {desc}" if desc else ""
            exp_lines.append(f"  * {role}{company_str}{years_str}{desc_str}")
        if exp_lines:
            lines.append("Professional History:\n" + "\n".join(exp_lines))

    # 4. Technical Skills
    if candidate.skills:
        lines.append(f"Technical Skills: {', '.join(candidate.skills)}")
        
    # 5. Education history
    if candidate.education:
        edu_lines = []
        for edu in candidate.education:
            degree = edu.get("degree", "B.S. Computer Science")
            school = edu.get("school", "")
            school_str = f" from {school}" if school else ""
            gpa = edu.get("cgpa", "")
            gpa_str = f" (GPA: {gpa})" if gpa else ""
            edu_lines.append(f"  * {degree}{school_str}{gpa_str}")
        if edu_lines:
            lines.append("Education:\n" + "\n".join(edu_lines))
            
    # 6. Technical Projects
    if candidate.projects:
        proj_lines = []
        for proj in candidate.projects:
            title = proj.get("title", "Project")
            desc = proj.get("description", "")
            desc_str = f": {desc}" if desc else ""
            proj_lines.append(f"  * {title}{desc_str}")
        if proj_lines:
            lines.append("Projects:\n" + "\n".join(proj_lines))

    # 7. Certifications
    if candidate.certifications:
        lines.append(f"Certifications: {', '.join(candidate.certifications)}")
        
    # Join into a single clean text block
    profile_text = "\n\n".join(lines)
    logger.info(f"Standardized candidate profile built successfully for: {candidate.full_name}")
    return profile_text
