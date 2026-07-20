import httpx
import logging
from typing import Dict, Any, List
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.core.config import settings
from backend.app.services.intelligence.retrieval import calculate_total_experience

logger = logging.getLogger(__name__)

async def generate_candidate_explanation(
    candidate: Candidate,
    job: Job,
    breakdown: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Generates structured and natural language explainability scorecards for a candidate.
    Queries Groq (Llama 3.3) or Gemini for recommendation summaries,
    falling back to clean local templates in case of offline states.
    """
    # 1. Structure key-value comparisons
    m_details = candidate.match_details or {}
    matched_skills = m_details.get("matching_skills", candidate.skills or [])
    missing_skills = m_details.get("missing_skills", [])
    
    cand_exp = calculate_total_experience(candidate.experience)
    req_exp = job.experience_years or 0
    exp_comp = f"Candidate has {cand_exp} years of total experience. Job requires {req_exp} years."
    
    # Compile education text
    edu_list = []
    if candidate.education:
        for edu in candidate.education:
            deg = edu.get("degree", "")
            sch = edu.get("school", "")
            edu_list.append(f"{deg} from {sch}" if sch else deg)
    cand_edu = ", ".join(edu_list) if edu_list else "Not Specified"
    req_edu = job.education_requirements or "Not Specified"
    edu_comp = f"Candidate: {cand_edu}. Job Requirements: {req_edu}."
    
    overall_score = candidate.score
    
    # 2. Call AI service for natural language recommendation summary
    rec_summary = ""
    strengths = []
    gaps = []
    
    prompt = f"""
    You are an expert HR recruiter auditing a candidate match.
    Job Title: {job.title}
    Company: {job.company}
    Candidate Name: {candidate.full_name}
    Overall Match Score: {overall_score}/100
    Matched Skills: {', '.join(matched_skills)}
    Missing Required Skills: {', '.join(missing_skills)}
    Experience Comparison: {exp_comp}
    Education Comparison: {edu_comp}
    Candidate Resume Summary: {candidate.summary or "Not Provided"}

    Write a 3-sentence professional, objective justification explaining why this candidate is or is not a strong match.
    Also, list 2 key strengths and 1 gap/weakness.
    Respond strictly in JSON format matching this schema:
    {{
        "recommendation_summary": "text",
        "strengths": ["strength1", "strength2"],
        "gaps": ["gap1"]
    }}
    """

    # Check for Groq API first
    if settings.GROQ_API_KEY:
        rec_summary, strengths, gaps = await get_explanation_from_groq(prompt)
        
    # Check for Gemini API secondary
    if not rec_summary and settings.GEMINI_API_KEY:
        rec_summary, strengths, gaps = await get_explanation_from_gemini(prompt)
        
    # Fallback to local template-based justification if API calls are offline/fail
    if not rec_summary:
        logger.warning("External AI explainability calls offline. Using local template-based explainability engine.")
        rec_summary, strengths, gaps = generate_template_explanation(candidate, job, matched_skills, missing_skills, cand_exp, req_exp)
        
    return {
        "candidate_id": candidate.id,
        "campaign_id": job.id,
        "overall_score": overall_score,
        "breakdown": breakdown,
        "comparison": {
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "experience": exp_comp,
            "education": edu_comp
        },
        "recommendation_summary": rec_summary,
        "key_strengths": strengths,
        "gaps": gaps
    }

async def get_explanation_from_groq(prompt: str) -> tuple:
    url = "https://api.groq.com/openai/v1/chat/completions"
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "response_format": {"type": "json_object"},
        "temperature": 0.2
    }
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                res_json = resp.json()
                content = res_json["choices"][0]["message"]["content"]
                import json
                data = json.loads(content)
                return data.get("recommendation_summary", ""), data.get("strengths", []), data.get("gaps", [])
    except Exception as e:
        logger.error(f"Failed to query Groq for explainability: {e}")
    return "", [], []

async def get_explanation_from_gemini(prompt: str) -> tuple:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={settings.GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt + "\nRespond in pure JSON, no markdown formatting wrap."}]}],
        "generationConfig": {"responseMimeType": "application/json"}
    }
    headers = {"Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            if resp.status_code == 200:
                res_json = resp.json()
                content = res_json["candidates"][0]["content"]["parts"][0]["text"]
                import json
                data = json.loads(content)
                return data.get("recommendation_summary", ""), data.get("strengths", []), data.get("gaps", [])
    except Exception as e:
        logger.error(f"Failed to query Gemini for explainability: {e}")
    return "", [], []

def generate_template_explanation(
    candidate: Candidate,
    job: Job,
    matched_skills: list,
    missing_skills: list,
    cand_exp: float,
    req_exp: float
) -> tuple:
    """
    Local template rule-based matcher explaining rankings offline.
    """
    name = candidate.full_name or "The candidate"
    title = job.title or "this role"
    
    # 1. Experience matching description
    exp_status = "meets"
    if cand_exp > req_exp:
        exp_status = "exceeds"
    elif cand_exp < req_exp:
        exp_status = "does not yet meet"
        
    # 2. Skill matching description
    skills_count = len(matched_skills)
    missing_count = len(missing_skills)
    
    summary = (
        f"{name} is evaluated for the {title} campaign. "
        f"They demonstrate matching technical capabilities for {skills_count} required skills, and "
        f"their overall experience profile ({cand_exp} years) {exp_status} the campaign requirements ({req_exp} years)."
    )
    
    strengths = []
    if skills_count > 0:
        strengths.append(f"Demonstrates capability in matching core skills: {', '.join(matched_skills[:2])}.")
    if cand_exp >= req_exp:
        strengths.append(f"Possesses sufficient total professional experience ({cand_exp} years).")
    else:
        strengths.append("Structured resume parsing matches basic education criteria.")
        
    if not strengths:
        strengths = ["Matches campaign guidelines", "Structured resume content ingested successfully"]
        
    gaps = []
    if missing_count > 0:
        gaps.append(f"Currently missing required campaign technical qualifications: {', '.join(missing_skills[:2])}.")
    elif cand_exp < req_exp:
        gaps.append(f"Professional history timeline ({cand_exp} years) is below target requirements ({req_exp} years).")
    else:
        gaps.append("No critical qualification gaps identified in initial evaluation check.")
        
    return summary, strengths, gaps
