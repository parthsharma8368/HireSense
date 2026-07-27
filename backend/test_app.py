import sys
import os
import time

# Add root folder to path so imports work correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.core.database import SessionLocal, Base, engine
from backend.app.models.user import User

client = TestClient(app)

from sqlalchemy import text

def test_auth_flow():
    print("Initializing test database...")
    Base.metadata.create_all(bind=engine)
    
    # 1. Test Root endpoint
    print("Testing root API endpoint...")
    response = client.get("/")
    assert response.status_code == 200
    assert "Welcome" in response.json()["message"]
    
    # 1b. Test Health endpoint
    print("Testing system health check endpoint...")
    health_resp = client.get("/api/v1/health")
    assert health_resp.status_code == 200
    health_data = health_resp.json()
    assert "status" in health_data
    assert "services" in health_data
    assert "groq" in health_data["services"]
    assert "qdrant" in health_data["services"]
    
    # 2. Test registration
    print("Testing user registration endpoint...")
    unique_email = f"qa_test_{int(time.time())}@hiresense.ai"
    reg_data = {
        "email": unique_email,
        "password": "Strongpassword123",
        "full_name": "Parth Sharma",
        "organization": "HireSense Corp"
    }
    response = client.post("/api/v1/auth/register", json=reg_data)
    assert response.status_code == 201
    user_data = response.json()
    assert user_data["email"] == unique_email
    assert user_data["full_name"] == "Parth Sharma"
    assert user_data["organization"] == "HireSense Corp"
    assert "id" in user_data
    
    # 3. Test duplicate registration failure
    print("Testing duplicate user registration...")
    response = client.post("/api/v1/auth/register", json=reg_data)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]
    
    # 4. Test login
    print("Testing login (JSON) endpoint...")
    login_data = {
        "email": unique_email,
        "password": "Strongpassword123"
    }
    response = client.post("/api/v1/auth/login", json=login_data)
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"
    
    token = token_data["access_token"]
    
    # 5. Test login-form (for Swagger docs)
    print("Testing login-form endpoint...")
    response = client.post("/api/v1/auth/login-form", data={"username": unique_email, "password": "Strongpassword123"})
    assert response.status_code == 200
    assert "access_token" in response.json()
    
    # 6. Test login failure
    print("Testing incorrect login credentials...")
    response = client.post("/api/v1/auth/login", json={"email": unique_email, "password": "wrongpassword"})
    assert response.status_code == 400
    
    # 7. Test get current user profile (/me)
    print("Testing /me authenticated profile retrieval...")
    headers = {"Authorization": f"Bearer {token}"}
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == 200
    me_data = response.json()
    assert me_data["email"] == unique_email
    assert me_data["full_name"] == "Parth Sharma"
    
    # 8. Test /me with invalid token
    print("Testing /me with invalid token...")
    bad_headers = {"Authorization": "Bearer badtokenhere"}
    response = client.get("/api/v1/auth/me", headers=bad_headers)
    assert response.status_code == 401
    
    print("\nAll Auth Tests Passed Successfully!")
    
    # Run Job Campaign CRUD tests
    _run_jobs_flow(token)

def _run_jobs_flow(token: str):
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Create a Job Campaign
    print("Testing Job Campaign creation...")
    job_payload = {
        "title": "Backend Software Engineer",
        "company": "HireSense AI",
        "department": "Engineering",
        "experience_years": 3,
        "min_cgpa": 7.5,
        "required_skills": ["Python", "FastAPI", "PostgreSQL"],
        "preferred_skills": ["Docker", "Qdrant"],
        "education_requirements": "B.Tech in Computer Science or equivalent",
        "location": "Remote",
        "salary": "$80,000 - $120,000",
        "employment_type": "Full-time",
        "custom_weightage": {
            "skills": 0.4,
            "experience": 0.3,
            "education": 0.1,
            "projects": 0.2
        }
    }
    response = client.post("/api/v1/jobs/", json=job_payload, headers=headers)
    assert response.status_code == 201
    job_data = response.json()
    assert job_data["title"] == "Backend Software Engineer"
    assert job_data["company"] == "HireSense AI"
    assert job_data["experience_years"] == 3
    assert job_data["min_cgpa"] == 7.5
    assert "FastAPI" in job_data["required_skills"]
    assert job_data["custom_weightage"]["skills"] == 0.4
    assert "id" in job_data
    job_id = job_data["id"]
    
    # 2. Read all Job Campaigns
    print("Testing read all jobs...")
    response = client.get("/api/v1/jobs/", headers=headers)
    assert response.status_code == 200
    jobs_list = response.json()
    assert len(jobs_list) >= 1
    assert any(j["id"] == job_id for j in jobs_list)
    
    # 3. Read specific Job Campaign by ID
    print("Testing read job by ID...")
    response = client.get(f"/api/v1/jobs/{job_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Backend Software Engineer"
    # 4. Update Job Campaign
    print("Testing update job campaign...")
    update_payload = {
        "title": "Senior Backend Developer",
        "experience_years": 5
    }
    response = client.put(f"/api/v1/jobs/{job_id}", json=update_payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Senior Backend Developer"
    assert response.json()["experience_years"] == 5
    
    # Run Candidate Ingestion tests against this active job campaign
    _run_candidate_flow(token, job_id)
    
    # 5. Delete Job Campaign
    print("Testing delete job campaign...")
    response = client.delete(f"/api/v1/jobs/{job_id}", headers=headers)
    assert response.status_code == 204
    
    # 6. Verify deleted job is gone
    response = client.get(f"/api/v1/jobs/{job_id}", headers=headers)
    assert response.status_code == 404
    
    print("\nAll Job CRUD Tests Passed Successfully!")
    print("\nAll Scaffolding, Auth, and Job Management Verification Flows are Complete!")

def _run_candidate_flow(token: str, job_id: int):
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Create a dummy docx resume file
    print("Creating dummy Word doc resume for testing...")
    import docx
    doc = docx.Document()
    doc.add_paragraph(
        "Alex Mercer\n"
        "Email: alex.mercer@gmail.com\n"
        "Phone: +1 (555) 012-3456\n"
        "LinkedIn: linkedin.com/in/alexmercer\n"
        "GitHub: github.com/alexmercer\n\n"
        "SUMMARY\n"
        "Experienced Backend Developer specialized in building microservices and REST APIs.\n\n"
        "SKILLS\n"
        "Python, FastAPI, PostgreSQL, Docker, Git, REST APIs, JSON\n\n"
        "EDUCATION\n"
        "B.S. in Computer Science - State University, 2021 (CGPA: 8.2)\n\n"
        "EXPERIENCE\n"
        "Software Engineer at CloudTech Systems (2021 - Present)\n"
        "Developed FastAPI services and integrated PostgreSQL databases."
    )
    test_file_path = "test_resume.docx"
    doc.save(test_file_path)
    
    # 2. Upload Candidate resume via API
    print("Uploading candidate resume file...")
    with open(test_file_path, "rb") as f:
        response = client.post(
            "/api/v1/candidates/upload",
            data={"campaign_id": job_id},
            files={"files": (test_file_path, f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            headers=headers
        )
    
    assert response.status_code == 202
    res_data = response.json()
    assert "Successfully queued" in res_data["message"]
    
    # Clean up local dummy file
    if os.path.exists(test_file_path):
        os.remove(test_file_path)
        
    # 3. Wait for background parser task to complete and write to DB
    print("Waiting for background resume parsing worker to complete...")
    import time
    candidate_id = None
    for attempt in range(10):
        time.sleep(1.0)
        # Fetch candidate list for this campaign
        list_resp = client.get(f"/api/v1/candidates/?campaign_id={job_id}", headers=headers)
        assert list_resp.status_code == 200
        candidates = list_resp.json()
        if len(candidates) > 0:
            candidate_id = candidates[0]["id"]
            print(f"Candidate found in database on attempt {attempt+1}!")
            break
            
    assert candidate_id is not None, "Candidate was not ingested by background worker in time."
    
    # 4. Verify candidate parsed details
    print("Testing read candidate by ID and verifying parsed details...")
    cand_resp = client.get(f"/api/v1/candidates/{candidate_id}", headers=headers)
    assert cand_resp.status_code == 200
    cand_data = cand_resp.json()
    
    # Since GROQ_API_KEY is not set in dummy unit tests, it will use the fallback parser:
    # Fallback extracts name from first line: "Alex Mercer"
    # Fallback extracts email: "alex.mercer@gmail.com"
    # Fallback extracts phone: "+1 (555) 012-3456" (or similar)
    # Fallback detects skills: "Python", "FastAPI", "PostgreSQL", "Docker", "Git"
    assert cand_data["full_name"] == "Alex Mercer"
    assert cand_data["email"] == "alex.mercer@gmail.com"
    assert "Python" in cand_data["skills"]
    assert "FastAPI" in cand_data["skills"]
    
    # Verify candidate score based on skill overlap match details
    # Job required_skills: ["Python", "FastAPI", "PostgreSQL"] (3 skills)
    # Candidate skills parsed: "Python", "FastAPI", "PostgreSQL" -> normalized hybrid score
    # Verify candidate fit score is calculated and match details are present
    assert cand_data["score"] > 0.0
    assert "hybrid_score_breakdown" in cand_data["match_details"]
    
    # 5. Semantic Vector Search Query
    print("Testing semantic search endpoint (/search)...")
    search_resp = client.get(f"/api/v1/candidates/search?campaign_id={job_id}&query=FastAPI+microservices+engineer&similarity_threshold=-1.0", headers=headers)
    print(f"DEBUG: Search API response status = {search_resp.status_code}, content = {search_resp.text}")
    assert search_resp.status_code == 200
    search_data = search_resp.json()
    assert len(search_data) > 0
    assert search_data[0]["id"] == candidate_id
    # Since we normalize scores, it should have a valid similarity score
    assert search_data[0]["score"] > 0.0
    
    # 5b. Empty search query validation
    print("Testing empty search query rejection...")
    empty_resp = client.get(f"/api/v1/candidates/search?campaign_id={job_id}&query=", headers=headers)
    assert empty_resp.status_code == 400
    
    # 5c. Similarity threshold cut validation
    print("Testing similarity threshold filtering...")
    threshold_resp = client.get(f"/api/v1/candidates/search?campaign_id={job_id}&query=FastAPI+engineer&similarity_threshold=99.0", headers=headers)
    assert threshold_resp.status_code == 200
    assert len(threshold_resp.json()) == 0
    
    # 5d. Experience pre-filtering validation
    print("Testing experience metadata pre-filtering (experience too low)...")
    exp_resp_low = client.get(f"/api/v1/candidates/search?campaign_id={job_id}&query=FastAPI+engineer&similarity_threshold=-1.0&min_experience=15.0", headers=headers)
    assert exp_resp_low.status_code == 200
    assert len(exp_resp_low.json()) == 0
    
    print("Testing experience metadata pre-filtering (experience sufficient)...")
    exp_resp_high = client.get(f"/api/v1/candidates/search?campaign_id={job_id}&query=FastAPI+engineer&similarity_threshold=-1.0&min_experience=0.0", headers=headers)
    assert exp_resp_high.status_code == 200
    assert len(exp_resp_high.json()) > 0
    
    # 5e. Rate Limiter validation
    print("Testing search API rate limiter...")
    from backend.app.api.endpoints.candidates import SEARCH_RATE_LIMITS
    import time
    client_key = "testclient"
    SEARCH_RATE_LIMITS[client_key] = [time.time()] * 60
    rate_resp = client.get(f"/api/v1/candidates/search?campaign_id={job_id}&query=rate+limit&similarity_threshold=-1.0", headers=headers)
    assert rate_resp.status_code == 429, "Rate limiter did not block request after exceeding limit."
    print("Rate limiter successfully triggered 429 Too Many Requests!")
    SEARCH_RATE_LIMITS.clear()
    
    # Reset in-memory rate limiter so subsequent tests aren't blocked
    from backend.app.api.endpoints.candidates import SEARCH_RATE_LIMITS
    SEARCH_RATE_LIMITS.clear()
    
    # 5f. Explain Candidate Match validation
    print("Testing candidate explainability endpoint (/explain)...")
    explain_resp = client.get(f"/api/v1/candidates/{candidate_id}/explain", headers=headers)
    assert explain_resp.status_code == 200
    explain_data = explain_resp.json()
    assert explain_data["candidate_id"] == candidate_id
    assert explain_data["campaign_id"] == job_id
    assert explain_data["overall_score"] > 0.0
    assert "skills_coverage" in explain_data
    assert "experience_match" in explain_data
    assert "recommendation_summary" in explain_data
    assert len(explain_data["key_strengths"]) > 0
    
    # 6. Update Candidate status
    print("Testing candidate status update...")
    update_data = {"status": "Shortlisted"}
    update_resp = client.put(f"/api/v1/candidates/{candidate_id}/status", json=update_data, headers=headers)
    assert update_resp.status_code == 200
    assert update_resp.json()["status"] == "Shortlisted"
    
    # Run analytics metrics tests while candidate is active
    _run_analytics_flow(token, job_id)
    
    # 7. Delete Candidate
    print("Testing delete candidate...")
    del_resp = client.delete(f"/api/v1/candidates/{candidate_id}", headers=headers)
    assert del_resp.status_code == 204
    
    # Verify candidate is gone
    check_resp = client.get(f"/api/v1/candidates/{candidate_id}", headers=headers)
    assert check_resp.status_code == 404
    
    print("\nAll Candidate Ingestion and Upload Tests Passed Successfully!")

def _run_analytics_flow(token: str, job_id: int):
    headers = {"Authorization": f"Bearer {token}"}
    
    # 1. Dashboard
    print("Testing dashboard analytics endpoint...")
    resp = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "funnel" in data
    assert "top_skills" in data or "skills" in data
    assert "campaigns" in data
    assert "processing_status" in data or "resume_status" in data
    assert "insights" in data
    
    # 2. Funnel
    print("Testing funnel analytics endpoint...")
    resp = client.get(f"/api/v1/analytics/funnel?campaign_id={job_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1
    
    # 3. Skills
    print("Testing skills analytics endpoint...")
    resp = client.get(f"/api/v1/analytics/skills?campaign_id={job_id}", headers=headers)
    assert resp.status_code == 200
    skills_list = resp.json()
    skills_names = [s["skill"] for s in skills_list]
    assert "Python" in skills_names
    assert "FastAPI" in skills_names
    
    # 4. Experience
    print("Testing experience distribution endpoint...")
    resp = client.get(f"/api/v1/analytics/experience?campaign_id={job_id}", headers=headers)
    assert resp.status_code == 200
    exp_data = resp.json()
    assert any(count > 0 for count in exp_data.values())
    
    # 5. Export CSV
    print("Testing export CSV endpoint...")
    resp = client.get(f"/api/v1/analytics/export?campaign_id={job_id}&format=csv", headers=headers)
    assert resp.status_code == 200
    assert "text/csv" in resp.headers["Content-Type"]
    assert "Alex Mercer" in resp.text
    
    # 6. Export JSON
    print("Testing export JSON endpoint...")
    resp = client.get(f"/api/v1/analytics/export?campaign_id={job_id}&format=json", headers=headers)
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1
    
    # 7. Export Excel
    print("Testing export Excel endpoint...")
    resp = client.get(f"/api/v1/analytics/export?campaign_id={job_id}&format=excel", headers=headers)
    assert resp.status_code == 200
    assert resp.headers["Content-Type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert len(resp.content) > 0
    
    # 8. Export Invalid
    print("Testing export invalid format...")
    resp = client.get(f"/api/v1/analytics/export?campaign_id={job_id}&format=invalid", headers=headers)
    assert resp.status_code == 400
    
    # 9. No Auth
    print("Testing analytics endpoints authentication security...")
    no_auth_resp = client.get("/api/v1/analytics/dashboard")
    assert no_auth_resp.status_code == 401

if __name__ == "__main__":
    test_auth_flow()
