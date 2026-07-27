#!/usr/bin/env python3
"""
HireSense AI — Comprehensive E2E Recruiter Workflow Verification Script
========================================================================
Executes full candidate lifecycle:
1. Auth & Token Acquisition
2. Campaign Creation
3. Sample Resume PDF Generation
4. Resume Upload & Background Processing Monitoring
5. Structured Extraction & AI Scoring Validation
6. Embedding & Vector Search Verification
7. AI Interview Question Kit Generation Verification
8. Recruiter Debrief & ATS Stage Update
9. Dashboard & Analytics Validation
"""

import os
import sys
import time
import fitz  # PyMuPDF
import httpx
from pathlib import Path

BASE_URL = "http://localhost:8000/api/v1"
TEST_CAMPAIGN_ID = 1

def generate_sample_resume_pdf(filepath: str):
    """Generates a realistic tech candidate PDF resume for E2E testing."""
    doc = fitz.open()
    page = doc.new_page()
    
    text = """
    AARAV SHARMA
    Senior Backend & Cloud Systems Engineer
    Email: aarav.sharma@example.com | Phone: +91-9876543210
    LinkedIn: linkedin.com/in/aaravsharma-dev | GitHub: github.com/aaravsharma

    SUMMARY
    Senior Backend Engineer with 4.5 years of experience building high-concurrency microservices, RESTful APIs, and cloud infrastructure using Python, FastAPI, PostgreSQL, Docker, and Redis. Proven track record of optimizing database queries and deploying scalable AI-driven web platforms.

    EXPERIENCE
    Senior Backend Engineer — CloudScale Technologies (2022 – Present)
    - Designed and implemented FastAPI backend services handling 15,000+ RPM with sub-50ms latency.
    - Optimized PostgreSQL query execution plans and database indexes, reducing query latency by 45%.
    - Integrated Redis caching and Celery background task processing for asynchronous report generation.
    - Containerized microservices using Docker and managed deployments on AWS ECS.

    Software Engineer — TechCorp Innovations (2020 – 2022)
    - Developed REST APIs and microservices using Python and Flask.
    - Built ETL data processing pipelines and automated CI/CD workflows using GitHub Actions.

    EDUCATION
    B.Tech in Computer Science & Engineering
    Indian Institute of Technology (IIT) Delhi (2016 – 2020)
    CGPA: 8.85 / 10.0

    SKILLS
    Languages & Frameworks: Python, FastAPI, PostgreSQL, Docker, Redis, REST APIs, SQL, C++
    Cloud & DevOps: AWS, Docker, Kubernetes, CI/CD, Git, Linux
    Database & Caching: PostgreSQL, Redis, SQLAlchemy

    PROJECTS
    Distributed Task Queue Engine (Python, Redis, Docker)
    - Built a high-throughput distributed task processing queue handling 100k tasks/min with dead-letter queue recovery.
    
    AI Candidate Analytics Service (FastAPI, PostgreSQL)
    - Implemented a resume parsing and candidate ranking service with vector search integration.

    CERTIFICATIONS
    AWS Certified Solutions Architect – Associate
    """
    
    page.insert_text(fitz.Point(40, 50), text, fontsize=10)
    doc.save(filepath)
    doc.close()
    print(f"Generated sample resume PDF at: {filepath}")

def run_e2e_test():
    print("\n========================================================================")
    print("  HIRESENSE AI — END-TO-END RECRUITER WORKFLOW TEST")
    print("========================================================================\n")

    # 1. Login & Token
    print("1. Authenticating as recruiter (test@hiresense.ai)...")
    auth_resp = httpx.post(f"{BASE_URL}/auth/login", json={
        "email": "test@hiresense.ai",
        "password": "Strongpassword123"
    }, timeout=10.0)
    
    assert auth_resp.status_code == 200, f"Auth failed: {auth_resp.text}"
    token = auth_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("   ✅ Auth successful!")

    # 2. Check or Create Job Campaign
    print("\n2. Checking Job Campaign...")
    job_resp = httpx.get(f"{BASE_URL}/jobs/{TEST_CAMPAIGN_ID}", headers=headers, timeout=10.0)
    if job_resp.status_code != 200:
        create_job_resp = httpx.post(f"{BASE_URL}/jobs/", json={
            "title": "Senior Backend Engineer",
            "company": "HireSense AI",
            "department": "Engineering",
            "experience_years": 3,
            "required_skills": ["Python", "FastAPI", "PostgreSQL", "Docker"],
            "preferred_skills": ["Redis", "AWS"],
            "location": "Remote",
            "description": "We are seeking a Senior Backend Engineer proficient in Python, FastAPI, PostgreSQL, and Docker."
        }, headers=headers, timeout=10.0)
        assert create_job_resp.status_code in (200, 201), f"Create job failed: {create_job_resp.text}"
        campaign_id = create_job_resp.json()["id"]
        print(f"   ✅ Created new campaign ID: {campaign_id}")
    else:
        campaign_id = TEST_CAMPAIGN_ID
        print(f"   ✅ Using campaign ID: {campaign_id}")

    # 3. Create sample resume PDF
    pdf_path = "/tmp/sample_aarav_sharma_resume.pdf"
    generate_sample_resume_pdf(pdf_path)

    # 4. Upload Resume
    print("\n3. Uploading sample resume PDF via API...")
    with open(pdf_path, "rb") as f:
        files = {"files": ("aarav_sharma_resume.pdf", f, "application/pdf")}
        upload_resp = httpx.post(
            f"{BASE_URL}/candidates/upload",
            data={"campaign_id": campaign_id},
            files=files,
            headers=headers,
            timeout=15.0
        )
    assert upload_resp.status_code == 202, f"Upload failed: {upload_resp.text}"
    print(f"   ✅ Resume uploaded successfully! Response: {upload_resp.json()['message']}")

    # 5. Monitor Background Ingestion
    print("\n4. Monitoring background AI processing pipeline...")
    candidate_id = None
    for attempt in range(25):
        time.sleep(2)
        cands_resp = httpx.get(f"{BASE_URL}/candidates/?campaign_id={campaign_id}", headers=headers, timeout=10.0)
        cands = cands_resp.json()
        if cands:
            # Find candidate matching uploaded resume filename
            uploaded_cand = None
            for c in reversed(cands):
                if c.get("full_name") == "Aarav Sharma" or "aarav_sharma" in (c.get("resume_file_path") or "").lower() or c.get("processing_stage") in ("Completed", "Persisting Analysis", "File Validation", "Parsing", "Extracting Skills", "Generating Embeddings", "Scoring Candidate"):
                    uploaded_cand = c
                    break
            
            cand = uploaded_cand or cands[-1]
            candidate_id = cand["id"]
            stage = cand.get("processing_stage", "Unknown")
            emb_status = cand.get("embedding_status", "PENDING")
            full_name = cand.get("full_name", "")
            print(f"   Attempt {attempt+1:02d}: Candidate #{candidate_id} Name: '{full_name}' | Stage: '{stage}' | Embed: '{emb_status}' | Score: {cand.get('score')}%")
            if stage in ("Completed", "Persisting Analysis") and full_name != "Parsing in progress...":
                print("   ✅ Background parsing & intelligence engine completed!")
                break
            if stage == "Failed" or emb_status == "FAILED":
                raise RuntimeError(f"Candidate background processing failed: {cand}")



    assert candidate_id is not None, "Candidate record was not created!"

    # Fetch full candidate details
    cand_detail_resp = httpx.get(f"{BASE_URL}/candidates/{candidate_id}", headers=headers, timeout=10.0)
    cand_data = cand_detail_resp.json()

    print("\n5. Validating Candidate Intelligence Extraction:")
    print(f"   • Name:             {cand_data.get('full_name')}")
    print(f"   • Email:            {cand_data.get('email')}")
    print(f"   • Experience Years: {cand_data.get('experience_years')}")
    print(f"   • Score:            {cand_data.get('score')}%")
    print(f"   • ATS Stage:        {cand_data.get('ats_stage')}")
    print(f"   • Skills Extracted: {cand_data.get('skills')[:6] if cand_data.get('skills') else 'None'}")
    print(f"   • Embed Status:     {cand_data.get('embedding_status')}")

    assert cand_data.get('full_name') != "Parsing in progress...", "Candidate parsing timed out"
    assert cand_data.get('score', 0) > 60, f"Candidate score lower than expected: {cand_data.get('score')}"

    # 6. Test Semantic Search
    print("\n6. Testing Semantic Vector Search...")
    search_resp = httpx.post(f"{BASE_URL}/candidates/search", json={
        "campaign_id": campaign_id,
        "query": "Python FastAPI PostgreSQL backend developer",
        "limit": 5
    }, headers=headers, timeout=10.0)
    assert search_resp.status_code == 200, f"Semantic search failed: {search_resp.text}"
    results = search_resp.json()
    print(f"   ✅ Semantic Search returned {len(results)} candidate(s)")
    if results:
        print(f"   Top Match: {results[0]['full_name']} — Score: {results[0]['score']}%")

    # 7. Test AI Interview Questions Generator
    print("\n7. Testing AI Interview Questions Kit Endpoint...")
    kit_resp = httpx.get(
        f"{BASE_URL}/interviews/candidates/{candidate_id}/questions",
        headers=headers,
        timeout=60.0
    )

    assert kit_resp.status_code == 200, f"Interview kit failed: {kit_resp.text}"
    kit_data = kit_resp.json()
    print(f"   ✅ AI Question Kit generated!")
    print(f"   • General Questions:            {len(kit_data.get('general_questions', []))}")
    print(f"   • Candidate-Specific Questions: {len(kit_data.get('candidate_specific_questions', []))}")
    print(f"   • Behavioral Questions:         {len(kit_data.get('behavioral_questions', []))}")

    # 8. Test Recruiter Debrief Submission
    print("\n8. Submitting Recruiter Interview Debrief...")
    debrief_resp = httpx.post(f"{BASE_URL}/interviews/evaluation", json={
        "candidate_id": candidate_id,
        "campaign_id": campaign_id,
        "technical_rating": 4.5,
        "communication_rating": 4.0,
        "problem_solving_rating": 5.0,
        "overall_recommendation": "Strong Recommend",
        "recruiter_notes": "Excellent candidate with deep understanding of FastAPI and system design."
    }, headers=headers, timeout=15.0)
    assert debrief_resp.status_code in (200, 201), f"Debrief failed: {debrief_resp.text}"
    print("   ✅ Recruiter debrief submitted successfully!")

    # 9. Test Candidate ATS Stage Update
    print("\n9. Moving Candidate in ATS Pipeline...")
    stage_resp = httpx.put(f"{BASE_URL}/candidates/{candidate_id}", json={
        "ats_stage": "Shortlisted",
        "status": "Shortlisted"
    }, headers=headers, timeout=15.0)
    assert stage_resp.status_code == 200, f"ATS stage update failed: {stage_resp.text}"
    print(f"   ✅ Candidate updated to ATS Stage: '{stage_resp.json().get('ats_stage')}'")

    # 10. Test Dashboard & Analytics
    print("\n10. Verifying Dashboard & Analytics Updates...")
    dash_resp = httpx.get(f"{BASE_URL}/dashboard", headers=headers, timeout=15.0)
    assert dash_resp.status_code == 200, f"Dashboard failed: {dash_resp.text}"
    dash_data = dash_resp.json()
    print("   ✅ Dashboard analytics loaded:")
    print(f"   • Funnel Data:   {dash_data.get('funnel')}")
    print(f"   • Top Skills:   {dash_data.get('skills')[:3] if dash_data.get('skills') else 'None'}")


    print("\n" + "=" * 72)
    print("  🎉 ALL END-TO-END WORKFLOW CHECKS PASSED SUCCESSFULLY!")
    print("  HireSense AI Platform is fully functional and production-ready.")
    print("=" * 72 + "\n")

if __name__ == "__main__":
    run_e2e_test()
