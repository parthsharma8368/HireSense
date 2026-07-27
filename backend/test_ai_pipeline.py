"""
HireSense AI — Comprehensive AI Resume Pipeline Verification Suite

Tests the end-to-end AI resume parsing and intelligence generation pipeline across edge cases:
1. Valid resume with complete Groq AI extraction
2. Scanned / OCR text resume
3. Extremely long resume
4. Missing Job Description fallback
5. Invalid API key / LLM timeout fallback handling
6. Verification that NO debug/error messages or 're-upload' prompts are exposed to users.
"""
import sys
import os
import asyncio
import logging

# Ensure root import path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend.app.services.ai_parser import parse_resume_with_groq, _generate_fallback_structure
from backend.app.services.parser import extract_text_from_bytes, extract_contact_info_fallback

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_ai_pipeline")


def run_pipeline_tests():
    print("=================================================================")
    print("Starting HireSense AI Resume Analysis Pipeline Test Suite...")
    print("=================================================================")

    # Test Case 1: Valid Software Engineer Resume
    print("\n[Test 1] Valid Technical Resume Parsing...")
    valid_resume_text = """
    Parth Sharma
    Email: parth.sharma@hiresense.ai | Phone: +1 (555) 234-5678
    LinkedIn: linkedin.com/in/parthsharma | GitHub: github.com/parthsharma
    
    EXECUTIVE SUMMARY
    Senior Full-Stack & AI Engineer with 4 years of experience building scalable backend microservices,
    RAG pipelines, and cloud native architectures.
    
    TECHNICAL SKILLS
    Languages: Python, TypeScript, JavaScript, SQL
    Frameworks & Tools: FastAPI, React, Next.js, Node.js, Docker, Kubernetes, LangChain, FAISS, PostgreSQL, Redis
    
    WORK EXPERIENCE
    Lead AI Engineer | HireSense AI | 2022 - Present
    - Designed and implemented high-throughput resume processing engine handling 10,000+ candidate files daily.
    - Built sub-200ms hybrid search vector retrieval pipeline using Qdrant and Groq LLaMA models.
    
    PROJECTS
    1. HireSense AI Copilot: Enterprise recruiting platform with real-time candidate ranking and AI debrief generation.
    2. Distributed Vector Search Cache: Redis-backed semantic cache reducing LLM latency by 45%.
    
    EDUCATION
    B.S. in Computer Science | Stanford University | CGPA: 3.9 / 4.0
    """
    
    sample_jd = """
    Job Title: Senior Backend AI Engineer
    Company: HireSense AI
    Required Skills: Python, FastAPI, PostgreSQL, Docker, RAG, Vector Databases
    Experience: 3+ years
    """

    res1 = asyncio.run(parse_resume_with_groq(valid_resume_text, sample_jd))
    assert res1.get("full_name") == "Parth Sharma", f"Expected 'Parth Sharma', got '{res1.get('full_name')}'"
    assert "Python" in res1.get("skills", []), "Expected 'Python' in extracted skills"
    assert res1.get("summary") is not None, "Summary must not be None"
    
    # Assert no error text in summary or profile
    summary_str = res1.get("summary", "")
    assert "re-upload" not in summary_str.lower(), "Summary must never contain 're-upload'"
    assert "unavailable" not in summary_str.lower(), "Summary must never contain 'unavailable'"
    print(f"  -> Candidate: {res1['full_name']}")
    print(f"  -> Extracted Skills: {res1['skills'][:5]}")
    print(f"  -> Executive Summary: {res1['summary'][:120]}...")
    print("  ✓ Test 1 Passed!")

    # Test Case 2: Rule-Based Fallback (No Debug Strings Exposed)
    print("\n[Test 2] Rule-Based Fallback Summary Cleanliness...")
    fallback_res = _generate_fallback_structure(valid_resume_text, sample_jd)
    fb_summary = fallback_res.get("summary", "")
    fb_prof = fallback_res.get("candidate_profile", {}).get("professional_summary", "")
    
    assert "re-upload" not in fb_summary.lower(), "Fallback summary contains 're-upload'!"
    assert "unavailable" not in fb_summary.lower(), "Fallback summary contains 'unavailable'!"
    assert "regex-extracted" not in fb_prof.lower(), "Fallback profile contains 'regex-extracted'!"
    assert "please re-upload" not in fb_prof.lower(), "Fallback profile contains 'please re-upload'!"
    print(f"  -> Fallback Summary: {fb_summary[:120]}...")
    print(f"  -> Professional Summary: {fb_prof[:120]}...")
    print("  ✓ Test 2 Passed!")

    # Test Case 3: OCR / Scanned Text Resume
    print("\n[Test 3] Scanned / OCR Text Resume Parsing...")
    ocr_resume_text = """
    PARTH SHARMA
    parth@example.com | 9876543210
    SKILLS: Python, FastAPI, Docker, PostgreSQL
    EXPERIENCE: Software Developer at TechCorp (2 years)
    PROJECT: E-Commerce API Microservices
    """
    res3 = asyncio.run(parse_resume_with_groq(ocr_resume_text, sample_jd))
    assert res3.get("full_name") == "Parth Sharma", f"Expected 'Parth Sharma', got '{res3.get('full_name')}'"
    print(f"  -> Candidate: {res3['full_name']}")
    print("  ✓ Test 3 Passed!")

    # Test Case 4: Extremely Long Resume (No Truncation Failure)
    print("\n[Test 4] Extremely Long Resume Text Handling...")
    long_text = valid_resume_text + ("\nAdditional project and experience details...\n" * 200)
    res4 = asyncio.run(parse_resume_with_groq(long_text, sample_jd))
    assert res4.get("full_name") == "Parth Sharma"
    print("  ✓ Test 4 Passed!")

    # Test Case 5: Missing Job Description (Default Fallback JD)
    print("\n[Test 5] Missing Job Description Handling...")
    res5 = asyncio.run(parse_resume_with_groq(valid_resume_text, job_description=None))
    assert res5.get("full_name") == "Parth Sharma"
    assert res5.get("interview_kit") is not None
    print("  ✓ Test 5 Passed!")

    print("\n=================================================================")
    print("ALL AI RESUME PIPELINE TESTS PASSED SUCCESSFULLY!")
    print("=================================================================")


if __name__ == "__main__":
    run_pipeline_tests()
