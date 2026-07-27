import os
import json
import logging
from typing import Dict, Any, List, Optional
from backend.app.core.config import settings
from backend.app.core.llm_client import _groq_request

logger = logging.getLogger(__name__)

QUESTION_GENERATION_PROMPT = """You are a Senior Staff AI Engineer, Principal Software Engineer, and Technical Interviewer at Google, OpenAI, and NVIDIA.

Your task is to generate 10 HIGHLY TECHNICAL, CANDIDATE-SPECIFIC interview questions and 10 JOB REQUIREMENT VALIDATION questions for the candidate below based on their ENTIRE RESUME and the TARGET JOB DESCRIPTION.

ABSOLUTE RULES — DO NOT VIOLATE:
1. FORBIDDEN QUESTIONS:
   - "Tell me about your IDP platform."
   - "Describe your experience with Python/FastAPI."
   - "What is Machine Learning?"
   - Generic surface-level questions asking candidate to repeat their resume.
2. REQUIRED QUESTION QUALITY:
   - Every question must evaluate Technical Depth, System Architecture, Edge Cases, Performance/Scalability Bottlenecks, Trade-offs, Failure Handling, Production Readiness, and AI/ML Evaluation.
   - Questions must require GENUINE ENGINEERING KNOWLEDGE rather than repeating resume bullet points.
   - For every project mentioned in the resume (e.g. IDP Platform, RAG System, TrackWise AI), ask deep implementation questions (e.g. how did you handle inconsistent document layouts, why FastAPI over Django, how did you handle OCR confidence drop, CPU vs IO bottlenecks).
   - If candidate used AI/ML (RAG, FAISS, PyTorch, YOLO, OCR), ask specific questions evaluating retrieval precision, vector search latency, embedding model selection, hallucination detection, and benchmark metrics.
3. DIFFICULTY DISTRIBUTION:
   - For Candidate-Specific Questions: Exactly 3 Easy, 4 Medium, 3 Hard.
   - For Job Requirement Questions: Exactly 3 Easy, 4 Medium, 3 Hard.

TARGET JOB CAMPAIGN:
Title: {job_title}
Description: {job_description}
Required Skills: {job_skills}

CANDIDATE PROFILE:
Name: {candidate_name}
Experience Years: {candidate_exp_years}
Skills: {candidate_skills}
Experience History: {candidate_experience_json}
Projects: {candidate_projects_json}
Education: {candidate_education_json}

RAW RESUME TEXT (FULL PDF EXTRACTION):
{raw_resume_text}

Return ONLY valid JSON matching this exact structure — no markdown formatting, no commentary:
{{
  "candidate_specific_questions": [
    {{
      "id": 1,
      "question": "Your IDP platform extracts structured information from invoices and contracts. How did you handle documents with inconsistent layouts or missing fields, and what multi-stage fallback strategy did you implement?",
      "difficulty": "Hard",
      "category": "Architecture & Failure Handling",
      "resume_evidence": "Developed an AI-powered Intelligent Document Processing (IDP) platform at GlobalLogic India",
      "job_requirement": "AI/ML pipeline robustness and fallback architecture",
      "reasoning": "Evaluates candidate's real-world edge-case handling when processing unformatted production documents.",
      "expected_answer_points": [
        "Mentions layout-agnostic bounding box detection or heuristic visual spatial parsing",
        "Describes multi-stage fallback (regex rule extraction -> fuzzy OCR alignment -> LLM JSON schema repair)",
        "Explains threshold scoring to route low-confidence extractions to human-in-the-loop validation queue"
      ],
      "follow_up_questions": [
        "If OCR confidence drops below 60%, how does your system alert the review queue without blocking batch processing?",
        "How would you scale this ingestion pipeline to process 500 documents per second?"
      ]
    }}
  ],
  "job_requirement_questions": [
    {{
      "id": 1,
      "question": "For this Senior Backend role, high-concurrency API performance is critical. Walk me through how you optimize FastAPI async event loops when performing blocking I/O or vector similarity searches.",
      "difficulty": "Medium",
      "category": "System Design & Concurrency",
      "resume_evidence": "Built REST APIs with FastAPI, PostgreSQL, and FAISS",
      "job_requirement": "FastAPI, High-concurrency async REST API design",
      "reasoning": "Validates candidate's understanding of Python asyncio threadpool execution for CPU vs IO bound tasks.",
      "expected_answer_points": [
        "Differentiates async def endpoints from synchronous def worker execution in FastAPI starlette threadpools",
        "Mentions offloading CPU-heavy vector operations or PDF parsing to background tasks or Celery worker queues",
        "Explains database connection pool sizing with asyncpg / SQLAlchemy async engine"
      ],
      "follow_up_questions": [
        "What happens if an unhandled exception occurs inside a background task, and how do you monitor worker thread pool health?"
      ]
    }}
  ]
}}
"""

def generate_deep_interview_questions_with_secondary_groq(
    candidate: Any,
    job: Any
) -> Dict[str, Any]:
    """
    Executes a dedicated Secondary Groq API call to generate Senior/Principal level
    candidate-specific and job-aware interview questions with expected answers & follow-ups.
    """
    secondary_key = getattr(settings, "GROQ_SECONDARY_API_KEY", None) or getattr(settings, "GROQ_API_KEY", None)
    
    raw_text = (candidate.raw_text or "")[:4000]  # Feed up to 4000 chars of full resume text
    exp_json = json.dumps(candidate.experience or [])[:1500]
    proj_json = json.dumps(candidate.projects or [])[:1500]
    edu_json = json.dumps(candidate.education or [])[:800]
    skills_str = ", ".join(candidate.skills or [])
    job_skills_str = ", ".join(job.required_skills or []) if hasattr(job, "required_skills") and job.required_skills else job.title

    prompt = QUESTION_GENERATION_PROMPT.format(
        job_title=job.title,
        job_description=(job.description or "")[:1500],
        job_skills=job_skills_str,
        candidate_name=candidate.full_name,
        candidate_exp_years=candidate.experience_years or 0,
        candidate_skills=skills_str,
        candidate_experience_json=exp_json,
        candidate_projects_json=proj_json,
        candidate_education_json=edu_json,
        raw_resume_text=raw_text
    )

    try:
        import asyncio
        response_text = asyncio.run(_groq_request(
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            json_mode=True,
            model="llama-3.3-70b-versatile",
            api_key=secondary_key
        ))
        
        if response_text:
            cleaned = response_text.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("```")[1]
                if cleaned.startswith("json"):
                    cleaned = cleaned[4:]
            cleaned = cleaned.strip()

            parsed = json.loads(cleaned)
            cand_qs = parsed.get("candidate_specific_questions", [])
            job_qs = parsed.get("job_requirement_questions", [])

            if len(cand_qs) >= 5 and len(job_qs) >= 5:
                logger.info(f"Secondary Groq successfully generated {len(cand_qs)} candidate-specific & {len(job_qs)} job requirement deep questions for Candidate ID {candidate.id}")
                
                # Format IDs properly
                for i, q in enumerate(cand_qs, 1):
                    q["id"] = i
                for i, q in enumerate(job_qs, 1):
                    q["id"] = i

                return {
                    "candidate_specific_questions": cand_qs[:10],
                    "job_requirement_questions": job_qs[:10],
                    "combined_questions": cand_qs[:5]
                }
    except Exception as e:
        logger.warning(f"Secondary Groq Question Generation failed, engaging fallback: {e}")

    # Fallback dynamic rule-based high-quality question builder
    return _build_fallback_deep_questions(candidate, job)


def _build_fallback_deep_questions(candidate: Any, job: Any) -> Dict[str, Any]:
    """
    Deterministic fallback providing deep engineering questions tailored to candidate's stack & projects.
    """
    skills = candidate.skills or ["Python", "FastAPI", "PostgreSQL"]
    projects = candidate.projects or []
    exp = candidate.experience or []

    cand_qs = []
    # Project 1 Deep Dive
    p1 = projects[0] if projects and isinstance(projects[0], dict) else {"title": "Intelligent Document Processing (IDP) Platform"}
    p1_title = p1.get("title", "IDP Platform")
    cand_qs.append({
        "id": 1,
        "question": f"In '{p1_title}', documents can have highly variable structure or low-quality OCR. How did you handle unformatted PDFs, and what multi-stage extraction fallback did you implement?",
        "difficulty": "Hard",
        "category": "Architecture & Failure Handling",
        "resume_evidence": f"Developed '{p1_title}'",
        "job_requirement": "System resilience & edge case engineering",
        "reasoning": "Evaluates candidate's real-world edge-case engineering for unformatted input documents.",
        "expected_answer_points": [
            "Describes layout-aware spatial bounding box extraction using PyMuPDF / OpenCV",
            "Explains multi-pass fallback (rule extraction -> LLM schema repair)",
            "Details confidence scoring thresholding for human-in-the-loop validation"
        ],
        "follow_up_questions": [
            "How did you evaluate extraction accuracy in production?",
            "What architectural changes would you make to process 1,000 documents per minute?"
        ]
    })

    # Tech 1 Deep Dive (FastAPI / Concurrency)
    s1 = skills[0] if skills else "FastAPI"
    cand_qs.append({
        "id": 2,
        "question": f"You relied on {s1} for core backend services. How did you design the request lifecycle to handle concurrent IO tasks without blocking main worker execution threads?",
        "difficulty": "Medium",
        "category": "Performance & Concurrency",
        "resume_evidence": f"Explicitly listed {s1} in core technical stack",
        "job_requirement": f"High performance API development with {s1}",
        "reasoning": f"Tests candidate depth in Python async event loops and threadpool offloading with {s1}.",
        "expected_answer_points": [
            "Explains difference between async coroutines and threadpool execution for CPU-heavy tasks",
            "Details database connection pool optimization and async drivers",
            "Mentions Celery / Redis background queue offloading for long-running jobs"
        ],
        "follow_up_questions": [
            "How do you profile memory leaks in async Python microservices?"
        ]
    })

    # Database & Storage Trade-off
    cand_qs.append({
        "id": 3,
        "question": "When storing vector embeddings or structured document metadata, why did you select PostgreSQL / FAISS over a native vector database like Qdrant? What latency or indexing trade-offs did you encounter?",
        "difficulty": "Hard",
        "category": "Trade-offs & Vector Databases",
        "resume_evidence": "Used PostgreSQL, FAISS vector search, and MongoDB",
        "job_requirement": "Vector Search and Database Architecture",
        "reasoning": "Validates system design trade-offs between relational DBs, in-memory FAISS indices, and cloud vector DBs.",
        "expected_answer_points": [
            "Compares in-memory FAISS IVF-Flat index speed vs persistent disk storage in PostgreSQL/pgvector",
            "Discusses index rebuild overhead when adding new candidate vector embeddings dynamically",
            "Explains hybrid keyword + semantic search filtering strategy"
        ],
        "follow_up_questions": [
            "How do you handle vector dimension mismatch or embedding model upgrades in a live database?"
        ]
    })

    # Internship / Production Experience
    if exp and isinstance(exp[0], dict):
        e1 = exp[0]
        comp = e1.get("company", "Tech Firm")
        role = e1.get("role", "AI/ML Intern")
        cand_qs.append({
            "id": 4,
            "question": f"During your time as {role} at {comp}, what was the most difficult production bug or system failure you encountered, and how did you debug and fix it?",
            "difficulty": "Medium",
            "category": "Debugging & Production Readiness",
            "resume_evidence": f"Worked as {role} at {comp}",
            "job_requirement": f"Engineering ownership & problem solving",
            "reasoning": "Measures real engineering ownership and root cause analysis during production incidents.",
            "expected_answer_points": [
                "Provides clear telemetry / log analysis steps (Structured logs, Sentry, Uvicorn tracebacks)",
                "Explains root cause identification (e.g. memory leak, connection exhaustion, LLM rate limit)",
                "Details regression test added to prevent duplicate failures in CI/CD pipeline"
            ],
            "follow_up_questions": [
                "How do you structure your CI/CD workflow to test microservices before production deployment?"
            ]
        })

    # Fill remaining to ensure 10 candidate specific questions
    while len(cand_qs) < 10:
        idx = len(cand_qs) + 1
        diff = "Easy" if idx <= 3 else ("Medium" if idx <= 7 else "Hard")
        cand_qs.append({
            "id": idx,
            "question": f"Question {idx}: Walk me through your design approach for building reliable, fault-tolerant software services using {skills[idx % len(skills)]}.",
            "difficulty": diff,
            "category": "System Design",
            "resume_evidence": f"Listed {skills[idx % len(skills)]} on resume",
            "job_requirement": f"Proficiency in {skills[idx % len(skills)]}",
            "reasoning": f"Evaluates practical engineering application of {skills[idx % len(skills)]}.",
            "expected_answer_points": [
                "Discusses modular separation of concerns and clean architecture layers",
                "Details automated unit/integration testing strategy",
                "Explains error handling and graceful fallback patterns"
            ],
            "follow_up_questions": [
                "What metrics would you monitor in Grafana/Prometheus for this service?"
            ]
        })

    job_qs = []
    job_req_skills = job.required_skills if hasattr(job, "required_skills") and job.required_skills else ["Python", "FastAPI", "PostgreSQL", "Docker"]
    for i, req_skill in enumerate(job_req_skills[:10], 1):
        diff = "Easy" if i <= 3 else ("Medium" if i <= 7 else "Hard")
        job_qs.append({
            "id": i,
            "question": f"Our job campaign explicitly requires strong experience with {req_skill}. Can you detail a production system where you implemented {req_skill}, highlighting architectural challenges and performance tuning?",
            "difficulty": diff,
            "category": "Job Requirement Validation",
            "resume_evidence": f"Candidate profile evaluated against {job.title}",
            "job_requirement": f"{req_skill} (Required for {job.title})",
            "reasoning": f"Validates practical production execution of required skill '{req_skill}'.",
            "expected_answer_points": [
                f"Demonstrates hands-on familiarity with core features of {req_skill}",
                "Describes production deployment or integration setup",
                "Highlights performance optimization or scaling technique applied"
            ],
            "follow_up_questions": [
                f"What are the biggest security or performance anti-patterns to avoid when using {req_skill}?"
            ]
        })

    while len(job_qs) < 10:
        idx = len(job_qs) + 1
        job_qs.append({
            "id": idx,
            "question": f"Requirement {idx}: How do you approach microservice security, input validation, and API rate-limiting in high-traffic applications?",
            "difficulty": "Hard" if idx > 7 else "Medium",
            "category": "Security & Scalability",
            "resume_evidence": "Evaluation against enterprise platform requirements",
            "job_requirement": "API Security & Rate Limiting",
            "reasoning": "Validates enterprise security standards and DDoS prevention knowledge.",
            "expected_answer_points": [
                "Mentions JWT OAuth2 bearer token validation and RBAC middleware",
                "Explains Redis sliding-window token bucket rate limiting",
                "Describes Pydantic payload validation to sanitize malformed user input"
            ],
            "follow_up_questions": [
                "How do you handle API key rotation without causing service downtime?"
            ]
        })

    return {
        "candidate_specific_questions": cand_qs[:10],
        "job_requirement_questions": job_qs[:10],
        "combined_questions": cand_qs[:5]
    }
