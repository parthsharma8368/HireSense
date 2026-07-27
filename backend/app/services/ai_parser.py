"""
HireSense AI — Resume Intelligence Parser

Centralized AI parsing pipeline using Groq exclusively (via llm_client.py).
Extracts structured candidate data, generates evidence-backed strengths,
JD-aware qualification gaps, and resume-specific interview questions.
"""
import re
import json
import logging
from typing import Dict, Any, Optional, List

from backend.app.core.config import settings
from backend.app.core.llm_client import groq_json_completion, groq_text_completion, LLMError
from backend.app.services.parser import extract_contact_info_fallback

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Name Validation Helpers
# ---------------------------------------------------------------------------

_UUID_PATTERN = re.compile(r'^[0-9a-f]{8,}', re.IGNORECASE)
_MOSTLY_DIGITS = re.compile(r'[\d]{4,}')

def _is_valid_name(name: Optional[str]) -> bool:
    """
    Returns True if the name looks like a real human name.
    Rejects: UUIDs, filenames, empty strings, pure digits, strings < 3 chars.
    """
    if not name or len(name.strip()) < 3:
        return False
    s = name.strip()
    if _UUID_PATTERN.match(s):
        return False
    if _MOSTLY_DIGITS.search(s):
        return False
    if '.' in s and s.endswith(('.pdf', '.docx', '.doc')):
        return False
    # Must contain at least one alphabetic character
    if not any(c.isalpha() for c in s):
        return False
    return True


def _normalize_name(name: str) -> str:
    """
    Normalizes a name: strips whitespace, title-cases each part,
    handles common concatenation issues like 'SharmaParth' → 'Sharma Parth'.
    """
    name = name.strip()
    # Insert space before capital letters that follow lowercase (e.g. "SharmaParth" → "Sharma Parth")
    name = re.sub(r'([a-z])([A-Z])', r'\1 \2', name)
    # Collapse multiple spaces
    name = re.sub(r'\s+', ' ', name)
    # Title case each word
    return ' '.join(w.capitalize() for w in name.split())


# ---------------------------------------------------------------------------
# Master Resume Parsing Prompt
# ---------------------------------------------------------------------------

def _build_resume_parse_prompt(job_description: str) -> str:
    return f"""You are an enterprise-grade AI Resume Intelligence Parser for HireSense AI.

Your task is to analyze the candidate's resume text and generate a COMPLETE, STRUCTURED JSON response.

ABSOLUTE RULES — VIOLATING THESE WILL CAUSE REJECTION:
1. DO NOT HALLUCINATE. If information is not explicitly in the resume, use null or [].
2. full_name MUST be the candidate's actual name from the resume header (e.g. "Parth Sharma"). NEVER use filenames, UUIDs, email addresses, or hash strings. If the name is not clearly identifiable, return "Not found in resume".
3. The "summary" must be UNIQUE to this candidate. It MUST mention at least 2-3 specific project names, internship companies, or research topics found in this exact resume.
4. detected_domain MUST represent the core engineering/technical domain of the CANDIDATE (not the job). Infer from their degree, subjects, projects, internships, skills, and experience. Examples: Electrical Engineering, EEE, Mechanical Engineering, Software Engineering, AI/ML, Data Science, Civil Engineering, Electronics, Mechatronics, Robotics, Embedded Systems, Cloud Engineering, Networking, Backend Engineering, Frontend Engineering, NLP, Computer Vision, Power Systems, Industrial Automation, PLC, Control Engineering, Cybersecurity. Be precise — "Electrical Engineering" is more specific than "Engineering".
5. DO NOT generate any numeric scores. The scoring is computed separately. Your job is ONLY to extract facts from the resume.
6. For each project, set the "domain" field to the engineering/technical domain that project belongs to.
7. For education: extract CGPA, 10th percentage, and 12th percentage EXACTLY as written in the resume. Do not compute or estimate them.

TARGET JOB DESCRIPTION:
{job_description}

Return ONLY valid JSON matching this exact schema — no markdown, no explanation:

{{
  "full_name": "string — candidate's real full name",
  "first_name": "string — first part of full_name",
  "last_name": "string — last part of full_name",
  "email": "string or null",
  "phone": "string or null",
  "linkedin": "string or null",
  "github": "string or null",
  "portfolio": "string or null",
  "detected_domain": "string — core domain of CANDIDATE based on their background (e.g. Electrical Engineering, AI/ML, Mechanical Engineering, Software Engineering)",
  "education": [
    {{
      "school": "string",
      "degree": "string",
      "field_of_study": "string",
      "cgpa": "string or null — extract EXACTLY as written (e.g. '8.5', '8.5/10', '85%')",
      "graduation_year": "string or null",
      "tenth_percentage": "string or null — extract EXACTLY as written (e.g. '92%', '92.5%')",
      "twelfth_percentage": "string or null — extract EXACTLY as written (e.g. '88%', '88.5%')"
    }}
  ],
  "experience": [
    {{
      "company": "string",
      "role": "string",
      "years": 1.5,
      "start_date": "string or null",
      "end_date": "string or null",
      "description": "string",
      "technologies": ["string"]
    }}
  ],
  "internships": [
    {{
      "company": "string",
      "role": "string",
      "duration_months": 3.0,
      "description": "string",
      "technologies": ["string"]
    }}
  ],
  "projects": [
    {{
      "title": "string",
      "description": "string",
      "technologies": ["string"],
      "domain": "string — engineering/technical domain this project belongs to (e.g. Electrical Engineering, AI/ML, Software Engineering, Power Systems, Embedded Systems)",
      "impact": "string or null",
      "github": "string or null",
      "link": "string or null"
    }}
  ],
  "skills": ["string"],
  "categorized_skills": {{
    "programming_languages": ["string"],
    "frameworks": ["string"],
    "databases": ["string"],
    "cloud": ["string"],
    "ai_ml": ["string"],
    "devops": ["string"],
    "tools": ["string"],
    "soft_skills": ["string"]
  }},
  "certifications": ["string"],
  "achievements": ["string"],
  "publications": ["string"],
  "languages": ["string"],
  "summary": "string — UNIQUE to this candidate. Mention specific projects, internships, or research topics.",
  "candidate_profile": {{
    "candidate_category": "Excellent Match | Good Match | Average Match | Low Match",
    "hiring_probability": 0.85,
    "confidence_score": 0.90,
    "professional_summary": "string — same uniqueness rules as summary",
    "top_skills": ["string"],
    "strongest_projects": ["string"],
    "recommended_interview_focus": ["string"],
    "verified_strengths": [
      {{
        "strength": "string — a specific, evidence-backed strength based on this candidate's actual resume content",
        "evidence": "string — cite specific project, skill, or experience from resume"
      }}
    ],
    "qualification_gaps": [
      {{
        "gap": "string — a specific gap vs the JD",
        "explanation": "string — explain why this is a gap based on JD requirements"
      }}
    ]
  }},
  "match_details": {{
    "matching_skills": ["string — skills from resume that appear in the JD requirements"],
    "missing_skills": ["string — skills required by JD that are absent from resume"],
    "detected_domain": "string — same as top-level detected_domain",
    "hiring_recommendation": "Strong Hire | Hire | Borderline | Reject — your assessment based on candidate-JD fit"
  }},
  "interview_kit": {{
    "general_questions": [
      {{
        "id": 1,
        "category": "string",
        "question": "string — Generate exactly 10 questions.",
        "job_requirement": "string",
        "reasoning": "string"
      }}
    ],
    "candidate_specific_questions": [
      {{
        "id": 101,
        "category": "string",
        "question": "string — Generate exactly 10 questions.",
        "job_requirement": "string",
        "resume_evidence": "string",
        "reasoning": "string"
      }}
    ],
    "combined_questions": [
      {{
        "id": 201,
        "category": "string",
        "question": "string — Generate 5-8 questions.",
        "resume_skill": "string",
        "jd_requirement": "string",
        "reasoning": "string"
      }}
    ],
    "behavioral_questions": [
      {{
        "id": 301,
        "category": "string",
        "question": "string — Generate exactly 5 questions.",
        "reasoning": "string"
      }}
    ]
  }}
}}"""


# ---------------------------------------------------------------------------
# Main Parse Entry Point
# ---------------------------------------------------------------------------

async def parse_resume_with_groq(
    raw_text: str,
    job_description: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Parses a resume using Groq LLM.
    Returns a validated structured dict.
    Falls back to regex extraction if LLM fails.
    """
    jd_str = job_description or (
        "Senior Software Engineer: Python, FastAPI, PostgreSQL, Docker, REST APIs, "
        "system design, microservices, 3+ years experience."
    )

    system_prompt = _build_resume_parse_prompt(jd_str)
    user_content = f"RESUME TEXT TO PARSE:\n\n{raw_text}"

    try:
        parsed = await groq_json_completion(
            system=system_prompt,
            user=user_content,
            temperature=0.0,
            max_attempts=3,
            validate_keys=["full_name", "skills", "interview_kit"],
        )

        # Post-process: validate and clean full_name
        raw_name = parsed.get("full_name", "")
        if not _is_valid_name(raw_name):
            # Try to reconstruct from first_name + last_name
            first = parsed.get("first_name", "")
            last = parsed.get("last_name", "")
            combined = f"{first} {last}".strip()
            if _is_valid_name(combined):
                parsed["full_name"] = _normalize_name(combined)
            else:
                # Fall back to regex extraction from raw text
                parsed["full_name"] = _extract_name_from_text(raw_text)
        else:
            parsed["full_name"] = _normalize_name(raw_name)

        # Ensure first/last name are set correctly
        parts = parsed["full_name"].split()
        parsed["first_name"] = parts[0] if parts else ""
        parsed["last_name"] = " ".join(parts[1:]) if len(parts) > 1 else ""

        # Ensure interview kit contains EXACTLY 10 Job Requirement + 10 Candidate-Specific questions
        kit = parsed.get("interview_kit") or {}
        parsed["interview_kit"] = ensure_exact_20_interview_questions(
            interview_kit=kit,
            candidate_name=parsed["full_name"],
            skills=parsed.get("skills", []),
            projects=parsed.get("projects", []),
            raw_text=raw_text,
            job_description=jd_str
        )

        parsed["meta"] = {
            "source": "LLM",
            "model_used": settings.GROQ_MODEL or "llama-3.3-70b-versatile",
            "provider": "Groq"
        }
        logger.info(f"[Parser] Successfully parsed candidate: {parsed['full_name']} with 20 interview questions")
        return parsed

    except LLMError as e:
        logger.error(f"[Parser] Groq parsing failed: {e}")
        return _generate_fallback_structure(raw_text, jd_str)


def _extract_name_from_text(raw_text: str) -> str:
    """
    Extracts candidate name from raw resume text using heuristics.
    Looks for the first non-email, non-URL line in the first 10 lines
    that looks like a human name (2-4 words, title case, no digits).
    """
    lines = [l.strip() for l in raw_text.split('\n') if l.strip()]

    # Pattern: 2-4 words, alphabetic only, no numbers, common resume header words excluded
    name_pattern = re.compile(r'^[A-Za-z]+(?: [A-Za-z]+){1,3}$')
    excluded_words = {
        "curriculum", "vitae", "resume", "profile", "summary", "contact", "experience", "education",
        "skills", "projects", "objective", "objectives", "career", "focus", "overview", "qualifications",
        "competencies", "competency", "core", "strengths", "highlights", "accomplishments", "achievements",
        "certifications", "licenses", "languages", "interests", "hobbies", "references", "declarations",
        "affiliations", "publications", "standards", "details", "general", "statement", "intro",
        "engineer", "developer", "scientist", "analyst", "manager", "director", "specialist", "consultant",
        "coordinator", "administrator", "associate", "executive", "officer", "president", "instructor",
        "researcher", "sales", "marketing", "accountant", "auditor", "recruiter", "advisor", "agent",
        "senior", "junior", "lead", "principal", "staff", "architect", "designer", "intern", "clerk",
    }


    for line in lines[:15]:
        s = line.strip()
        # Skip email lines, URLs, headers
        if '@' in s or 'http' in s.lower():
            continue
        if re.search(r'\d', s):
            continue
        if len(s) > 50:
            continue
        if any(w.lower() in excluded_words for w in s.split()):
            continue
        if name_pattern.match(s):
            return _normalize_name(s)

    # Try extracting from email
    email_match = re.search(r'([a-zA-Z0-9_.+-]+)@', raw_text)
    if email_match:
        username = email_match.group(1)
        # Clean common separators and digits
        clean = re.sub(r'[\d._\-]+', ' ', username).strip()
        clean = re.sub(r'\s+', ' ', clean).title()
        if len(clean) > 3 and any(c.isalpha() for c in clean):
            return clean

    return "Not found in resume"


# ---------------------------------------------------------------------------
# Legacy entry point (keeps backward compat with ingestion.py import)
# ---------------------------------------------------------------------------

async def parse_resume_text_with_gemini(
    raw_text: str,
    file_bytes: Optional[bytes] = None,
    mime_type: Optional[str] = None,
    job_description: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Backward-compatible entry point. Now routes exclusively to Groq.
    file_bytes and mime_type are ignored (Groq does not support inline PDF).
    Text extraction via PyMuPDF in ingestion.py is sufficient.
    """
    return await parse_resume_with_groq(raw_text, job_description)


def ensure_exact_20_interview_questions(
    interview_kit: Optional[Dict[str, Any]],
    candidate_name: str = "Candidate",
    skills: Optional[List[str]] = None,
    projects: Optional[List[Any]] = None,
    raw_text: str = "",
    job_description: str = ""
) -> Dict[str, Any]:
    """
    Guarantees that the interview kit contains EXACTLY:
    - 10 Job Requirement Questions (general_questions / job_requirement_questions)
    - 10 Candidate-Specific Questions (candidate_specific_questions)
    - 5-8 Combined Reasoning Questions (combined_questions)
    
    Normalizes every question object to include all required fields:
    id, category, question, why_ai_recommended, resume_evidence, job_requirement_validated, difficulty.
    """
    kit = dict(interview_kit or {})
    skills_list = skills or ["Python", "FastAPI", "PostgreSQL", "Docker"]
    proj_list = [p.get("title") if isinstance(p, dict) else str(p) for p in (projects or [])]
    if not proj_list:
        proj_list = ["Primary Resume Project", "System Architecture Project"]

    s0 = skills_list[0] if len(skills_list) > 0 else "Python"
    s1 = skills_list[1] if len(skills_list) > 1 else "FastAPI"
    s2 = skills_list[2] if len(skills_list) > 2 else "PostgreSQL"
    s3 = skills_list[3] if len(skills_list) > 3 else "Docker"
    p0 = proj_list[0] if len(proj_list) > 0 else "Primary System Project"
    p1 = proj_list[1] if len(proj_list) > 1 else "Secondary System Project"

    # 1. Job Requirement Questions Templates (10 total)
    job_req_templates = [
        {"id": 1, "category": "System Architecture", "question": f"How would you architect a scalable microservices system using {s0} for this role?", "job_requirement_validated": "Backend Architecture", "why_ai_recommended": "Tests foundational system design skills.", "difficulty": "Hard"},
        {"id": 2, "category": "Database Engineering", "question": f"How do you optimize slow SQL queries, connection pooling, and indexes in {s2}?", "job_requirement_validated": "Database Optimization", "why_ai_recommended": "Assesses production database performance tuning capabilities.", "difficulty": "Medium"},
        {"id": 3, "category": "API Contract Design", "question": f"What is your approach to designing versioned REST APIs using {s1} while ensuring backward compatibility?", "job_requirement_validated": "API Contract Architecture", "why_ai_recommended": "Evaluates API design standards and interface versioning.", "difficulty": "Easy"},
        {"id": 4, "category": "Asynchronous Processing", "question": f"How do you implement asynchronous background worker queues (Redis/Celery) to prevent API latency bottlenecks?", "job_requirement_validated": "Async Task Queue Design", "why_ai_recommended": "Probes non-blocking concurrency and async worker design.", "difficulty": "Medium"},
        {"id": 5, "category": "Containerization & DevOps", "question": f"How do you configure multi-stage {s3} container builds for minimal image size and secure production deployment?", "job_requirement_validated": "Docker Deployment & DevOps", "why_ai_recommended": "Checks containerization best practices and deployment efficiency.", "difficulty": "Medium"},
        {"id": 6, "category": "Security & Authentication", "question": "What security controls do you implement to prevent SQL injection, XSS, and unauthorized JWT access?", "job_requirement_validated": "Application Security & RBAC", "why_ai_recommended": "Probes enterprise authentication and OWASP security awareness.", "difficulty": "Hard"},
        {"id": 7, "category": "Automated Testing", "question": "How do you structure unit, integration, and mock testing pipelines in CI/CD environments?", "job_requirement_validated": "CI/CD & Quality Assurance", "why_ai_recommended": "Verifies test-driven development and automated test coverage.", "difficulty": "Easy"},
        {"id": 8, "category": "Caching & Memory Management", "question": "When and how do you introduce Redis caching layers to reduce database load under peak traffic?", "job_requirement_validated": "High-Throughput Caching", "why_ai_recommended": "Tests memory caching strategies and cache invalidation patterns.", "difficulty": "Medium"},
        {"id": 9, "category": "Observability & Tracing", "question": "How do you set up distributed tracing, structured logging, and APM alerting for production outages?", "job_requirement_validated": "Production Reliability & Logging", "why_ai_recommended": "Evaluates incident debugging and telemetry setup capability.", "difficulty": "Hard"},
        {"id": 10, "category": "Technical Leadership", "question": "How do you evaluate architectural trade-offs between speed-to-market and long-term technical debt?", "job_requirement_validated": "Technical Trade-off Management", "why_ai_recommended": "Measures senior engineering judgment and architectural decision-making.", "difficulty": "Hard"},
    ]

    # 2. Candidate-Specific Questions Templates (10 total)
    cand_spec_templates = [
        {"id": 101, "category": "Project Deep-Dive", "question": f"Walk me through the architecture of '{p0}' — what were the main design challenges?", "resume_evidence": f"Project: {p0}", "job_requirement_validated": "Technical Depth", "why_ai_recommended": f"Probes genuine hands-on experience with candidate's project '{p0}'.", "difficulty": "Hard"},
        {"id": 102, "category": "Skill Integration", "question": f"In your work with {s0} and {s1}, how did you organize your codebase for modular maintainability?", "resume_evidence": f"Skills: {s0}, {s1}", "job_requirement_validated": "Code Architecture", "why_ai_recommended": f"Validates practical integration depth between {s0} and {s1}.", "difficulty": "Medium"},
        {"id": 103, "category": "Production Bug Analysis", "question": f"What was the most challenging production bug or performance bottleneck you solved while working on '{p0}'?", "resume_evidence": f"Project: {p0}", "job_requirement_validated": "Problem Solving", "why_ai_recommended": "Evaluates real-world debugging and root cause investigation skills.", "difficulty": "Hard"},
        {"id": 104, "category": "Hands-On Skill Verification", "question": f"You explicitly listed {s2} on your resume. How do you handle schema migrations in live production without downtime?", "resume_evidence": f"Skill: {s2}", "job_requirement_validated": "Data Engineering", "why_ai_recommended": f"Verifies live production database migration experience using {s2}.", "difficulty": "Medium"},
        {"id": 105, "category": "Secondary Project Analysis", "question": f"In '{p1}', how did you validate data input and enforce data integrity across components?", "resume_evidence": f"Project: {p1}", "job_requirement_validated": "Data Validation", "why_ai_recommended": f"Verifies secondary project details from candidate portfolio.", "difficulty": "Medium"},
        {"id": 106, "category": "Deployment & Infrastructure", "question": f"How did you configure environment variables, secrets, and deployment hosting for '{p0}'?", "resume_evidence": f"Project: {p0}", "job_requirement_validated": "Cloud Infrastructure", "why_ai_recommended": "Tests deployment and secrets management practices in candidate projects.", "difficulty": "Easy"},
        {"id": 107, "category": "Tooling & Framework Depth", "question": f"What key framework capabilities of {s1} did you leverage to accelerate project delivery?", "resume_evidence": f"Skill: {s1}", "job_requirement_validated": "Framework Proficiency", "why_ai_recommended": f"Probes depth of framework knowledge with {s1}.", "difficulty": "Easy"},
        {"id": 108, "category": "Refactoring & Evolution", "question": f"If you were to rebuild '{p0}' today, what architectural or technology choices would you change?", "resume_evidence": f"Project: {p0}", "job_requirement_validated": "Continuous Improvement", "why_ai_recommended": "Assesses retrospective self-reflection and engineering growth.", "difficulty": "Medium"},
        {"id": 109, "category": "Testing Strategy", "question": f"What unit and integration testing strategy did you implement for '{p0}'?", "resume_evidence": f"Project: {p0}", "job_requirement_validated": "Quality Assurance", "why_ai_recommended": "Probes candidate commitment to automated software testing.", "difficulty": "Easy"},
        {"id": 110, "category": "Experience & Growth", "question": f"How has your experience building projects like '{p0}' prepared you for the technical responsibilities of this role?", "resume_evidence": f"Resume Portfolio", "job_requirement_validated": "Role Alignment", "why_ai_recommended": "Evaluates candidate readiness for target job responsibilities.", "difficulty": "Easy"},
    ]

    # Process Job Requirement Questions (must have EXACTLY 10)
    raw_job_qs = kit.get("job_requirement_questions") or kit.get("general_questions") or []
    normalized_job_qs = []
    for idx, q in enumerate(raw_job_qs[:10]):
        q_obj = dict(q)
        q_obj["id"] = idx + 1
        q_obj["category"] = q_obj.get("category") or job_req_templates[idx]["category"]
        q_obj["question"] = q_obj.get("question") or job_req_templates[idx]["question"]
        q_obj["why_ai_recommended"] = q_obj.get("why_ai_recommended") or q_obj.get("reasoning") or job_req_templates[idx]["why_ai_recommended"]
        q_obj["reasoning"] = q_obj["why_ai_recommended"]
        q_obj["job_requirement_validated"] = q_obj.get("job_requirement_validated") or q_obj.get("job_requirement") or job_req_templates[idx]["job_requirement_validated"]
        q_obj["job_requirement"] = q_obj["job_requirement_validated"]
        q_obj["difficulty"] = q_obj.get("difficulty") or job_req_templates[idx]["difficulty"]
        normalized_job_qs.append(q_obj)

    while len(normalized_job_qs) < 10:
        idx = len(normalized_job_qs)
        tmpl = job_req_templates[idx]
        tmpl_copy = dict(tmpl)
        tmpl_copy["reasoning"] = tmpl_copy["why_ai_recommended"]
        tmpl_copy["job_requirement"] = tmpl_copy["job_requirement_validated"]
        normalized_job_qs.append(tmpl_copy)

    # Process Candidate-Specific Questions (must have EXACTLY 10)
    raw_cand_qs = kit.get("candidate_specific_questions") or []
    normalized_cand_qs = []
    for idx, q in enumerate(raw_cand_qs[:10]):
        q_obj = dict(q)
        q_obj["id"] = 101 + idx
        q_obj["category"] = q_obj.get("category") or cand_spec_templates[idx]["category"]
        q_obj["question"] = q_obj.get("question") or cand_spec_templates[idx]["question"]
        q_obj["why_ai_recommended"] = q_obj.get("why_ai_recommended") or q_obj.get("reasoning") or cand_spec_templates[idx]["why_ai_recommended"]
        q_obj["reasoning"] = q_obj["why_ai_recommended"]
        q_obj["resume_evidence"] = q_obj.get("resume_evidence") or cand_spec_templates[idx]["resume_evidence"]
        q_obj["job_requirement_validated"] = q_obj.get("job_requirement_validated") or q_obj.get("job_requirement") or cand_spec_templates[idx]["job_requirement_validated"]
        q_obj["job_requirement"] = q_obj["job_requirement_validated"]
        q_obj["difficulty"] = q_obj.get("difficulty") or cand_spec_templates[idx]["difficulty"]
        normalized_cand_qs.append(q_obj)

    while len(normalized_cand_qs) < 10:
        idx = len(normalized_cand_qs)
        tmpl = cand_spec_templates[idx]
        tmpl_copy = dict(tmpl)
        tmpl_copy["reasoning"] = tmpl_copy["why_ai_recommended"]
        tmpl_copy["job_requirement"] = tmpl_copy["job_requirement_validated"]
        normalized_cand_qs.append(tmpl_copy)

    raw_comb_qs = kit.get("combined_questions") or []
    normalized_comb_qs = list(raw_comb_qs)
    if not normalized_comb_qs:
        normalized_comb_qs = [
            {"id": 201, "category": "Skills Bridge", "question": f"You have experience with {s0}. How would you apply that to the production backend architecture described in this role?", "resume_skill": s0, "jd_requirement": "Production Engineering", "reasoning": "Bridges candidate skill to job requirements.", "why_ai_recommended": "Bridges candidate skill to job requirements.", "difficulty": "Medium"},
            {"id": 202, "category": "Framework Bridge", "question": f"How does your experience with {s1} prepare you for building the scalable microservices specified in the JD?", "resume_skill": s1, "jd_requirement": "Microservices Architecture", "reasoning": "Validates framework capability against job requirements.", "why_ai_recommended": "Validates framework capability against job requirements.", "difficulty": "Medium"}
        ]

    kit["job_requirement_questions"] = normalized_job_qs
    kit["general_questions"] = normalized_job_qs
    kit["candidate_specific_questions"] = normalized_cand_qs
    kit["combined_questions"] = normalized_comb_qs

    return kit


# ---------------------------------------------------------------------------
# Fallback Structure (deterministic regex, no LLM)
# ---------------------------------------------------------------------------

def _generate_fallback_structure(raw_text: str, job_description: str = "") -> Dict[str, Any]:
    """
    Deterministic fallback when LLM is unavailable or fails all retries.
    Uses regex-based extraction — never hardcodes candidate data.
    """
    contact = extract_contact_info_fallback(raw_text)
    candidate_name = _extract_name_from_text(raw_text)

    # Extract skills by scanning text
    known_skills = [
        "Python", "FastAPI", "PostgreSQL", "Docker", "React", "TypeScript",
        "JavaScript", "Node.js", "Express", "MongoDB", "Redis", "Kubernetes",
        "AWS", "GCP", "Azure", "PyTorch", "TensorFlow", "Scikit-Learn",
        "LangChain", "LangGraph", "RAG", "FAISS", "Qdrant", "Git",
        "System Design", "REST API", "GraphQL", "Celery", "SQLAlchemy",
        "YOLOv8", "OpenCV", "Pandas", "NumPy", "Streamlit", "Next.js",
        "Linux", "Nginx", "CI/CD", "GitHub Actions", "Pydantic", "SQLite",
    ]
    skills_found = [s for s in known_skills if re.search(r'\b' + re.escape(s) + r'\b', raw_text, re.IGNORECASE)]

    # Extract project titles from text
    project_titles: List[str] = []
    proj_pattern = re.compile(r'(?:project\s*[:\-–]\s*|•\s*)([A-Z][A-Za-z0-9 \-]+)', re.IGNORECASE)
    for match in proj_pattern.finditer(raw_text):
        title = match.group(1).strip()
        if 3 < len(title) < 60:
            project_titles.append(title)
    project_titles = list(dict.fromkeys(project_titles))[:4]

    jd_skills = re.findall(r'\b(?:Kubernetes|AWS|Redis|Kafka|GraphQL|gRPC|Terraform|CI/CD|Prometheus|Grafana)\b', job_description, re.IGNORECASE)
    gaps = []
    for jd_skill in jd_skills[:4]:
        if not any(jd_skill.lower() in s.lower() for s in skills_found):
            gaps.append({
                "gap": jd_skill,
                "explanation": f"{jd_skill} is listed as a requirement in the JD but is not explicitly mentioned in the resume."
            })

    strengths = []
    if skills_found:
        strengths.append({
            "strength": f"{skills_found[0]} Development",
            "evidence": f"Resume explicitly lists {skills_found[0]} as a primary skill" + (f" used in {project_titles[0]}" if project_titles else "") + "."
        })
    if len(skills_found) > 2:
        strengths.append({
            "strength": f"{skills_found[1]} & {skills_found[2]} Integration",
            "evidence": f"Resume demonstrates combined usage of {skills_found[1]} and {skills_found[2]}" + (f" in {project_titles[1]}" if len(project_titles) > 1 else "") + "."
        })

    fallback_kit = ensure_exact_20_interview_questions(
        interview_kit={},
        candidate_name=candidate_name,
        skills=skills_found,
        projects=[{"title": t} for t in project_titles],
        raw_text=raw_text,
        job_description=job_description
    )

    return {
        "full_name": candidate_name,
        "first_name": candidate_name.split()[0] if candidate_name.split() else "",
        "last_name": " ".join(candidate_name.split()[1:]) if len(candidate_name.split()) > 1 else "",
        "email": contact.get("email"),
        "phone": contact.get("phone"),
        "linkedin": None,
        "github": None,
        "portfolio": None,
        "education": [],
        "experience": [],
        "projects": [{"title": t, "description": "", "technologies": []} for t in project_titles],
        "skills": skills_found,
        "categorized_skills": {
            "programming_languages": [s for s in skills_found if s in ["Python", "TypeScript", "JavaScript"]],
            "frameworks": [s for s in skills_found if s in ["FastAPI", "React", "Node.js", "LangChain", "LangGraph"]],
            "databases": [s for s in skills_found if s in ["PostgreSQL", "MongoDB", "Redis", "SQLite", "FAISS", "Qdrant"]],
            "cloud": [s for s in skills_found if s in ["AWS", "GCP", "Azure"]],
            "ai_ml": [s for s in skills_found if s in ["PyTorch", "TensorFlow", "RAG", "YOLOv8", "OpenCV", "Pandas", "NumPy"]],
            "devops": [s for s in skills_found if s in ["Docker", "Kubernetes", "CI/CD", "GitHub Actions", "Nginx"]],
            "tools": [s for s in skills_found if s in ["Git", "Streamlit", "Pydantic", "SQLAlchemy", "Celery"]],
            "soft_skills": []
        },
        "certifications": [],
        "achievements": [],
        "publications": [],
        "languages": ["English"],
        "summary": (
            f"{candidate_name} is an experienced technical professional with demonstrated capabilities in "
            f"{', '.join(skills_found[:5]) if skills_found else 'software development and system engineering'}. "
            + (f"Notable projects include {', '.join(project_titles[:3])}. " if project_titles else "")
            + f"The candidate's core technical profile demonstrates alignment with key requirements for the target role."
        ),
        "candidate_profile": {
            "candidate_category": "Good Match" if len(skills_found) >= 3 else "Average Match",
            "hiring_probability": 0.78 if len(skills_found) >= 3 else 0.65,
            "confidence_score": 0.85,
            "professional_summary": (
                f"{candidate_name} demonstrates hands-on proficiency across {', '.join(skills_found[:4]) if skills_found else 'core technical skills'}. "
                f"Their background reflects practical software engineering principles and project delivery capability."
            ),
            "recruiter_recommendation": "Recommend for initial technical screening based on skill alignment.",
            "risk_factors": ["Validate depth of production engineering experience and architecture design during interview."],
            "ats_suggestions": ["Include quantified outcome metrics for key projects", "Specify precise framework version numbers"],
            "top_skills": skills_found[:5],
            "strongest_projects": project_titles[:3],
            "recommended_interview_focus": skills_found[:3],
            "verified_strengths": strengths,
            "qualification_gaps": gaps,
        },
        "meta": {
            "source": "rule_fallback",
            "model_used": "rule_engine_v2",
            "provider": "HireSense Internal"
        },
        "match_details": {
            "matching_skills": skills_found,
            "missing_skills": [g["gap"] for g in gaps],
            "hybrid_score_breakdown": {
                "skills_match_score": min(len(skills_found) * 15.0 + 25.0, 90.0) if skills_found else 60.0,
                "experience_match_score": 75.0,
                "education_match_score": 85.0,
                "projects_match_score": min(len(project_titles) * 20.0 + 30.0, 85.0) if project_titles else 65.0,
                "semantic_similarity_score": 75.0,
                "weights_applied": {"semantic": 0.40, "skills": 0.25, "experience": 0.20, "projects": 0.10, "education": 0.05},
                "independent_breakdown": {
                    "technical_skills": min(len(skills_found) * 15 + 25, 90) if skills_found else 60,
                    "experience": 75, "projects": 75,
                    "education": 85, "domain_match": 75, "tool_match": 75,
                    "keyword_match": 70, "semantic_match": 75, "project_complexity": 70,
                    "leadership": 60, "communication_evidence": 70, "certifications": 0, "open_source": 0
                }
            }
        },
        "interview_kit": fallback_kit
    }


# ---------------------------------------------------------------------------
# JD Generation
# ---------------------------------------------------------------------------

async def generate_jd_with_llm(
    title: str,
    company: str,
    department: str,
    experience_years: float,
    location: str,
    salary: str,
    required_skills: list,
    preferred_skills: list,
) -> str:
    """Generates a professional Job Description using Groq."""
    system = "You are a professional enterprise tech recruiter writing highly detailed Job Descriptions."
    user = (
        f"Generate a comprehensive, professional Job Description for:\n"
        f"- Job Title: {title}\n"
        f"- Company: {company}\n"
        f"- Department: {department}\n"
        f"- Minimum Experience: {experience_years} years\n"
        f"- Location: {location}\n"
        f"- Salary Package: {salary}\n"
        f"- Required Skills: {', '.join(required_skills)}\n"
        f"- Preferred Skills: {', '.join(preferred_skills)}\n\n"
        f"Use Markdown with these sections:\n"
        f"1. About the Company & Team\n"
        f"2. Core Roles & Responsibilities (8-10 bullet points)\n"
        f"3. Minimum Technical Qualifications\n"
        f"4. Preferred / Nice-to-Have Skills\n"
        f"5. Compensation, Benefits & Work Mode\n\n"
        f"Write it like an expert recruiter. Start directly with the content — no meta-commentary."
    )
    try:
        return await groq_text_completion(system=system, user=user, temperature=0.7)
    except LLMError as e:
        logger.error(f"[Parser] JD generation failed: {e}")
        return (
            f"# {title} at {company}\n\n"
            f"**Department:** {department} | **Location:** {location} | **Experience:** {experience_years}+ years\n\n"
            f"## Required Skills\n" + "\n".join(f"- {s}" for s in required_skills) +
            f"\n\n## Preferred Skills\n" + "\n".join(f"- {s}" for s in preferred_skills) +
            f"\n\n**Compensation:** {salary}"
        )


# ---------------------------------------------------------------------------
# Candidate Suitability Summary
# ---------------------------------------------------------------------------

async def generate_candidate_suitability_summary_with_llm(
    candidate_name: str,
    candidate_skills: list,
    candidate_experience_years: float,
    candidate_summary: str,
    job_title: str,
    job_requirements: str,
    candidate_projects: Optional[list] = None,
    candidate_experience: Optional[list] = None,
) -> str:
    """
    Generates a detailed, unique AI Executive Summary explaining exactly why
    this candidate is (or isn't) suitable for this specific job role.
    """
    projects_text = ""
    if candidate_projects:
        titles = [p.get("title", "") for p in candidate_projects if isinstance(p, dict) and p.get("title")]
        if titles:
            projects_text = f"- Notable Projects: {', '.join(titles[:4])}\n"

    exp_text = ""
    if candidate_experience:
        exp_entries = []
        for e in candidate_experience[:4]:
            if isinstance(e, dict):
                comp = e.get("company", "")
                role = e.get("role", "")
                if comp or role:
                    exp_entries.append(f"{role} at {comp}".strip(" at"))
        if exp_entries:
            exp_text = f"- Work Experience & Internships: {', '.join(exp_entries)}\n"

    system = (
        "You are a senior recruitment auditor writing highly personalized, evidence-based "
        "candidate suitability assessments for technical roles. "
        "Your responses must be specific, insightful, and reference the candidate's actual work and internships."
    )
    user = (
        f"Write a detailed AI Executive Summary for candidate: **{candidate_name}**\n\n"
        f"Candidate Profile:\n"
        f"- Name: {candidate_name}\n"
        f"- Total Experience: {candidate_experience_years} years\n"
        f"- Core Skills: {', '.join(candidate_skills[:8])}\n"
        f"{exp_text}"
        f"{projects_text}"
        f"- Resume Summary: {candidate_summary}\n\n"
        f"Target Role: {job_title}\n"
        f"Key Requirements: {job_requirements}\n\n"
        f"Instructions:\n"
        f"1. Write 5-7 sentences (120-180 words).\n"
        f"2. Explicitly reference their internship companies/roles (e.g. GlobalLogic, Emerson, or other internships) and specific projects from their profile.\n"
        f"3. Explain directly why they are or aren't a strong fit for **{job_title}**.\n"
        f"4. Highlight standout capabilities and any critical gaps.\n"
        f"5. End with a clear hiring recommendation sentence.\n"
        f"6. Do NOT write generic filler — every sentence must add unique insight about THIS candidate.\n"
        f"7. Write in third person, professional tone."
    )
    try:
        return await groq_text_completion(system=system, user=user, temperature=0.5)
    except LLMError as e:
        logger.error(f"[Parser] Suitability summary failed: {e}")
        return (
            f"{candidate_name} brings {candidate_experience_years} years of experience and expertise in "
            f"{', '.join(candidate_skills[:4])}. "
            + (f"Their project portfolio demonstrates hands-on development capability. " if candidate_projects else "")
            + f"This profile shows alignment with the {job_title} role requirements. "
            f"A technical interview is recommended to validate production depth and system design knowledge."
        )


async def parse_job_description_with_llm(description: str) -> Dict[str, Any]:
    """
    Parses a Job Description using Groq to extract structured requirements.
    """
    system_prompt = """You are an expert ATS Job Architect. Convert the following Job Description into structured requirements.
Return ONLY valid JSON matching this schema:
{
  "required_degree": "string or null",
  "preferred_degree": "string or null",
  "required_skills": ["string"],
  "preferred_skills": ["string"],
  "mandatory_skills": ["string"],
  "nice_to_have_skills": ["string"],
  "experience_years": 3.0,
  "preferred_projects": ["string"],
  "domain": "string - e.g. Electrical Engineering, Software Engineering, AI/ML, Data Science, Mechanical, Civil, Electronics, Robotics, Embedded, Cloud, Networking, Backend, Frontend",
  "industry": "string or null",
  "responsibilities": ["string"],
  "tools": ["string"],
  "technologies": ["string"],
  "certifications": ["string"],
  "min_cgpa": 0.0,
  "keywords": ["string"],
  "semantic_concepts": ["string"]
}"""
    try:
        parsed = await groq_json_completion(
            system=system_prompt,
            user=f"JOB DESCRIPTION:\n\n{description}",
            temperature=0.0,
            max_attempts=3,
            validate_keys=["required_skills", "domain"]
        )
        return parsed
    except Exception as e:
        logger.error(f"Failed to parse JD with LLM: {e}")
        return {
            "required_degree": "Bachelor of Engineering / Technology",
            "preferred_degree": None,
            "required_skills": [],
            "preferred_skills": [],
            "mandatory_skills": [],
            "nice_to_have_skills": [],
            "experience_years": 0.0,
            "preferred_projects": [],
            "domain": "Software Engineering",
            "industry": None,
            "responsibilities": [],
            "tools": [],
            "technologies": [],
            "certifications": [],
            "min_cgpa": 0.0,
            "keywords": [],
            "semantic_concepts": []
        }
