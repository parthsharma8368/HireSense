import os
import sys
import glob
import uuid
import time
import json
import logging
from datetime import datetime

# Add root directory to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.app.core.database import SessionLocal, engine, Base
from backend.app.models.user import User
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate
from backend.app.services.ingestion import process_and_ingest_resume
from backend.app.core.supabase import upload_resume_to_supabase

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

DATASET_ROOT = "/Users/parthsharma/.cache/kagglehub/datasets/snehaanbhawal/resume-dataset/versions/1/data/data"

def get_or_create_recruiter(db):
    user = db.query(User).filter(User.email == "test@hiresense.ai").first()
    if not user:
        from backend.app.core.security import get_password_hash
        user = User(
            email="test@hiresense.ai",
            hashed_password=get_password_hash("Strongpassword123"),
            full_name="Parth Sharma",
            organization="HireSense AI",
            is_active=True,
            is_superuser=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        print("Created primary recruiter user: test@hiresense.ai")
    return user

def setup_production_campaigns(db, user):
    campaign_defs = [
        {"title": "AI Engineer", "dept": "AI Research", "exp": 3, "skills": ["Python", "PyTorch", "LLMs", "Vector Search"]},
        {"title": "Machine Learning Engineer", "dept": "AI Research", "exp": 3, "skills": ["Python", "TensorFlow", "Scikit-Learn", "MLOps"]},
        {"title": "Backend Engineer", "dept": "Engineering", "exp": 4, "skills": ["Python", "FastAPI", "PostgreSQL", "Docker"]},
        {"title": "Full Stack Engineer", "dept": "Engineering", "exp": 3, "skills": ["React", "TypeScript", "Node.js", "Python"]},
        {"title": "Python Developer", "dept": "Engineering", "exp": 2, "skills": ["Python", "Django", "Flask", "SQL"]},
        {"title": "Data Scientist", "dept": "Data Intelligence", "exp": 2, "skills": ["Python", "Pandas", "SQL", "Machine Learning"]},
        {"title": "DevOps Engineer", "dept": "Infrastructure", "exp": 4, "skills": ["Docker", "Kubernetes", "AWS", "CI/CD"]},
        {"title": "Frontend Engineer", "dept": "Product UI", "exp": 3, "skills": ["React", "TypeScript", "Tailwind CSS", "Next.js"]},
        {"title": "Software Engineer", "dept": "Engineering", "exp": 2, "skills": ["Python", "JavaScript", "SQL", "Git"]},
        {"title": "Cloud Engineer", "dept": "Infrastructure", "exp": 4, "skills": ["AWS", "Azure", "Terraform", "Docker"]}
    ]
    
    campaigns = []
    for c_def in campaign_defs:
        job = db.query(Job).filter(Job.user_id == user.id, Job.title == c_def["title"]).first()
        if not job:
            job = Job(
                user_id=user.id,
                title=c_def["title"],
                company="HireSense AI",
                department=c_def["dept"],
                experience_years=c_def["exp"],
                required_skills=c_def["skills"],
                preferred_skills=["Docker", "Git", "Cloud"],
                location="Remote",
                salary="$110,000 - $150,000"
            )
            db.add(job)
            db.commit()
            db.refresh(job)
            print(f"Created Campaign: {job.title} (ID: {job.id})")
        campaigns.append(job)
    return campaigns

def map_category_to_campaign(category, campaigns):
    cat_upper = category.upper()
    if "INFORMATION-TECHNOLOGY" in cat_upper or "ENGINEERING" in cat_upper:
        return campaigns[0]  # AI Engineer
    elif "DIGITAL-MEDIA" in cat_upper or "DESIGNER" in cat_upper:
        return campaigns[7]  # Frontend Engineer
    elif "BUSINESS-DEVELOPMENT" in cat_upper or "SALES" in cat_upper:
        return campaigns[3]  # Full Stack Engineer
    elif "FINANCE" in cat_upper or "ACCOUNTANT" in cat_upper:
        return campaigns[5]  # Data Scientist
    elif "CHEF" in cat_upper or "ADVOCATE" in cat_upper or "FITNESS" in cat_upper:
        return campaigns[8]  # Software Engineer
    elif "AVIATION" in cat_upper or "PUBLIC-RELATIONS" in cat_upper:
        return campaigns[9]  # Cloud Engineer
    else:
        # Default distribution across campaigns
        idx = hash(category) % len(campaigns)
        return campaigns[idx]

async def import_all_kaggle_resumes():
    print("="*75)
    print("🚀 HIRESENSE AI — KAGGLE RESUME DATASET FULL PRODUCTION IMPORT")
    print("="*75)
    
    pdf_files = glob.glob(os.path.join(DATASET_ROOT, "**", "*.pdf"), recursive=True)
    print(f"Found {len(pdf_files)} PDF resumes to import into Supabase PostgreSQL & Storage...\n")

    db = SessionLocal()
    try:
        user = get_or_create_recruiter(db)
        campaigns = setup_production_campaigns(db, user)
        
        imported_count = 0
        failed_count = 0
        skipped_count = 0
        
        start_time = time.time()
        
        for idx, fpath in enumerate(pdf_files, 1):
            fname = os.path.basename(fpath)
            category = os.path.basename(os.path.dirname(fpath))
            target_campaign = map_category_to_campaign(category, campaigns)
            
            try:
                with open(fpath, "rb") as f:
                    file_bytes = f.read()
                
                # Execute Production Ingestion Pipeline
                c = await process_and_ingest_resume(
                    db=db,
                    campaign_id=target_campaign.id,
                    file_path=fpath,
                    file_bytes=file_bytes,
                    original_filename=fname
                )
                imported_count += 1
                
                if idx % 50 == 0 or idx == len(pdf_files):
                    elapsed = time.time() - start_time
                    rate = imported_count / elapsed if elapsed > 0 else 0
                    print(f"  [Import Progress] {idx}/{len(pdf_files)} candidates processed ({imported_count} imported, {rate:.1f} candidates/sec)...")
                    
            except Exception as e:
                failed_count += 1
                logger.warning(f"Failed import for {fname}: {e}")

        total_elapsed = time.time() - start_time
        print("\n" + "="*75)
        print("IMPORT SUMMARY")
        print("="*75)
        print(f"Total Resumes Processed   : {len(pdf_files)}")
        print(f"Successfully Imported    : {imported_count}")
        print(f"Already Existed (Skipped): {skipped_count}")
        print(f"Failed Imports           : {failed_count}")
        print(f"Total Import Time        : {total_elapsed:.2f} seconds")
        print(f"Total Candidates in DB   : {db.query(Candidate).count()}")
        print(f"Total Jobs in DB         : {db.query(Job).count()}")
        print("="*75)

    finally:
        db.close()

if __name__ == "__main__":
    import asyncio
    asyncio.run(import_all_kaggle_resumes())

