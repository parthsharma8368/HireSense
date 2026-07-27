"""
HireSense AI — Deterministic Candidate Ranking Engine

This module contains 9 deterministic Python scoring functions.
DESIGN PRINCIPLE: Every score is computed from concrete resume evidence vs JD requirements.
The LLM extracts facts. Python computes the scores. No component ever defaults to 75.0.

Weighted Scoring Model:
  Domain Compatibility      30%
  Technical Skill Match     20%
  Project Relevance         15%
  Internship / Experience   10%
  Semantic Similarity       10%
  Education / Degree Match   5%
  Certifications             4%
  Academic Performance       3%
  Resume Quality             2%
  Keyword Bonus              1%
"""
import re
import logging
from typing import Dict, Any, Tuple, List, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Domain Taxonomy — Maps domain labels to canonical groups
# ---------------------------------------------------------------------------

DOMAIN_GROUPS: Dict[str, List[str]] = {
    "electrical_engineering": [
        "electrical", "eee", "electrical engineering", "power systems", "power electronics",
        "electrical machines", "circuit theory", "control systems", "plc", "scada",
        "matlab", "simulink", "switchgear", "high voltage", "transformer",
        "drives", "induction motor", "automation", "industrial automation",
        "electrical & computer", "electrical and computer"
    ],
    "mechanical_engineering": [
        "mechanical", "mechanical engineering", "thermodynamics", "fluid mechanics",
        "manufacturing", "cad", "catia", "solidworks", "ansys", "hvac",
        "automotive", "aerospace", "production engineering"
    ],
    "civil_engineering": [
        "civil", "civil engineering", "structural", "geotechnical", "construction",
        "surveying", "autocad", "staad", "primavera"
    ],
    "electronics_embedded": [
        "electronics", "embedded", "vlsi", "fpga", "microcontroller", "arduino",
        "raspberry pi", "pcb", "signal processing", "dsp", "iot", "rfid",
        "electronics and communication", "ece"
    ],
    "mechatronics_robotics": [
        "mechatronics", "robotics", "ros", "automation", "servo", "actuator",
        "mechatronic", "industrial robot"
    ],
    "ai_ml": [
        "ai", "ml", "machine learning", "deep learning", "nlp", "natural language",
        "computer vision", "data science", "artificial intelligence", "neural network",
        "llm", "generative ai", "reinforcement learning", "ai/ml"
    ],
    "software_engineering": [
        "software", "software engineering", "backend", "frontend", "full stack",
        "web development", "fullstack", "full-stack", "application development"
    ],
    "cloud_devops": [
        "cloud", "devops", "aws", "gcp", "azure", "kubernetes", "docker",
        "ci/cd", "infrastructure", "sre", "site reliability"
    ],
    "data_engineering": [
        "data engineering", "etl", "data pipeline", "spark", "hadoop", "kafka",
        "data warehouse", "airflow", "databricks"
    ],
    "cybersecurity": [
        "cybersecurity", "security", "penetration testing", "ethical hacking",
        "network security", "soc", "siem", "vulnerability"
    ],
}


def _canonicalize_domain(domain_str: str) -> str:
    """Maps a raw domain string to a canonical group key."""
    s = (domain_str or "").lower().strip()
    for group_key, keywords in DOMAIN_GROUPS.items():
        for kw in keywords:
            if kw in s:
                return group_key
    return "other"


def _domains_compatible(cand_domain: str, job_domain: str) -> Tuple[float, str]:
    """
    Returns (compatibility_score 0-100, reason_string) based on canonical group matching.
    Perfect match = 100, same broad group = 75, adjacent group = 45, unrelated = 15.
    """
    c = _canonicalize_domain(cand_domain)
    j = _canonicalize_domain(job_domain)

    if c == j:
        return 100.0, f"Candidate domain '{cand_domain}' is a direct match for job domain '{job_domain}'."

    # Define adjacency table
    adjacent: Dict[str, List[str]] = {
        "electrical_engineering": ["electronics_embedded", "mechatronics_robotics"],
        "electronics_embedded": ["electrical_engineering", "mechatronics_robotics", "ai_ml"],
        "mechatronics_robotics": ["electrical_engineering", "electronics_embedded", "mechanical_engineering"],
        "mechanical_engineering": ["mechatronics_robotics", "civil_engineering"],
        "ai_ml": ["software_engineering", "data_engineering", "electronics_embedded"],
        "software_engineering": ["ai_ml", "cloud_devops", "data_engineering"],
        "cloud_devops": ["software_engineering", "data_engineering"],
        "data_engineering": ["ai_ml", "software_engineering", "cloud_devops"],
        "cybersecurity": ["software_engineering", "cloud_devops"],
        "civil_engineering": ["mechanical_engineering"],
    }

    if j in adjacent.get(c, []):
        return 45.0, (
            f"Candidate domain '{cand_domain}' is adjacent to but not identical to job domain '{job_domain}'. "
            f"Partial relevance detected."
        )

    # Pure mismatch (e.g. AI/ML candidate for Electrical Engineering role)
    return 15.0, (
        f"Candidate domain '{cand_domain}' is fundamentally mismatched with job domain '{job_domain}'. "
        f"No significant domain overlap detected."
    )


# ---------------------------------------------------------------------------
# 1. Domain Compatibility Score  (Weight: 30%)
# ---------------------------------------------------------------------------

def compute_domain_compatibility_score(
    cand_domain: str,
    job_domain: str,
    jd_keywords: List[str],
    cand_skills: List[str],
    cand_education_fields: List[str],
) -> Tuple[float, str]:
    """
    Computes domain compatibility [0-100] using:
    - Canonical group matching (primary signal)
    - JD keyword overlap with candidate skills (secondary signal)
    - Education field relevance (tertiary signal)

    Returns: (score, explanation)
    """
    base_score, base_reason = _domains_compatible(cand_domain, job_domain)

    # Secondary: check if candidate has JD domain keywords in their skills/education
    jd_kw_lower = {k.lower() for k in jd_keywords}
    cand_terms = {s.lower() for s in cand_skills} | {f.lower() for f in cand_education_fields}

    overlap = jd_kw_lower & cand_terms
    keyword_bonus = min(len(overlap) * 3.0, 15.0)  # Up to +15 bonus

    # Education field alignment bonus
    edu_bonus = 0.0
    job_domain_lower = job_domain.lower()
    for edu_field in cand_education_fields:
        if any(kw in edu_field.lower() for kw in job_domain_lower.split()):
            edu_bonus = 10.0
            break

    final_score = min(base_score + keyword_bonus + edu_bonus, 100.0)
    final_score = round(final_score, 1)

    detail = base_reason
    if overlap:
        detail += f" Keyword alignment found: {', '.join(list(overlap)[:5])}."
    if edu_bonus > 0:
        detail += " Education field aligns with job domain."

    logger.debug(f"[Domain] base={base_score}, kw_bonus={keyword_bonus:.1f}, edu_bonus={edu_bonus}, final={final_score}")
    return final_score, detail


# ---------------------------------------------------------------------------
# 2. Technical Skill Match Score  (Weight: 20%)
# ---------------------------------------------------------------------------

def compute_skills_match_score(
    cand_skills: List[str],
    jd_required_skills: List[str],
    jd_mandatory_skills: List[str],
    jd_preferred_skills: List[str],
) -> Tuple[float, str]:
    """
    Computes skill match [0-100]:
    - Mandatory skills matched = 60% of score
    - Required skills matched = 30% of score
    - Preferred skills matched = 10% of score

    Returns: (score, explanation)
    """
    cand_set = {s.lower().strip() for s in cand_skills if s}

    def _fuzzy_match(skill: str, candidate_set: set) -> bool:
        """Checks if a skill exists in candidate set with partial matching."""
        skill_lower = skill.lower().strip()
        if skill_lower in candidate_set:
            return True
        # Partial: if skill word appears in any candidate skill
        for cs in candidate_set:
            if skill_lower in cs or cs in skill_lower:
                return True
        return False

    # Mandatory skills (highest weight)
    mandatory_matched = []
    mandatory_missing = []
    for s in jd_mandatory_skills:
        if _fuzzy_match(s, cand_set):
            mandatory_matched.append(s)
        else:
            mandatory_missing.append(s)

    # Required skills
    required_matched = []
    required_missing = []
    for s in jd_required_skills:
        if _fuzzy_match(s, cand_set):
            required_matched.append(s)
        else:
            required_missing.append(s)

    # Preferred skills
    preferred_matched = []
    for s in jd_preferred_skills:
        if _fuzzy_match(s, cand_set):
            preferred_matched.append(s)

    # Compute weighted score
    mandatory_score = (len(mandatory_matched) / max(len(jd_mandatory_skills), 1)) * 60.0 if jd_mandatory_skills else 60.0
    required_score = (len(required_matched) / max(len(jd_required_skills), 1)) * 30.0 if jd_required_skills else 30.0
    preferred_score = (len(preferred_matched) / max(len(jd_preferred_skills), 1)) * 10.0 if jd_preferred_skills else 5.0

    # If no JD skills at all, score on raw candidate skill count
    if not jd_mandatory_skills and not jd_required_skills and not jd_preferred_skills:
        raw_score = min(len(cand_skills) * 5.0 + 30.0, 85.0)
        return round(raw_score, 1), f"No specific skills in JD. Candidate has {len(cand_skills)} skills listed."

    total = round(mandatory_score + required_score + preferred_score, 1)

    # Explanation
    parts = []
    if mandatory_matched:
        parts.append(f"Mandatory skills matched: {', '.join(mandatory_matched[:5])}")
    if mandatory_missing:
        parts.append(f"Mandatory skills missing: {', '.join(mandatory_missing[:4])}")
    if required_matched:
        parts.append(f"Required skills matched: {', '.join(required_matched[:5])}")
    if preferred_matched:
        parts.append(f"Preferred skills matched: {', '.join(preferred_matched[:3])}")
    explanation = ". ".join(parts) + "." if parts else "No skill overlap found with JD requirements."

    logger.debug(f"[Skills] mand={mandatory_score:.1f}, req={required_score:.1f}, pref={preferred_score:.1f}, total={total}")
    return min(total, 100.0), explanation


# ---------------------------------------------------------------------------
# 3. Project Relevance Score  (Weight: 15%)
# ---------------------------------------------------------------------------

def compute_project_relevance_score(
    projects: List[Dict[str, Any]],
    jd_keywords: List[str],
    jd_technologies: List[str],
    job_domain: str,
) -> Tuple[float, str]:
    """
    Computes project relevance [0-100]:
    - Number of projects: base score
    - Technology overlap per project with JD
    - Domain alignment of project descriptions

    Returns: (score, explanation)
    """
    if not projects:
        return 20.0, "No projects found in resume. Project section is absent or empty."

    jd_tech_lower = {t.lower() for t in jd_technologies}
    jd_kw_lower = {k.lower() for k in jd_keywords}
    domain_lower = job_domain.lower()
    domain_words = set(domain_lower.split())

    # All JD signals combined
    all_jd_signals = jd_tech_lower | jd_kw_lower

    matched_projects = []
    total_overlap_score = 0.0

    for proj in projects:
        if not isinstance(proj, dict):
            continue
        title = (proj.get("title") or "").lower()
        desc = (proj.get("description") or "").lower()
        techs = [t.lower() for t in (proj.get("technologies") or [])]

        # Check domain alignment in title/desc
        domain_hit = any(dw in title or dw in desc for dw in domain_words if len(dw) > 3)

        # Check tech overlap
        proj_terms = set(techs) | set(title.split()) | set(desc.split())
        overlap = proj_terms & all_jd_signals
        overlap_count = len(overlap)

        if overlap_count >= 2 or domain_hit:
            matched_projects.append(proj.get("title", "Unnamed Project"))
            total_overlap_score += min(overlap_count * 8.0 + (10.0 if domain_hit else 0.0), 35.0)

    if not matched_projects:
        # Candidate has projects but none are relevant to this JD
        base = min(len(projects) * 8.0 + 15.0, 40.0)
        return round(base, 1), (
            f"Found {len(projects)} project(s) in resume but none show clear alignment with '{job_domain}' requirements or JD technologies."
        )

    # Scale to 0-100
    project_count_bonus = min(len(projects) * 5.0, 20.0)
    raw_score = min(total_overlap_score + project_count_bonus, 100.0)

    explanation = (
        f"{len(matched_projects)} of {len(projects)} project(s) show relevance to '{job_domain}': "
        f"{', '.join(matched_projects[:3])}."
    )

    logger.debug(f"[Projects] matched={len(matched_projects)}, raw_score={raw_score:.1f}")
    return round(raw_score, 1), explanation


# ---------------------------------------------------------------------------
# 4. Internship / Experience Relevance Score  (Weight: 10%)
# ---------------------------------------------------------------------------

def compute_experience_relevance_score(
    experience: List[Dict[str, Any]],
    internships: List[Dict[str, Any]],
    jd_domain: str,
    jd_keywords: List[str],
    jd_experience_years: float,
) -> Tuple[float, str]:
    """
    Computes experience relevance [0-100]:
    - Total years vs required years
    - Role / description domain alignment
    - Technology overlap

    Returns: (score, explanation)
    """
    all_exp = list(experience or []) + list(internships or [])

    if not all_exp:
        if jd_experience_years <= 0:
            return 55.0, "No professional experience listed; entry-level role with no minimum experience requirement."
        return 25.0, f"No internship or professional experience found. Job requires {jd_experience_years}+ years."

    jd_kw_lower = {k.lower() for k in jd_keywords}
    domain_words = set(jd_domain.lower().split())
    total_years = 0.0
    relevant_roles = []
    relevant_techs = []

    for exp in all_exp:
        if not isinstance(exp, dict):
            continue
        role = (exp.get("role") or "").lower()
        desc = (exp.get("description") or "").lower()
        techs = [t.lower() for t in (exp.get("technologies") or [])]
        years = float(exp.get("years") or exp.get("duration_months", 0) / 12.0 or 0)
        total_years += years

        # Check domain alignment
        is_relevant = any(dw in role or dw in desc for dw in domain_words if len(dw) > 3)
        tech_overlap = set(techs) & jd_kw_lower

        if is_relevant or len(tech_overlap) >= 1:
            relevant_roles.append(exp.get("role") or exp.get("company") or "Role")
            relevant_techs.extend(list(tech_overlap)[:3])

    # Years match score
    if jd_experience_years > 0:
        years_score = min((total_years / jd_experience_years) * 60.0, 60.0)
    else:
        years_score = min(total_years * 10.0 + 40.0, 60.0)

    # Relevance score
    relevance_score = min(len(relevant_roles) * 15.0 + min(len(relevant_techs) * 3.0, 15.0), 40.0)
    total = round(min(years_score + relevance_score, 100.0), 1)

    parts = []
    if total_years > 0:
        parts.append(f"{total_years:.1f} years of total experience")
    if relevant_roles:
        parts.append(f"Relevant roles: {', '.join(relevant_roles[:3])}")
    if relevant_techs:
        parts.append(f"Matching technologies: {', '.join(list(set(relevant_techs))[:4])}")
    explanation = ". ".join(parts) + "." if parts else "Experience listed but no clear domain alignment found."

    logger.debug(f"[Experience] years={total_years:.1f}, years_score={years_score:.1f}, relevance={relevance_score:.1f}, total={total}")
    return total, explanation


# ---------------------------------------------------------------------------
# 5. Education / Degree Match Score  (Weight: 5%)
# ---------------------------------------------------------------------------

def compute_education_match_score(
    education: List[Dict[str, Any]],
    jd_required_degree: Optional[str],
    jd_domain: str,
) -> Tuple[float, str]:
    """
    Computes education match [0-100]:
    - Degree field vs JD required degree
    - Degree field vs job domain

    Returns: (score, explanation)
    """
    if not education:
        return 40.0, "No education details found in resume."

    first_edu = education[0] if education else {}
    degree = (first_edu.get("degree") or "").lower()
    field = (first_edu.get("field_of_study") or first_edu.get("major") or "").lower()
    school = first_edu.get("school") or "Institution not specified"

    combined = f"{degree} {field}"
    domain_words = set(jd_domain.lower().split())
    req_deg_lower = (jd_required_degree or "").lower()

    # Check JD-specified required degree
    req_match = False
    if req_deg_lower:
        req_match = any(w in combined for w in req_deg_lower.split() if len(w) > 3)

    # Check domain alignment in degree/field
    domain_match = any(dw in combined for dw in domain_words if len(dw) > 3)

    # Also check if the education field directly matches canonical domain
    canon_cand = _canonicalize_domain(field or degree)
    canon_job = _canonicalize_domain(jd_domain)
    canonical_match = (canon_cand == canon_job)

    if canonical_match or (req_match and domain_match):
        score, note = 100.0, f"Degree '{degree.title()}' in '{field.title()}' from {school} directly matches job domain '{jd_domain}'."
    elif req_match or domain_match or canonical_match:
        score, note = 80.0, f"Degree '{degree.title()}' in '{field.title()}' from {school} partially aligns with job domain '{jd_domain}'."
    else:
        score, note = 45.0, (
            f"Degree '{degree.title()}' in '{field.title()}' from {school} does not strongly match "
            f"the required domain '{jd_domain}' or specified degree requirement '{jd_required_degree}'."
        )

    return round(score, 1), note


# ---------------------------------------------------------------------------
# 6. Academic Performance Score  (Weight: 3%)
# ---------------------------------------------------------------------------

def compute_cgpa_score(
    cgpa_str: Optional[str],
    tenth_str: Optional[str],
    twelfth_str: Optional[str],
) -> Tuple[float, str]:
    """
    Computes academic performance [0-100]:
    - CGPA: primary signal (scaled to 0-100)
    - 10th + 12th percentage: secondary signals

    Returns: (score, explanation)
    """
    parts = []

    # Parse CGPA
    cgpa_score = 0.0
    cgpa_display = None
    if cgpa_str and cgpa_str not in ("N/A", "null", "None", ""):
        m = re.search(r"([0-9]+(?:\.[0-9]+)?)", str(cgpa_str))
        if m:
            val = float(m.group(1))
            # Detect scale: if > 10, assume percentage
            if val > 10.0:
                cgpa_score = min(val, 100.0)
                cgpa_display = f"{val:.1f}%"
            else:
                cgpa_score = (val / 10.0) * 100.0
                cgpa_display = f"{val:.2f}/10"
            parts.append(f"CGPA: {cgpa_display}")

    # Parse 10th
    tenth_score = 0.0
    if tenth_str and tenth_str not in ("N/A", "null", "None", ""):
        m = re.search(r"([0-9]+(?:\.[0-9]+)?)", str(tenth_str))
        if m:
            tenth_score = min(float(m.group(1)), 100.0)
            parts.append(f"10th: {tenth_str}")

    # Parse 12th
    twelfth_score = 0.0
    if twelfth_str and twelfth_str not in ("N/A", "null", "None", ""):
        m = re.search(r"([0-9]+(?:\.[0-9]+)?)", str(twelfth_str))
        if m:
            twelfth_score = min(float(m.group(1)), 100.0)
            parts.append(f"12th: {twelfth_str}")

    # Weighted combine: CGPA 60%, 10th 20%, 12th 20%
    if cgpa_score > 0 or tenth_score > 0 or twelfth_score > 0:
        total = (cgpa_score * 0.6) + (tenth_score * 0.2) + (twelfth_score * 0.2)
        explanation = "Academic scores: " + ", ".join(parts) + "." if parts else "Academic scores found."
    else:
        total = 40.0
        explanation = "Academic scores (CGPA, 10th, 12th) not explicitly found in resume."

    return round(total, 1), explanation


# ---------------------------------------------------------------------------
# 7. Certifications Score  (Weight: 4%)
# ---------------------------------------------------------------------------

def compute_certifications_score(
    certifications: List[str],
    jd_certifications: List[str],
) -> Tuple[float, str]:
    """
    Computes certifications match [0-100]:
    - JD-specified certifications matched
    - General certification count bonus

    Returns: (score, explanation)
    """
    if not certifications:
        if not jd_certifications:
            return 50.0, "No certifications on resume; none required by JD."
        return 20.0, f"No certifications on resume. JD mentions: {', '.join(jd_certifications[:3])}."

    cand_cert_lower = {c.lower() for c in certifications}
    jd_cert_lower = {c.lower() for c in jd_certifications}

    # Fuzzy JD certification match
    matched = []
    for jc in jd_cert_lower:
        for cc in cand_cert_lower:
            if jc in cc or cc in jc:
                matched.append(jc)
                break

    # General certification count bonus (max 40 points)
    count_bonus = min(len(certifications) * 12.0, 40.0)

    # JD match bonus (max 60 points)
    if jd_certifications:
        jd_match_bonus = (len(matched) / len(jd_certifications)) * 60.0
    else:
        jd_match_bonus = 30.0  # No JD cert requirement = neutral

    total = round(min(count_bonus + jd_match_bonus, 100.0), 1)

    if matched:
        explanation = f"{len(matched)} JD-required certification(s) matched: {', '.join(matched[:3])}. Total {len(certifications)} certification(s) on resume."
    else:
        explanation = f"{len(certifications)} certification(s) on resume but none match JD-specified certifications ({', '.join(jd_certifications[:3]) if jd_certifications else 'none required'})."

    return total, explanation


# ---------------------------------------------------------------------------
# 8. Resume Quality Score  (Weight: 2%)
# ---------------------------------------------------------------------------

def compute_resume_quality_score(
    parsed_data: Dict[str, Any],
) -> Tuple[float, str]:
    """
    Computes resume quality [0-100] based on completeness and richness:
    - Presence of key sections (contact, education, skills, projects, experience)
    - Number of skills, projects, experience entries
    - Presence of links (GitHub, LinkedIn, portfolio)

    Returns: (score, explanation)
    """
    score = 0.0
    notes = []

    # Contact info (15 pts)
    has_email = bool(parsed_data.get("email"))
    has_phone = bool(parsed_data.get("phone"))
    contact_score = (10.0 if has_email else 0.0) + (5.0 if has_phone else 0.0)
    score += contact_score

    # Education (15 pts)
    edu = parsed_data.get("education") or []
    if edu:
        score += 15.0
    else:
        notes.append("Missing education section")

    # Skills (20 pts)
    skills = parsed_data.get("skills") or []
    skill_score = min(len(skills) * 2.0, 20.0)
    score += skill_score
    if len(skills) >= 8:
        notes.append(f"{len(skills)} skills listed")

    # Projects (20 pts)
    projects = parsed_data.get("projects") or []
    proj_score = min(len(projects) * 7.0, 20.0)
    score += proj_score
    if projects:
        notes.append(f"{len(projects)} project(s)")

    # Experience (20 pts)
    exp = parsed_data.get("experience") or []
    intern = parsed_data.get("internships") or []
    exp_score = min((len(exp) + len(intern)) * 8.0, 20.0)
    score += exp_score

    # Professional links (10 pts)
    links = 0
    for field in ["github", "linkedin", "portfolio"]:
        if parsed_data.get(field):
            links += 1
    score += min(links * 3.5, 10.0)

    total = round(min(score, 100.0), 1)
    explanation = f"Resume quality: {', '.join(notes) if notes else 'basic profile detected'}."
    if total >= 80:
        explanation = f"Well-structured resume with {', '.join(notes)}."
    elif total >= 60:
        explanation = f"Adequate resume. {', '.join(notes) if notes else 'Some sections present'}."
    else:
        explanation = f"Sparse resume. Missing several key sections. {', '.join(notes) if notes else ''}."

    return total, explanation


# ---------------------------------------------------------------------------
# 9. Semantic Similarity Score  (Weight: 10%)
# ---------------------------------------------------------------------------

def compute_semantic_similarity_score(
    semantic_score: Optional[float],
    raw_text: str,
    jd_keywords: List[str],
) -> Tuple[float, str]:
    """
    Wraps the semantic similarity score from embeddings pipeline.
    Falls back to keyword density if embedding not available.

    Returns: (score, explanation)
    """
    if semantic_score is not None and 0.0 <= semantic_score <= 100.0:
        return round(semantic_score, 1), f"Semantic embedding similarity: {semantic_score:.1f}%."

    # Fallback: keyword density score
    if not raw_text or not jd_keywords:
        return 40.0, "Semantic similarity not available; no embeddings computed."

    text_lower = raw_text.lower()
    hits = sum(1 for kw in jd_keywords if kw.lower() in text_lower)
    density_score = min(hits / max(len(jd_keywords), 1) * 80.0 + 20.0, 80.0)
    return round(density_score, 1), (
        f"Semantic embedding not available. Keyword density fallback: {hits}/{len(jd_keywords)} JD keywords found in resume."
    )


# ---------------------------------------------------------------------------
# Final Weighted Score Computation
# ---------------------------------------------------------------------------

SCORE_WEIGHTS = {
    "domain_match": 0.30,
    "skills_match": 0.20,
    "project_relevance": 0.15,
    "experience_relevance": 0.10,
    "semantic_similarity": 0.10,
    "education_match": 0.05,
    "certifications_match": 0.04,
    "cgpa_performance": 0.03,
    "resume_quality": 0.02,
    "keyword_bonus": 0.01,
}


def compute_keyword_bonus_score(
    raw_text: str,
    jd_keywords: List[str],
    jd_required_skills: List[str],
) -> Tuple[float, str]:
    """Computes a keyword density bonus (1% weight)."""
    all_kw = list(set(jd_keywords + jd_required_skills))
    if not all_kw or not raw_text:
        return 50.0, "No keywords to match."
    text_lower = raw_text.lower()
    hits = sum(1 for kw in all_kw if kw.lower() in text_lower)
    score = min((hits / max(len(all_kw), 1)) * 100.0, 100.0)
    return round(score, 1), f"Keyword coverage: {hits}/{len(all_kw)} JD keywords present in resume."


def compute_final_weighted_score(
    component_scores: Dict[str, float],
) -> Tuple[float, Dict[str, Any]]:
    """
    Applies weights to all component scores and returns final weighted score.

    Args:
        component_scores: Dict mapping score name to value (0-100)

    Returns:
        (final_score_0_100, breakdown_dict)
    """
    weighted = 0.0
    breakdown = {}

    for key, weight in SCORE_WEIGHTS.items():
        raw = float(component_scores.get(key, 0.0))
        weighted += raw * weight
        breakdown[key] = {
            "score": round(raw, 1),
            "weight": weight,
            "contribution": round(raw * weight, 2),
        }

    final_score = round(min(max(weighted, 0.0), 100.0), 1)

    # Apply strict Domain Mismatch Penalty if candidate domain is mismatched (< 50)
    domain_score = float(component_scores.get("domain_match", 100.0))
    if domain_score < 25.0:
        # Severe domain mismatch (e.g. Mechatronics / Civil / Mechanical vs AI/ML or Software Engineering)
        penalty_factor = 0.55  # 45% reduction
        final_score = round(final_score * penalty_factor, 1)
        breakdown["_domain_mismatch_penalty"] = {
            "type": "Severe Domain Mismatch",
            "penalty_factor": penalty_factor,
            "deduction_percentage": "45%"
        }
    elif domain_score < 50.0:
        # Moderate domain mismatch
        penalty_factor = 0.75  # 25% reduction
        final_score = round(final_score * penalty_factor, 1)
        breakdown["_domain_mismatch_penalty"] = {
            "type": "Moderate Domain Mismatch",
            "penalty_factor": penalty_factor,
            "deduction_percentage": "25%"
        }

    breakdown["_final_weighted_score"] = final_score

    logger.info(f"[Ranking] Final weighted score (after domain penalty check): {final_score:.1f}")
    return final_score, breakdown


# ---------------------------------------------------------------------------
# Legacy Compatibility — compute_hybrid_score (kept for backward compat)
# ---------------------------------------------------------------------------

def compute_hybrid_score(
    candidate,  # Candidate model instance
    job,  # Job model instance
    semantic_score: float
) -> Tuple[float, Dict[str, Any]]:
    """
    Legacy function kept for backward compatibility with old callers.
    Routes to the new deterministic engine.
    """
    from backend.app.services.intelligence.retrieval import calculate_total_experience

    parsed_jd = (job.custom_weightage or {}).get("_parsed_requirements") or {}
    jd_required = parsed_jd.get("required_skills") or job.required_skills or []
    jd_mandatory = parsed_jd.get("mandatory_skills") or []
    jd_preferred = parsed_jd.get("preferred_skills") or []
    jd_keywords = parsed_jd.get("keywords") or []
    jd_technologies = parsed_jd.get("technologies") or []
    jd_domain = parsed_jd.get("domain") or job.title or ""
    jd_certifications = parsed_jd.get("certifications") or []
    jd_experience_years = float(parsed_jd.get("experience_years") or job.experience_years or 0)

    cand_domain = getattr(candidate, "detected_domain", "") or ""
    cand_skills = list(candidate.skills or [])
    cand_projects = list(candidate.projects or [])
    cand_experience = list(candidate.experience or [])
    cand_education = list(candidate.education or [])
    cand_certifications = list(candidate.certifications or [])
    raw_text = candidate.raw_text or ""

    edu_fields = [e.get("field_of_study") or e.get("degree") or "" for e in cand_education if isinstance(e, dict)]

    domain_score, _ = compute_domain_compatibility_score(cand_domain, jd_domain, jd_keywords, cand_skills, edu_fields)
    skills_score, _ = compute_skills_match_score(cand_skills, jd_required, jd_mandatory, jd_preferred)
    proj_score, _ = compute_project_relevance_score(cand_projects, jd_keywords, jd_technologies, jd_domain)
    exp_score, _ = compute_experience_relevance_score(cand_experience, [], jd_domain, jd_keywords, jd_experience_years)
    edu_score, _ = compute_education_match_score(cand_education, parsed_jd.get("required_degree"), jd_domain)
    sem_score, _ = compute_semantic_similarity_score(semantic_score, raw_text, jd_keywords)
    cert_score, _ = compute_certifications_score(cand_certifications, jd_certifications)
    kw_score, _ = compute_keyword_bonus_score(raw_text, jd_keywords, jd_required)
    qual_score, _ = compute_resume_quality_score({
        "education": cand_education, "skills": cand_skills,
        "projects": cand_projects, "experience": cand_experience,
    })

    component_scores = {
        "domain_match": domain_score,
        "skills_match": skills_score,
        "project_relevance": proj_score,
        "experience_relevance": exp_score,
        "semantic_similarity": sem_score,
        "education_match": edu_score,
        "certifications_match": cert_score,
        "cgpa_performance": 60.0,
        "resume_quality": qual_score,
        "keyword_bonus": kw_score,
    }

    final_score, breakdown = compute_final_weighted_score(component_scores)

    return final_score, {
        "skills_match_score": skills_score,
        "experience_match_score": exp_score,
        "education_match_score": edu_score,
        "projects_match_score": proj_score,
        "semantic_similarity_score": sem_score,
        "weights_applied": SCORE_WEIGHTS,
        "breakdown": breakdown,
    }
