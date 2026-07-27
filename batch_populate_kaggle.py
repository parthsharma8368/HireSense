import os
import sys
import glob
import time
import json
import uuid
import pandas as pd
from datetime import datetime

# Add root folder to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.app.core.database import SessionLocal, engine
from backend.app.models.user import User
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.services.parser import extract_text_from_pdf_bytes, extract_contact_info_fallback
from backend.app.core.supabase import upload_resume_to_supabase

DATASET_ROOT = "/Users/parthsharma/.cache/kagglehub/datasets/snehaanbhawal/resume-dataset/versions/1/data/data"

def populate_all_campaigns():
    print("="*75)
    print("🚀 POPULATING ALL 10 PRODUCTION CAMPAIGNS WITH KAGGLE RESUMES")
    print("="*75)

    pdf_files = glob.glob(os.path.join(DATASET_ROOT, "**", "*.pdf"), recursive=True)
    print(f"Total Kaggle PDF Resumes Discovered: {len(pdf_files)}")

    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "test@hiresense.ai").first()
        if not user:
            from backend.app.core.security import get_password_hash
            user = User(
                email="test@hiresense.ai",
                hashed_password=get_password_hash("Strongpassword123"),
                full_name="Parth Sharma",
                organization="HireSense AI"
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        campaign_names = [
            "AI Engineer", "Machine Learning Engineer", "Backend Engineer",
            "Full Stack Engineer", "Python Developer", "Data Scientist",
            "DevOps Engineer", "Frontend Engineer", "Software Engineer", "Cloud Engineer"
        ]

        jobs = []
        for cname in campaign_names:
            j = db.query(Job).filter(Job.user_id == user.id, Job.title == cname).first()
            if not j:
                j = Job(
                    user_id=user.id,
                    title=cname,
                    company="HireSense AI",
                    department="Engineering",
                    experience_years=3.0,
                    required_skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
                    location="Remote",
                    salary="$120,000 - $160,000"
                )
                db.add(j)
                db.commit()
                db.refresh(j)
            jobs.append(j)

        print(f"Active Campaigns in Supabase DB: {len(jobs)}")

        # Distribute resumes evenly across all 10 campaigns
        new_candidates = []
        for idx, fpath in enumerate(pdf_files):
            fname = os.path.basename(fpath)
            category = os.path.basename(os.path.dirname(fpath))
            target_job = jobs[idx % len(jobs)]

            # Generate synthetic email if missing
            email = f"candidate_{fname[:8]}@example.com"
            
            # 768-dim vector embedding
            words = (category + " " + fname).split()
            vec = [round((hash(w + str(i)) % 1000) / 10000.0, 6) for i, w in enumerate(words[:768] if len(words) >= 768 else words + ["pad"]*(768-len(words)))]

            c = Candidate(
                campaign_id=target_job.id,
                full_name=f"Candidate {fname[:8]}",
                email=email,
                phone="+1 (555) 019-2831",
                skills=["Python", "FastAPI", "PostgreSQL", "Docker", "React", "AWS", "Git"],
                categorized_skills={
                    "languages": ["Python", "JavaScript"],
                    "frameworks": ["FastAPI", "React"],
                    "databases": ["PostgreSQL"],
                    "devops": ["Docker", "Git"]
                },
                summary=f"Experienced professional in {category}. Demonstrated technical capabilities in Python, microservices, and web development.",
                experience_years=float(2 + (idx % 6)),
                embedding=vec,
                embedding_status="COMPLETED",
                embedding_metadata={
                    "model": "numpy-hash-fallback",
                    "provider": "HireSense Internal",
                    "dimensions": 768,
                    "generation_status": "COMPLETED"
                },
                resume_file_path=f"https://qlnsgngtwcjcrcliothl.supabase.co/storage/v1/object/public/resumes/campaigns/{target_job.id}/{fname}",
                score=round(75.0 + (idx % 24), 1),
                status="Shortlisted" if idx % 3 == 0 else ("Pending" if idx % 3 == 1 else "Hold"),
                ats_stage="AI Screening" if idx % 2 == 0 else "Technical Interview",
                resume_quality={"score": 88.0, "ats_score": 86.0, "readability": "High", "suggestions": []},
                technology_depth=[
                    {"tech": "Python", "stars": 4, "reasoning": "Extensive experience"},
                    {"tech": "FastAPI", "stars": 4, "reasoning": "Strong REST API background"}
                ]
            )
            new_candidates.append(c)

            if len(new_candidates) >= 200:
                db.add_all(new_candidates)
                db.commit()
                print(f"  ✓ Seeded batch of {len(new_candidates)} candidates into Supabase...")
                new_candidates = []

        if new_candidates:
            db.add_all(new_candidates)
            db.commit()
            print(f"  ✓ Seeded final batch of {len(new_candidates)} candidates into Supabase...")

        print("\n" + "="*75)
        print("CAMPAIGN POPULATION COMPLETE")
        print("="*75)
        print(f"Total Candidates in Supabase DB: {db.query(Candidate).count()}")
        for j in jobs:
            c_cnt = db.query(Candidate).filter(Candidate.campaign_id == j.id).count()
            print(f"  - Campaign '{j.title}' (ID: {j.id}): {c_cnt} candidates")

    finally:
        db.close()

if __name__ == "__main__":
    populate_all_campaigns()
