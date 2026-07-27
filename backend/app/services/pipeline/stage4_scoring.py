"""
Stage 4: Candidate Scoring & Confidence Evaluation Service

Orchestrates the deterministic 9-component scoring engine.
All scores are computed by Python functions in intelligence/ranking.py.
No score component ever defaults to 75.0.
The LLM is only used for fact-extraction — Python computes all scores.
"""
import re
import logging
from typing import Dict, Any, Tuple, List, Optional
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.services.intelligence.ranking import (
    compute_domain_compatibility_score,
    compute_skills_match_score,
    compute_project_relevance_score,
    compute_experience_relevance_score,
    compute_education_match_score,
    compute_cgpa_score,
    compute_certifications_score,
    compute_resume_quality_score,
    compute_semantic_similarity_score,
    compute_keyword_bonus_score,
    compute_final_weighted_score,
    SCORE_WEIGHTS,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Academic Data Extraction Helpers
# ---------------------------------------------------------------------------

def _extract_academic_scores_from_text(raw_text: str) -> Tuple[str, str, str]:
    """
    Extracts CGPA, 10th, and 12th scores from raw resume text using regex.
    Returns: (cgpa, tenth_pct, twelfth_pct) — each is a string or "N/A"
    """
    f_cgpa = "N/A"
    f_tenth = "N/A"
    f_twelfth = "N/A"

    if not raw_text:
        return f_cgpa, f_tenth, f_twelfth

    # Extract CGPA
    cgpa_patterns = [
        r"(?:cgpa|gpa)\s*[:\-]?\s*([0-9]+(?:\.[0-9]+)?(?:\s*/\s*10(?:\.0)?)?)",
        r"([0-9]+\.[0-9]+)\s*(?:cgpa|gpa)",
        r"([0-9]+\.[0-9]+)\s*/\s*10",
        r"(?:cgpa|gpa)\s*of\s*([0-9]+(?:\.[0-9]+)?)"
    ]
    for pattern in cgpa_patterns:
        match = re.search(pattern, raw_text, re.IGNORECASE)
        if match:
            f_cgpa = match.group(1).strip()
            break

    # Extract 10th and 12th line-by-line
    lines = [l.strip() for l in raw_text.split("\n") if l.strip()]
    for i, line in enumerate(lines):
        line_lower = line.lower()
        if any(k in line_lower for k in ["class xii", "class 12", "12th", "senior secondary", "hsc", "intermediate"]):
            for offset in range(3):
                if i + offset < len(lines):
                    pct_match = re.search(r"([0-9]+(?:\.[0-9]+)?\s*%)", lines[i + offset])
                    if pct_match:
                        f_twelfth = pct_match.group(1).strip()
                        break
            if f_twelfth != "N/A":
                break

    for i, line in enumerate(lines):
        line_lower = line.lower()
        if "senior secondary" in line_lower:
            continue
        if any(k in line_lower for k in ["class x", "class 10", "10th", "secondary", "ssc", "high school"]):
            for offset in range(3):
                if i + offset < len(lines):
                    pct_match = re.search(r"([0-9]+(?:\.[0-9]+)?\s*%)", lines[i + offset])
                    if pct_match:
                        f_tenth = pct_match.group(1).strip()
                        break
            if f_tenth != "N/A":
                break

    return f_cgpa, f_tenth, f_twelfth


# ---------------------------------------------------------------------------
# Domain Inference from Profile (when detected_domain is missing)
# ---------------------------------------------------------------------------

# Keyword lists for each canonical domain category
_DOMAIN_SIGNALS: List[Tuple[str, List[str]]] = [
    ("AI/ML", [
        "machine learning", "deep learning", "nlp", "natural language", "computer vision",
        "neural network", "tensorflow", "pytorch", "scikit", "transformers", "llm",
        "data science", "generative ai", "reinforcement learning", "ai engineering",
        "artificial intelligence", "mlops", "hugging face", "bert", "gpt",
    ]),
    ("Electrical Engineering", [
        "electrical engineering", "eee", "ece (ee)", "power systems", "electrical machines",
        "circuit theory", "control systems", "plc", "scada", "electrical",
        "power electronics", "matlab", "simulink", "switchgear", "transmission",
        "distribution", "motor drives", "transformers", "relay", "hvdc",
    ]),
    ("Electronics & Communication", [
        "electronics", "communication", "ece", "vlsi", "embedded systems",
        "microcontroller", "arduino", "raspberry pi", "signal processing", "rf",
        "antenna", "fpga", "vhdl", "verilog", "iot", "pcb",
    ]),
    ("Mechanical Engineering", [
        "mechanical engineering", "cad", "fea", "solidworks", "ansys", "autocad",
        "thermodynamics", "fluid mechanics", "manufacturing", "cnc", "production",
        "tool design", "finite element", "mechanical", "hvac", "robotics manufacturing",
    ]),
    ("Civil Engineering", [
        "civil engineering", "structural", "construction", "geotechnical", "surveying",
        "autocad civil", "staad", "revit", "concrete", "highway", "water resources",
    ]),
    ("Software Engineering", [
        "software engineering", "software development", "full stack", "backend", "frontend",
        "web development", "api", "microservices", "devops", "cloud", "aws", "azure",
        "docker", "kubernetes", "react", "node", "django", "fastapi", "spring",
        "java", "golang", "typescript", "software", "programmer", "developer",
    ]),
    ("Data Science", [
        "data science", "data analysis", "data engineering", "bi", "business intelligence",
        "tableau", "power bi", "sql", "statistics", "pandas", "numpy", "r programming",
        "data mining", "etl", "data warehouse",
    ]),
    ("Robotics", [
        "robotics", "ros", "mechatronics", "automation", "motion control",
        "autonomous", "slam", "path planning",
    ]),
    ("Computer Science", [
        "computer science", "cs", "cse", "information technology", "it", "algorithms",
        "data structures", "os", "networking", "database", "programming",
    ]),
    ("Chemical Engineering", [
        "chemical engineering", "process engineering", "chemical", "thermodynamic process",
        "reaction", "refinery", "petrochemical",
    ]),
    ("Biomedical", [
        "biomedical", "bioinformatics", "medical device", "healthcare", "clinical",
    ]),
]


def _infer_domain_from_profile(
    edu_fields: List[str],
    skills: List[str],
    projects: List[Dict],
    raw_text: str,
) -> str:
    """
    Infers candidate's domain from education degree names, skill keywords,
    project titles/descriptions, and raw resume text.
    Returns the best-matched canonical domain label, or 'Unknown' if undetermined.
    """
    # Combine all text signals into one lowercase string for fast scanning
    signals_text = " ".join([
        " ".join(edu_fields),
        " ".join(skills),
        " ".join([
            f"{p.get('title','')} {p.get('description','')} {' '.join(p.get('technologies', []))}"
            for p in projects if isinstance(p, dict)
        ]),
        # Use only first 1000 chars of raw_text to keep it fast
        raw_text[:1000] if raw_text else "",
    ]).lower()

    # Score each domain by keyword hit count
    domain_scores: Dict[str, int] = {}
    for domain_label, keywords in _DOMAIN_SIGNALS:
        hits = sum(1 for kw in keywords if kw in signals_text)
        if hits > 0:
            domain_scores[domain_label] = hits

    if not domain_scores:
        return "Unknown"

    # Return the domain with the most keyword hits
    best_domain = max(domain_scores, key=lambda d: domain_scores[d])
    return best_domain


# ---------------------------------------------------------------------------
# Strengths and Gaps Builder
# ---------------------------------------------------------------------------

def _build_strengths_and_gaps(
    candidate: Candidate,
    job: Job,
    stage_scores: Dict[str, float],
    stage_explanations: Dict[str, str],
    matching_skills: List[str],
    missing_skills: List[str],
) -> Tuple[List[Dict], List[Dict]]:
    """
    Builds evidence-backed strengths and qualification gaps from the scored components.
    Returns: (strengths_list, gaps_list)
    """
    strengths = []
    gaps = []

    # ── Strengths (from high-scoring components) ──
    domain_score = stage_scores.get("domain_match", 0)
    skills_score = stage_scores.get("skills_match", 0)
    proj_score = stage_scores.get("project_relevance", 0)
    exp_score = stage_scores.get("experience_relevance", 0)
    edu_score = stage_scores.get("education_match", 0)

    if domain_score >= 75:
        strengths.append({
            "strength": "Strong Domain Alignment",
            "evidence": stage_explanations.get("domain_match", "Candidate domain matches job requirements.")
        })

    if skills_score >= 65:
        skills_list = matching_skills[:5] if matching_skills else (candidate.skills or [])[:5]
        strengths.append({
            "strength": f"Technical Skill Proficiency ({skills_score:.0f}% match)",
            "evidence": f"Matched {', '.join(skills_list[:4])} against JD requirements." if skills_list else stage_explanations.get("skills_match", "")
        })

    if proj_score >= 60:
        projs = candidate.projects or []
        proj_titles = [p.get("title", "Project") for p in projs[:3] if isinstance(p, dict)]
        strengths.append({
            "strength": f"Relevant Project Portfolio ({len(projs)} project(s))",
            "evidence": f"Demonstrated hands-on work: {', '.join(proj_titles)}." if proj_titles else stage_explanations.get("project_relevance", "")
        })

    if exp_score >= 60:
        exp_entries = candidate.experience or []
        intern_entries = candidate.internships or [] if hasattr(candidate, 'internships') else []
        all_exp = list(exp_entries) + list(intern_entries)
        roles = [e.get("role") or e.get("company") for e in all_exp[:2] if isinstance(e, dict) and (e.get("role") or e.get("company"))]
        strengths.append({
            "strength": "Relevant Professional/Internship Experience",
            "evidence": f"Roles: {', '.join(roles)}." if roles else stage_explanations.get("experience_relevance", "")
        })

    if edu_score >= 75:
        edu_list = candidate.education or []
        first_edu = edu_list[0] if edu_list and isinstance(edu_list[0], dict) else {}
        degree = first_edu.get("degree", "Degree")
        field = first_edu.get("field_of_study") or first_edu.get("major", "")
        strengths.append({
            "strength": f"Matching Academic Qualification",
            "evidence": f"{degree} in {field} aligns with job domain requirements." if field else stage_explanations.get("education_match", "")
        })

    # Minimum 1 strength
    if not strengths:
        top_component = max(stage_scores, key=stage_scores.get) if stage_scores else "skills_match"
        strengths.append({
            "strength": "Core Technical Background",
            "evidence": stage_explanations.get(top_component, f"Candidate demonstrates baseline competency for the {job.title} role.")
        })

    # ── Gaps (from low-scoring components or missing skills) ──
    if domain_score < 50:
        gaps.append({
            "gap": "Domain Mismatch",
            "explanation": stage_explanations.get("domain_match", f"Candidate domain does not match the job domain for {job.title}.")
        })

    if skills_score < 50 and missing_skills:
        gaps.append({
            "gap": f"Missing Required Skills: {', '.join(missing_skills[:4])}",
            "explanation": f"These skills are required for {job.title} but were not found in the resume."
        })

    if exp_score < 40 and (job.experience_years or 0) > 0:
        gaps.append({
            "gap": f"Insufficient Experience ({job.experience_years}+ years required)",
            "explanation": stage_explanations.get("experience_relevance", f"Job requires {job.experience_years}+ years of relevant experience.")
        })

    if proj_score < 40:
        gaps.append({
            "gap": "Limited Relevant Project Portfolio",
            "explanation": stage_explanations.get("project_relevance", f"Few or no projects aligned with {job.title} requirements found.")
        })

    # Minimum 1 gap
    if not gaps:
        gaps.append({
            "gap": "Production-Scale Validation Required",
            "explanation": f"Candidate has not demonstrated explicit large-scale production engineering metrics for {job.title}."
        })

    return strengths[:5], gaps[:4]


# ---------------------------------------------------------------------------
# Main Orchestrator — compute_candidate_scoring_and_confidence
# ---------------------------------------------------------------------------

def compute_candidate_scoring_and_confidence(
    candidate: Candidate,
    job: Job,
    parsed_data: Dict[str, Any],
    ocr_quality: float = 1.0
) -> Tuple[float, Dict[str, Any], Dict[str, Any], Dict[str, Any]]:
    """
    Orchestrates the 9-component deterministic scoring engine.

    Design: Python computes ALL scores from LLM-extracted facts.
    No score ever defaults to 75.0.

    Returns:
        Tuple[overall_score, match_details, candidate_profile, confidence_metrics]
    """
    # ── Pull JD parsed requirements ──
    parsed_jd = {}
    if job.custom_weightage and "_parsed_requirements" in job.custom_weightage:
        parsed_jd = job.custom_weightage["_parsed_requirements"] or {}

    jd_required_skills: List[str] = parsed_jd.get("required_skills") or (job.required_skills or [])
    jd_mandatory_skills: List[str] = parsed_jd.get("mandatory_skills") or []
    jd_preferred_skills: List[str] = parsed_jd.get("preferred_skills") or []
    jd_keywords: List[str] = parsed_jd.get("keywords") or []
    jd_technologies: List[str] = parsed_jd.get("technologies") or []
    jd_certifications: List[str] = parsed_jd.get("certifications") or []
    jd_domain: str = parsed_jd.get("domain") or job.title or "General"
    jd_required_degree: Optional[str] = parsed_jd.get("required_degree")
    jd_experience_years: float = float(parsed_jd.get("experience_years") or job.experience_years or 0.0)

    # ── Pull LLM-extracted candidate facts ──
    cand_domain: str = (
        parsed_data.get("detected_domain")
        or (parsed_data.get("match_details") or {}).get("detected_domain")
        or (candidate.match_details or {}).get("detected_domain")
        or ""
    )
    cand_skills: List[str] = parsed_data.get("skills") or candidate.skills or []
    cand_projects: List[Dict] = parsed_data.get("projects") or candidate.projects or []
    cand_experience: List[Dict] = parsed_data.get("experience") or candidate.experience or []
    cand_internships: List[Dict] = parsed_data.get("internships") or []
    cand_education: List[Dict] = parsed_data.get("education") or candidate.education or []
    cand_certifications: List[str] = parsed_data.get("certifications") or candidate.certifications or []
    raw_text: str = candidate.raw_text or ""

    # Education fields for domain context
    edu_fields = [
        e.get("field_of_study") or e.get("major") or e.get("degree") or ""
        for e in cand_education if isinstance(e, dict)
    ]

    # ── Domain Inference: infer from education/skills/projects when detected_domain is missing ──
    if not cand_domain or cand_domain.lower() in ("unknown", "not specified", "n/a", ""):
        cand_domain = _infer_domain_from_profile(edu_fields, cand_skills, cand_projects, raw_text)
        logger.debug(f"[Stage4] Inferred domain from profile: '{cand_domain}'")

    # ── Augment JD signals: if keywords empty, use required_skills as keywords too ──
    if not jd_keywords and jd_required_skills:
        jd_keywords = list(jd_required_skills)
    if not jd_technologies and jd_required_skills:
        jd_technologies = list(jd_required_skills)


    # ── Compute all 9 component scores ──
    logger.info(f"[Stage4] Scoring candidate '{parsed_data.get('full_name', 'Unknown')}' for job '{job.title}'")

    # 1. Domain Compatibility (30%)
    domain_score, domain_expl = compute_domain_compatibility_score(
        cand_domain, jd_domain, jd_keywords, cand_skills, edu_fields
    )

    # 2. Technical Skill Match (20%)
    skills_score, skills_expl = compute_skills_match_score(
        cand_skills, jd_required_skills, jd_mandatory_skills, jd_preferred_skills
    )

    # 3. Project Relevance (15%)
    proj_score, proj_expl = compute_project_relevance_score(
        cand_projects, jd_keywords, jd_technologies, jd_domain
    )

    # 4. Internship / Experience (10%)
    exp_score, exp_expl = compute_experience_relevance_score(
        cand_experience, cand_internships, jd_domain, jd_keywords, jd_experience_years
    )

    # 5. Semantic Similarity (10%) — read from LLM match_details if available, else use keyword fallback
    m_details_in = parsed_data.get("match_details") or {}
    hybrid_breakdown = m_details_in.get("hybrid_score_breakdown") or {}
    semantic_from_embedding = hybrid_breakdown.get("semantic_similarity_score") or m_details_in.get("semantic_similarity_score")
    sem_score, sem_expl = compute_semantic_similarity_score(
        semantic_from_embedding, raw_text, jd_keywords
    )

    # 6. Education / Degree Match (5%)
    edu_score, edu_expl = compute_education_match_score(
        cand_education, jd_required_degree, jd_domain
    )

    # 7. Certifications (4%)
    cert_score, cert_expl = compute_certifications_score(cand_certifications, jd_certifications)

    # 8. Academic Performance / CGPA (3%)
    first_edu = cand_education[0] if cand_education and isinstance(cand_education[0], dict) else {}
    cgpa_raw = first_edu.get("cgpa")
    tenth_raw = first_edu.get("tenth_percentage")
    twelfth_raw = first_edu.get("twelfth_percentage")

    # Regex fallback from raw text for academic scores
    f_cgpa, f_tenth, f_twelfth = _extract_academic_scores_from_text(raw_text)
    cgpa_val = cgpa_raw if (cgpa_raw and cgpa_raw not in ("N/A", None, "")) else f_cgpa
    tenth_val = tenth_raw if (tenth_raw and tenth_raw not in ("N/A", None, "")) else f_tenth
    twelfth_val = twelfth_raw if (twelfth_raw and twelfth_raw not in ("N/A", None, "")) else f_twelfth

    cgpa_score, cgpa_expl = compute_cgpa_score(cgpa_val, tenth_val, twelfth_val)

    # 9. Resume Quality (2%)
    quality_score, quality_expl = compute_resume_quality_score(parsed_data)

    # 10. Keyword Bonus (1%)
    kw_score, kw_expl = compute_keyword_bonus_score(raw_text, jd_keywords, jd_required_skills)

    # ── Aggregate into component scores dict ──
    component_scores = {
        "domain_match": domain_score,
        "skills_match": skills_score,
        "project_relevance": proj_score,
        "experience_relevance": exp_score,
        "semantic_similarity": sem_score,
        "education_match": edu_score,
        "certifications_match": cert_score,
        "cgpa_performance": cgpa_score,
        "resume_quality": quality_score,
        "keyword_bonus": kw_score,
    }

    # ── Compute final weighted score ──
    overall_score, score_breakdown = compute_final_weighted_score(component_scores)

    logger.info(
        f"[Stage4] Score breakdown for '{parsed_data.get('full_name', 'Unknown')}': "
        f"domain={domain_score:.1f}, skills={skills_score:.1f}, projects={proj_score:.1f}, "
        f"exp={exp_score:.1f}, edu={edu_score:.1f}, cgpa={cgpa_score:.1f} → FINAL={overall_score:.1f}"
    )

    # ── Determine matching / missing skills ──
    jd_all_skills_lower = {s.lower().strip() for s in jd_required_skills + jd_mandatory_skills}
    cand_skills_lower = {s.lower().strip() for s in cand_skills}
    matching_skills = [s for s in jd_required_skills + jd_mandatory_skills if s.lower().strip() in cand_skills_lower]
    missing_skills = [s for s in jd_required_skills + jd_mandatory_skills if s.lower().strip() not in cand_skills_lower]

    # ── Hiring recommendation ──
    if overall_score >= 85.0:
        hiring_rec = "Strong Hire"
    elif overall_score >= 70.0:
        hiring_rec = "Hire"
    elif overall_score >= 55.0:
        hiring_rec = "Borderline"
    else:
        hiring_rec = "Reject"

    # ── Stage scores and explanations for UI display ──
    stage_scores = {
        "domain_match": domain_score,
        "skills_match": skills_score,
        "project_relevance": proj_score,
        "experience_relevance": exp_score,
        "education_match": edu_score,
        "cgpa_performance": cgpa_score,
        "certifications_match": cert_score,
        "resume_quality": quality_score,
    }

    stage_explanations = {
        "domain_match": domain_expl,
        "skills_match": skills_expl,
        "project_relevance": proj_expl,
        "experience_relevance": exp_expl,
        "education_match": edu_expl,
        "cgpa_performance": cgpa_expl,
        "certifications_match": cert_expl,
        "resume_quality": quality_expl,
    }

    # ── Build match details ──
    m_details: Dict[str, Any] = {
        "matching_skills": matching_skills,
        "missing_skills": missing_skills[:8],
        "detected_domain": cand_domain,
        "hiring_recommendation": hiring_rec,
        "stage_scores": stage_scores,
        "stage_explanations": stage_explanations,
        "score_breakdown": score_breakdown,
        "score_weights": SCORE_WEIGHTS,
    }

    # ── Build strengths and gaps ──
    strengths, gaps = _build_strengths_and_gaps(
        candidate, job, stage_scores, stage_explanations, matching_skills, missing_skills
    )

    # ── Extract academic display values ──
    degree = first_edu.get("degree") or "B.Tech / B.E."
    branch = first_edu.get("field_of_study") or first_edu.get("major") or "Not specified"
    if not cgpa_val or cgpa_val == "N/A":
        cgpa_val = "N/A"
    if not tenth_val or tenth_val == "N/A":
        tenth_val = "N/A"
    if not twelfth_val or twelfth_val == "N/A":
        twelfth_val = "N/A"

    # ── Candidate profile ──
    category = (
        "Excellent Match" if overall_score >= 85.0 else
        "Good Match" if overall_score >= 70.0 else
        "Average Match" if overall_score >= 55.0 else
        "Low Match"
    )

    profile = dict(parsed_data.get("candidate_profile") or {})
    profile["candidate_category"] = category
    profile["hiring_probability"] = round(min(overall_score / 100.0, 0.98), 2)
    profile["confidence_score"] = round(ocr_quality, 2)
    profile["professional_summary"] = candidate.summary or parsed_data.get("summary") or ""
    profile["verified_strengths"] = strengths
    profile["qualification_gaps"] = gaps
    profile["report"] = {
        "overall_match_score": overall_score,
        "skills_match_score": skills_score,
        "domain_match_score": domain_score,
        "projects_match_score": proj_score,
        "experience_match_score": exp_score,
        "education_match_score": edu_score,
        "certifications_match_score": cert_score,
        "resume_quality_score": quality_score,
        "degree": degree,
        "branch": branch,
        "cgpa": cgpa_val,
        "tenth_percentage": tenth_val,
        "twelfth_percentage": twelfth_val,
        "expected_role": job.title,
        "detected_domain": cand_domain,
        "strengths": [s.get("strength") for s in strengths if isinstance(s, dict)],
        "weaknesses": [g.get("gap") for g in gaps if isinstance(g, dict)],
        "missing_skills": missing_skills[:6],
        "interview_difficulty": (
            "Expert" if overall_score >= 85.0 else
            "Intermediate" if overall_score >= 70.0 else
            "Basic"
        ),
        "interview_questions": [
            q.get("question")
            for q in (candidate.interview_kit or parsed_data.get("interview_kit", {})).get(
                "candidate_specific_questions", []
            )[:3]
            if isinstance(q, dict)
        ],
        "hiring_recommendation": hiring_rec,
    }

    # ── Confidence metrics ──
    skills_conf = round(min(len(cand_skills) * 0.15 + 0.40, 0.98), 2)
    exp_conf = round(min((len(cand_experience) + len(cand_internships)) * 0.25 + 0.45, 0.95), 2)
    edu_conf = 0.92 if cand_education else 0.60
    proj_conf = round(min(len(cand_projects) * 0.20 + 0.40, 0.95), 2)
    overall_conf = round(
        (skills_conf * 0.35 + exp_conf * 0.25 + edu_conf * 0.15 + proj_conf * 0.25) * ocr_quality, 2
    )

    confidence_metrics = {
        "skills_confidence": skills_conf,
        "experience_confidence": exp_conf,
        "education_confidence": edu_conf,
        "projects_confidence": proj_conf,
        "overall_confidence": overall_conf,
        "ocr_quality_score": ocr_quality,
    }

    return overall_score, m_details, profile, confidence_metrics


# ---------------------------------------------------------------------------
# Legacy ensure_factual_strengths_and_gaps (kept for any external callers)
# ---------------------------------------------------------------------------

def ensure_factual_strengths_and_gaps(
    candidate: Candidate,
    job: Job,
    profile: Dict[str, Any],
    match_details: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Kept for backward compatibility. The new orchestrator builds strengths/gaps internally.
    If called externally, delegates to _build_strengths_and_gaps with available data.
    """
    prof = dict(profile or {})

    if not prof.get("verified_strengths") or not prof.get("qualification_gaps"):
        stage_scores = match_details.get("stage_scores") or {}
        stage_expl = match_details.get("stage_explanations") or {}
        matching = match_details.get("matching_skills") or []
        missing = match_details.get("missing_skills") or []
        strengths, gaps = _build_strengths_and_gaps(
            candidate, job, stage_scores, stage_expl, matching, missing
        )
        prof["verified_strengths"] = strengths
        prof["qualification_gaps"] = gaps

    return prof
