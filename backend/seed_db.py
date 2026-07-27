import sys
import os

# Add root directory to sys.path
sys.path.append("/Users/parthsharma/Desktop/DSA/HireSense AI")

from backend.app.core.database import Base, engine, SessionLocal
from backend.app.core.security import get_password_hash
from backend.app.models.user import User
from backend.app.models.job import Job
from backend.app.models.candidate import Candidate

def init_and_seed():
    print("Initializing database tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Check if test user exists
        user = db.query(User).filter(User.email == "test@hiresense.ai").first()
        if not user:
            print("Creating default test recruiter user (test@hiresense.ai)...")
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
            print("User created successfully!")
        else:
            print("Test recruiter user already exists.")

        # Ensure all 11 standard job campaigns exist for recruiter user
        standard_jobs = [
            ("Senior Backend Developer", ["Python", "FastAPI", "PostgreSQL"], 3),
            ("AI Engineer", ["Python", "PyTorch", "LLMs", "Vector Search"], 2),
            ("Backend Engineer", ["Python", "FastAPI", "PostgreSQL", "Docker"], 2),
            ("Full Stack Engineer", ["React", "TypeScript", "Node.js", "Python"], 3),
            ("DevOps Engineer", ["Docker", "Kubernetes", "AWS", "CI/CD"], 3),
            ("Machine Learning Engineer", ["Python", "TensorFlow", "Scikit-Learn", "MLOps"], 3),
            ("Data Scientist", ["Python", "Pandas", "SQL", "Machine Learning"], 2),
            ("Python Developer", ["Python", "Django", "Flask", "SQL"], 2),
            ("Frontend Engineer", ["React", "TypeScript", "Tailwind CSS", "Next.js"], 2),
            ("Software Engineer", ["Python", "JavaScript", "SQL", "Git"], 1),
            ("Cloud Engineer", ["AWS", "Azure", "Terraform", "Docker"], 3),
        ]

        existing_titles = {j.title for j in db.query(Job).filter(Job.user_id == user.id).all()}
        added_count = 0
        for title, skills, exp in standard_jobs:
            if title not in existing_titles:
                job_obj = Job(
                    user_id=user.id,
                    title=title,
                    company="HireSense AI",
                    department="Engineering",
                    experience_years=exp,
                    min_cgpa=7.0,
                    required_skills=skills,
                    preferred_skills=["Git", "Docker", "REST API"],
                    location="Remote",
                    salary="₹15,00,000 - ₹30,00,000 LPA",
                    custom_weightage={"skills": 0.4, "experience": 0.3, "education": 0.1, "projects": 0.2}
                )
                db.add(job_obj)
                added_count += 1

        if added_count > 0:
            db.commit()
            print(f"Created {added_count} job campaigns for {user.email}.")
        else:
            print("Job campaigns already exist.")


        # Check if sample candidates exist
        first_job = db.query(Job).filter(Job.user_id == user.id).first()
        if db.query(Candidate).count() == 0 and first_job:

            print("Adding sample candidates...")
            c1 = Candidate(
                campaign_id=first_job.id,

                full_name="Arjun Patel",
                email="arjun.patel@example.com",
                phone="+91 98765 12345",
                skills=["Python", "FastAPI", "PostgreSQL", "Docker", "Git"],
                score=94.5,
                status="Shortlisted",
                summary="Experienced Backend Developer specialized in building microservices and REST APIs."
            )
            c2 = Candidate(
                campaign_id=first_job.id,
                full_name="Priya Singh",
                email="priya.singh@example.com",
                phone="+91 98765 67890",
                skills=["Python", "Django", "PostgreSQL", "AWS"],
                score=87.0,
                status="Shortlisted",
                summary="Full Stack and Backend Engineer with 4 years of experience."
            )
            c3 = Candidate(
                campaign_id=first_job.id,
                full_name="Rahul Verma",
                email="rahul.verma@example.com",

                phone="+91 98765 43210",
                skills=["React", "Node.js", "MongoDB"],
                score=68.5,
                status="Hold",
                summary="Frontend specialist with basic Python knowledge."
            )
            db.add_all([c1, c2, c3])
            db.commit()
            print("Sample candidates created successfully!")
        else:
            print("Candidates already exist in database.")
    finally:
        db.close()

if __name__ == "__main__":
    init_and_seed()

