import sys
import os
import io
import pytest
from fastapi.testclient import TestClient

# Add root folder to path so imports work correctly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.app.main import app
from backend.app.core.database import SessionLocal, Base, engine
from backend.app.models.user import User
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    # Clean and initialize database tables for testing
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

def get_auth_token(email: str, password: str, full_name: str) -> str:
    # Register
    reg_payload = {
        "email": email,
        "password": password,
        "full_name": full_name,
        "organization": "Test Corp"
    }
    client.post("/api/v1/auth/register", json=reg_payload)
    
    # Login
    login_payload = {
        "email": email,
        "password": password
    }
    resp = client.post("/api/v1/auth/login", json=login_payload)
    return resp.json()["access_token"]

def test_analytics_full_flow():
    # 1. Register & Login Recruiter 1 and Recruiter 2
    token1 = get_auth_token("recruiter1@test.com", "Pass123456", "Recruiter One")
    token2 = get_auth_token("recruiter2@test.com", "Pass123456", "Recruiter Two")

    
    headers1 = {"Authorization": f"Bearer {token1}"}
    headers2 = {"Authorization": f"Bearer {token2}"}
    
    # 2. Test JWT Authentication requirement
    no_auth_resp = client.get("/api/v1/dashboard")
    assert no_auth_resp.status_code == 401
    
    invalid_auth_resp = client.get("/api/v1/dashboard", headers={"Authorization": "Bearer badtoken"})
    assert invalid_auth_resp.status_code == 401
    
    # 3. Test empty database state metrics for Recruiter 1
    dashboard_resp = client.get("/api/v1/dashboard", headers=headers1)
    assert dashboard_resp.status_code == 200
    data = dashboard_resp.json()
    
    # Verify exact keys in composite dashboard response
    for key in ["funnel", "skills", "colleges", "cgpa", "experience", "campaigns", "resume_status", "activity", "insights"]:
        assert key in data
        
    assert data["funnel"]["total"] == 0
    assert len(data["skills"]) == 0
    assert len(data["colleges"]) == 0
    assert data["cgpa"]["average"] == 0.0
    assert data["experience"]["0-1"] == 0
    assert len(data["campaigns"]) == 0
    assert data["resume_status"]["completed"] == 0
    assert len(data["activity"]) == 0
    assert len(data["insights"]) == 0

    # 4. Recruiter 1 creates Campaign 1
    job_payload1 = {
        "title": "Software Engineer",
        "company": "Recruiter One Corp",
        "experience_years": 2,
        "min_cgpa": 7.0,
        "required_skills": ["Python", "FastAPI"],
        "custom_weightage": {"skills": 0.5, "experience": 0.5}
    }
    create_job_resp1 = client.post("/api/v1/jobs/", json=job_payload1, headers=headers1)
    assert create_job_resp1.status_code == 201
    job_id1 = create_job_resp1.json()["id"]
    
    # Recruiter 2 creates Campaign 2
    job_payload2 = {
        "title": "Product Manager",
        "company": "Recruiter Two Corp",
        "experience_years": 5,
        "min_cgpa": 8.0,
        "required_skills": ["Agile", "Scrum"],
        "custom_weightage": {"skills": 0.5, "experience": 0.5}
    }
    create_job_resp2 = client.post("/api/v1/jobs/", json=job_payload2, headers=headers2)
    assert create_job_resp2.status_code == 201
    job_id2 = create_job_resp2.json()["id"]
    
    # 5. Test ownership validation / invalid campaign IDs
    # Recruiter 1 tries to access Recruiter 2's campaign dashboard
    bad_campaign_resp = client.get(f"/api/v1/dashboard?campaign_id={job_id2}", headers=headers1)
    assert bad_campaign_resp.status_code == 404
    
    # Recruiter 1 tries to access non-existent campaign
    non_existent_resp = client.get("/api/v1/dashboard?campaign_id=99999", headers=headers1)
    assert non_existent_resp.status_code == 404
    
    # 6. Populate database with candidates for Campaign 1 (Recruiter 1)
    db = SessionLocal()
    try:
        # Candidate 1: Shortlisted, high score, VIT, 2 years exp
        c1 = Candidate(
            campaign_id=job_id1,
            full_name="Alex Mercer",
            email="alex@mercer.com",
            phone="12345",
            skills=["Python", "FastAPI", "Docker"],
            education=[{"school": "VIT", "degree": "B.Tech", "cgpa": 8.5}],
            experience=[{"company": "A", "role": "Dev", "years": 2.0}],
            score=95.0,
            status="Shortlisted",
            embedding_status="COMPLETED"
        )
        # Candidate 2: Pending, lower score, IIT Delhi, 6 years exp
        c2 = Candidate(
            campaign_id=job_id1,
            full_name="Bob Builder",
            email="bob@builder.com",
            phone="54321",
            skills=["Python", "Docker"],
            education=[{"school": "IIT Delhi", "degree": "M.Tech", "cgpa": 9.2}],
            experience=[{"company": "B", "role": "Senior Dev", "years": 6.0}],
            score=75.0,
            status="Pending",
            embedding_status="COMPLETED"
        )
        db.add(c1)
        db.add(c2)
        db.commit()
    finally:
        db.close()
        
    # 7. Test Dashboard endpoint with data
    dashboard_resp = client.get("/api/v1/dashboard", headers=headers1)
    assert dashboard_resp.status_code == 200
    data = dashboard_resp.json()
    
    # Verify Funnel
    assert data["funnel"]["total"] == 2
    assert data["funnel"]["shortlisted"] == 1
    assert data["funnel"]["pending"] == 1
    
    # Verify Skills (Python is in both, FastAPI/Docker)
    skills = {s["skill"]: s["count"] for s in data["skills"]}
    assert skills["Python"] == 2
    assert skills["Docker"] == 2
    assert skills["FastAPI"] == 1
    
    # Verify CGPA
    assert data["cgpa"]["average"] == 8.85 # (8.5 + 9.2) / 2
    
    # Verify Colleges
    colleges = {col["college"]: col["count"] for col in data["colleges"]}
    assert colleges["VIT"] == 1
    assert colleges["IIT Delhi"] == 1
    
    # Verify Experience Distribution
    assert data["experience"]["1-3"] == 1  # Alex: 2.0
    assert data["experience"]["5-10"] == 1 # Bob: 6.0
    assert data["experience"]["0-1"] == 0
    
    # Verify Campaigns summary
    assert len(data["campaigns"]) == 1
    camp = data["campaigns"][0]
    assert camp["campaign"] == "Software Engineer"
    assert camp["candidates"] == 2
    assert camp["shortlisted"] == 1
    assert camp["pending"] == 1
    assert camp["average_score"] == 85.0 # (95 + 75) / 2
    
    # Verify Resume Processing Status
    assert data["resume_status"]["completed"] == 2
    assert data["resume_status"]["pending"] == 0
    
    # Verify Activity feed contains expected entries
    assert len(data["activity"]) > 0
    assert any("uploaded resume" in act for act in data["activity"])
    assert any("parsing completed" in act.lower() for act in data["activity"])
    assert any("shortlisted" in act.lower() for act in data["activity"])
    
    # Verify Insights
    assert len(data["insights"]) > 0
    assert any("shortlisting rate" in ins for ins in data["insights"]) or any("recruitment pool" in ins for ins in data["insights"])

    # 8. Test individual metric endpoints
    # Funnel
    funnel_resp = client.get("/api/v1/dashboard/funnel", headers=headers1)
    assert funnel_resp.status_code == 200
    assert funnel_resp.json()["total"] == 2
    
    # Skills
    skills_resp = client.get("/api/v1/dashboard/skills?top_n=2", headers=headers1)
    assert skills_resp.status_code == 200
    assert len(skills_resp.json()) == 2
    
    # Colleges
    colleges_resp = client.get("/api/v1/dashboard/colleges", headers=headers1)
    assert colleges_resp.status_code == 200
    assert len(colleges_resp.json()) == 2
    
    # Experience
    exp_resp = client.get("/api/v1/dashboard/experience", headers=headers1)
    assert exp_resp.status_code == 200
    assert exp_resp.json()["1-3"] == 1
    
    # Campaigns
    camps_resp = client.get("/api/v1/dashboard/campaigns", headers=headers1)
    assert camps_resp.status_code == 200
    assert len(camps_resp.json()) == 1
    
    # Resume status
    status_resp = client.get("/api/v1/dashboard/resume-status", headers=headers1)
    assert status_resp.status_code == 200
    assert status_resp.json()["completed"] == 2
    
    # Activity
    act_resp = client.get("/api/v1/dashboard/activity", headers=headers1)
    assert act_resp.status_code == 200
    assert len(act_resp.json()) > 0
    
    # Insights
    ins_resp = client.get("/api/v1/dashboard/insights", headers=headers1)
    assert ins_resp.status_code == 200
    assert len(ins_resp.json()) > 0

    # 9. Test exports
    # CSV
    csv_resp = client.get(f"/api/v1/dashboard/export?campaign_id={job_id1}&format=csv", headers=headers1)
    assert csv_resp.status_code == 200
    assert csv_resp.headers["Content-Type"] == "text/csv; charset=utf-8"
    assert "attachment; filename=" in csv_resp.headers["Content-Disposition"]
    csv_text = csv_resp.text
    assert "Alex Mercer" in csv_text
    assert "Bob Builder" in csv_text
    assert "VIT (B.Tech)" in csv_text
    
    # JSON
    json_resp = client.get(f"/api/v1/dashboard/export?campaign_id={job_id1}&format=json", headers=headers1)
    assert json_resp.status_code == 200
    json_data = json_resp.json()
    assert len(json_data) == 2
    names = [c["full_name"] for c in json_data]
    assert "Alex Mercer" in names
    assert "Bob Builder" in names

    
    # Excel (XLSX)
    xlsx_resp = client.get(f"/api/v1/dashboard/export?campaign_id={job_id1}&format=xlsx", headers=headers1)
    assert xlsx_resp.status_code == 200
    assert xlsx_resp.headers["Content-Type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert "attachment; filename=" in xlsx_resp.headers["Content-Disposition"]
    assert len(xlsx_resp.content) > 0
    
    # Invalid format
    invalid_format_resp = client.get(f"/api/v1/dashboard/export?campaign_id={job_id1}&format=invalid", headers=headers1)
    assert invalid_format_resp.status_code == 400
    assert "Invalid export format" in invalid_format_resp.json()["detail"]
