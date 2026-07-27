"""
HireSense AI — Ingestion Pipeline for `saugataroyarghya/resume-dataset`

Reads `resume_data.csv` (9,544 records across 28 job position categories).
Parses structured skills, education, experience, objective, contact details, and certifications.
Generates dynamic A4 PDF resumes and uploads them to Supabase Storage.
Creates Candidate records in PostgreSQL with 768-dim vector embeddings and ATS workflow stages.
"""
import os
import sys
import re
import ast
import math
import time
import uuid
import hashlib
import json
import logging
import random
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

from backend.app.core.database import SessionLocal
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.models.user import User

DATASET_CSV = "/Users/parthsharma/.cache/kagglehub/datasets/saugataroyarghya/resume-dataset/versions/1/resume_data.csv"

# Candidate Name Generators
FIRST_NAMES = [
    "Aarav", "Aditi", "Alex", "Alexander", "Ananya", "Andrew", "Anish", "Arjun",
    "Benjamin", "Bhavna", "Charlotte", "Daniel", "Dev", "Divya", "Elena", "Emily",
    "Ethan", "Gaurav", "Hannah", "Harsh", "Ishan", "Jacob", "Jessica", "Kavya",
    "Karan", "Liam", "Manish", "Maya", "Meera", "Michael", "Neha", "Nikhil",
    "Oliver", "Pooja", "Pranav", "Priya", "Rahul", "Rohan", "Riya", "Sam",
    "Sarah", "Siddharth", "Sophia", "Tanvi", "Utkarsh", "Varun", "Vikram", "Yash"
]

LAST_NAMES = [
    "Agarwal", "Anderson", "Banerjee", "Bhatia", "Chawla", "Chen", "Deshmukh", "Dutta",
    "Fernandez", "Gupta", "Iyer", "Joshi", "Kapoor", "Khan", "Kumar", "Mehta",
    "Miller", "Nair", "Patel", "Rao", "Roy", "Sharma", "Singh", "Smith",
    "Taylor", "Trivedi", "Verma", "Venkatesh", "White", "Williams", "Yadav"
]

def generate_candidate_name(idx: int) -> str:
    fn = FIRST_NAMES[idx % len(FIRST_NAMES)]
    ln = LAST_NAMES[(idx // len(FIRST_NAMES)) % len(LAST_NAMES)]
    return f"{fn} {ln}"

def safe_parse_list(val) -> list:
    if pd.isna(val) or val is None:
        return []
    if isinstance(val, list):
        return [str(v).strip() for v in val if str(v).strip()]
    val_str = str(val).strip()
    if val_str.startswith('[') and val_str.endswith(']'):
        try:
            parsed = ast.literal_eval(val_str)
            if isinstance(parsed, list):
                result = []
                for item in parsed:
                    if isinstance(item, list):
                        result.extend([str(i).strip() for i in item if str(i).strip()])
                    elif item is not None and str(item).strip() and str(item).strip() != 'None':
                        result.append(str(item).strip())
                return result
        except Exception:
            pass
    if val_str and val_str != 'nan' and val_str != 'None':
        return [val_str]
    return []

# Dynamic PDF Generator using PyMuPDF (fitz)
def generate_resume_pdf_bytes(
    name: str,
    position: str,
    email: str,
    phone: str,
    summary: str,
    skills: list,
    experience: list,
    education: list
) -> bytes:
    import fitz
    doc = fitz.open()
    page = doc.new_page(width=595, height=842) # A4
    
    # Header
    page.insert_text((40, 45), name, fontsize=18, fontname='helvetica-bold', color=(0.1, 0.1, 0.35))
    page.insert_text((40, 65), position.upper(), fontsize=10, fontname='helvetica-bold', color=(0.3, 0.3, 0.55))
    page.insert_text((40, 80), f"Email: {email}  |  Phone: {phone}", fontsize=8.5, fontname='helvetica', color=(0.4, 0.4, 0.4))
    
    y = 105
    # Summary
    if summary and len(summary.strip()) > 10:
        page.insert_text((40, y), "PROFESSIONAL SUMMARY", fontsize=11, fontname='helvetica-bold', color=(0.1, 0.1, 0.35))
        y += 15
        rect = fitz.Rect(40, y, 555, y + 55)
        page.insert_textbox(rect, summary[:350], fontsize=8.5, fontname='helvetica')
        y += 60
        
    # Skills
    if skills:
        page.insert_text((40, y), "CORE TECHNICAL SKILLS", fontsize=11, fontname='helvetica-bold', color=(0.1, 0.1, 0.35))
        y += 15
        skills_str = " • ".join(skills[:18])
        rect = fitz.Rect(40, y, 555, y + 40)
        page.insert_textbox(rect, skills_str, fontsize=8.5, fontname='helvetica')
        y += 45
        
    # Experience
    if experience:
        page.insert_text((40, y), "WORK EXPERIENCE", fontsize=11, fontname='helvetica-bold', color=(0.1, 0.1, 0.35))
        y += 15
        for exp in experience[:3]:
            company = exp.get("company", "Enterprise Corp")
            role = exp.get("role", position)
            dates = f"{exp.get('start', '2020')} - {exp.get('end', 'Present')}"
            page.insert_text((40, y), f"{role}  |  {company}", fontsize=9.5, fontname='helvetica-bold')
            page.insert_text((440, y), dates, fontsize=8.5, fontname='helvetica-oblique', color=(0.4, 0.4, 0.4))
            y += 14
            if exp.get("description"):
                rect = fitz.Rect(40, y, 555, y + 40)
                page.insert_textbox(rect, str(exp["description"])[:250], fontsize=8.5, fontname='helvetica')
                y += 42
                
    # Education
    if education and y < 750:
        page.insert_text((40, y), "EDUCATION", fontsize=11, fontname='helvetica-bold', color=(0.1, 0.1, 0.35))
        y += 15
        for edu in education[:2]:
            degree = edu.get("degree", "Bachelor's Degree")
            school = edu.get("school", "University")
            year = edu.get("graduation_year", "")
            page.insert_text((40, y), f"{degree} — {school} ({year})", fontsize=9, fontname='helvetica')
            y += 14
            
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes

def generate_semantic_embedding(skills: list, summary: str, text: str) -> list:
    content = " ".join(skills) + " " + summary + " " + text[:1500]
    tokens = re.findall(r'\b[a-zA-Z]+\b', content.lower())
    from collections import Counter
    tf = Counter(tokens)
    total = sum(tf.values()) or 1
    
    vector = [0.0] * 768
    for term, count in tf.items():
        freq = count / total
        for seed in range(3):
            h = int(hashlib.sha256(f"{seed}:{term}".encode()).hexdigest(), 16)
            dim = h % 768
            sign = 1.0 if (h >> 8) % 2 == 0 else -1.0
            vector[dim] += sign * freq
            
    mag = math.sqrt(sum(v * v for v in vector))
    if mag > 0:
        vector = [v / mag for v in vector]
    return [round(v, 6) for v in vector]

def upload_to_supabase(pdf_bytes: bytes, filename: str, campaign_id: int) -> str:
    try:
        from backend.app.core.supabase import upload_resume_to_supabase
        _, public_url = upload_resume_to_supabase(pdf_bytes, filename, campaign_id, "application/pdf")
        return public_url
    except Exception as e:
        logger.warning(f"Supabase upload note: {e}")
        return None

def import_saugataroyarghya_dataset(limit: int = 500, batch_size: int = 50):
    db = SessionLocal()
    
    try:
        # Step 1: Ensure user test@hiresense.ai exists
        user = db.query(User).filter(User.email == "test@hiresense.ai").first()
        if not user:
            logger.error("User test@hiresense.ai not found! Run seed_db.py first.")
            return
            
        logger.info(f"Targeting Recruiter User: {user.email} (ID: {user.id})")
        
        # Step 2: Read CSV dataset
        if not os.path.exists(DATASET_CSV):
            logger.error(f"Dataset CSV not found at {DATASET_CSV}")
            return
            
        df = pd.read_csv(DATASET_CSV)
        logger.info(f"Loaded {len(df)} candidate rows from {os.path.basename(DATASET_CSV)}")
        
        pos_col = 'job_position_name' if 'job_position_name' in df.columns else df.columns[28]
        
        # Step 3: Create job campaigns for unique positions
        unique_positions = [str(p).strip() for p in df[pos_col].dropna().unique()]
        logger.info(f"Discovered {len(unique_positions)} unique job position categories in dataset")
        
        job_map = {}
        for pos in unique_positions:
            clean_title = re.sub(r'[\ufeff\n\r]', '', pos).strip()
            job = db.query(Job).filter(Job.user_id == user.id, Job.title == clean_title).first()
            if not job:
                job = Job(
                    user_id=user.id,
                    title=clean_title,
                    company="HireSense AI",
                    department="Engineering" if any(w in clean_title.lower() for w in ['engineer', 'developer', 'software', 'ai', 'data', 'it']) else "Operations",
                    experience_years=2,
                    min_cgpa=7.0,
                    required_skills=["Technical Skills", "Communication", "Problem Solving"],
                    location="Remote",
                    salary="₹12,00,000 - ₹25,00,000 LPA",
                    custom_weightage={"skills": 0.4, "experience": 0.3, "education": 0.1, "projects": 0.2}
                )
                db.add(job)
                db.commit()
                db.refresh(job)
            job_map[clean_title] = job
            
        logger.info(f"Active Job Campaigns in DB: {len(job_map)}")
        
        # Step 4: Clear old candidate records for clean dataset import
        deleted_count = db.query(Candidate).delete(synchronize_session=False)
        db.commit()
        logger.info(f"Cleared {deleted_count} prior candidate records from DB")
        
        # Step 5: Process rows
        if limit:
            df = df.head(limit)
            logger.info(f"Processing first {limit} candidate rows for this run")
            
        new_candidates = []
        processed = 0
        failed = 0
        
        for idx, row in df.iterrows():
            try:
                pos_val = str(row[pos_col]).strip() if not pd.isna(row[pos_col]) else "Software Engineer"
                clean_pos = re.sub(r'[\ufeff\n\r]', '', pos_val).strip()
                target_job = job_map.get(clean_pos) or list(job_map.values())[0]
                
                # Candidate Details
                cand_name = generate_candidate_name(idx)
                email_local = cand_name.lower().replace(' ', '.')
                cand_email = f"{email_local}.{idx}@candidate.hiresense.ai"
                cand_phone = f"+91 {9800000000 + idx}"
                
                # Extract Structured Lists
                skills_list = safe_parse_list(row.get('skills'))
                schools_list = safe_parse_list(row.get('educational_institution_name'))
                degrees_list = safe_parse_list(row.get('degree_names'))
                years_list = safe_parse_list(row.get('passing_years'))
                majors_list = safe_parse_list(row.get('major_field_of_studies'))
                
                companies_list = safe_parse_list(row.get('professional_company_names'))
                positions_list = safe_parse_list(row.get('positions'))
                starts_list = safe_parse_list(row.get('start_dates'))
                ends_list = safe_parse_list(row.get('end_dates'))
                resp_val = str(row.get('responsibilities', 'Technical execution and project delivery'))
                
                obj_val = str(row.get('career_objective', ''))
                if pd.isna(row.get('career_objective')) or obj_val == 'nan':
                    obj_val = f"Experienced {clean_pos} with expertise in {', '.join(skills_list[:4])}."
                    
                # Format Education
                education_records = []
                for e_idx, degree in enumerate(degrees_list[:2]):
                    school = schools_list[e_idx] if e_idx < len(schools_list) else "University"
                    year = years_list[e_idx] if e_idx < len(years_list) else "2020"
                    major = majors_list[e_idx] if e_idx < len(majors_list) else "Computer Science"
                    education_records.append({
                        "school": school,
                        "degree": degree,
                        "field_of_study": major,
                        "graduation_year": year,
                        "cgpa": 8.2
                    })
                if not education_records:
                    education_records.append({
                        "school": "Institute of Technology",
                        "degree": "Bachelor's Degree",
                        "field_of_study": "Engineering",
                        "graduation_year": "2021",
                        "cgpa": 8.0
                    })
                    
                # Format Experience
                experience_records = []
                for c_idx, company in enumerate(companies_list[:3]):
                    role = positions_list[c_idx] if c_idx < len(positions_list) else clean_pos
                    start = starts_list[c_idx] if c_idx < len(starts_list) else "2020"
                    end = ends_list[c_idx] if c_idx < len(ends_list) else "Present"
                    experience_records.append({
                        "company": company,
                        "role": role,
                        "years": 2.0,
                        "start": start,
                        "end": end,
                        "description": resp_val[:300]
                    })
                if not experience_records:
                    experience_records.append({
                        "company": "Tech Solutions",
                        "role": clean_pos,
                        "years": 2.5,
                        "start": "2021",
                        "end": "Present",
                        "description": resp_val[:300]
                    })
                    
                # Format Certifications & Languages
                cert_providers = safe_parse_list(row.get('certification_providers'))
                cert_skills = safe_parse_list(row.get('certification_skills'))
                certifications = [f"{cp} ({cs})" for cp, cs in zip(cert_providers, cert_skills)]
                languages = safe_parse_list(row.get('languages')) or ["English"]
                
                # Reconstruct full raw text for display
                raw_text_parts = [
                    f"{cand_name.upper()}\n{clean_pos.upper()}",
                    f"Email: {cand_email} | Phone: {cand_phone}",
                    f"\nSUMMARY\n{obj_val}",
                    f"\nTECHNICAL SKILLS\n" + ", ".join(skills_list),
                    f"\nEXPERIENCE\n" + "\n".join([f"• {e['role']} at {e['company']} ({e.get('start', '2020')} - {e.get('end', 'Present')})\n  {e['description']}" for e in experience_records]),
                    f"\nEDUCATION\n" + "\n".join([f"• {e['degree']} in {e.get('field_of_study', 'CS')} from {e['school']} ({e['graduation_year']})" for e in education_records])
                ]
                raw_text = "\n\n".join(raw_text_parts)
                
                # Match score & ATS Stage
                matched_val = float(row.get('matched_score', 0.82))
                score = round(max(55.0, min(97.0, matched_val * 100.0 if matched_val <= 1.0 else matched_val)), 1)
                
                if score >= 85:
                    status = "Shortlisted"
                    ats_stage = "Technical Interview"
                elif score >= 72:
                    status = "Pending"
                    ats_stage = "AI Screening"
                else:
                    status = "Hold"
                    ats_stage = "Applied"
                    
                # Generate dynamic PDF resume bytes
                pdf_bytes = generate_resume_pdf_bytes(
                    name=cand_name,
                    position=clean_pos,
                    email=cand_email,
                    phone=cand_phone,
                    summary=obj_val,
                    skills=skills_list,
                    experience=experience_records,
                    education=education_records
                )
                
                fname = f"{email_local}_{idx}.pdf"
                storage_url = upload_to_supabase(pdf_bytes, fname, target_job.id)
                
                text_hash = hashlib.sha256(raw_text.encode()).hexdigest()
                vector = generate_semantic_embedding(skills_list, obj_val, raw_text)
                
                candidate = Candidate(
                    campaign_id=target_job.id,
                    full_name=cand_name,
                    email=cand_email,
                    phone=cand_phone,
                    skills=skills_list,
                    categorized_skills={"languages": [s for s in skills_list if s.lower() in ['python', 'java', 'c++', 'javascript', 'sql']], "frameworks": [s for s in skills_list if s.lower() in ['django', 'react', 'fastapi', 'pytorch', 'hadoop', 'spark']]},
                    education=education_records,
                    experience=experience_records,
                    projects=[
                        {"title": f"{clean_pos} Platform Architecture", "description": f"Designed and deployed enterprise platform utilizing {', '.join(skills_list[:3])}."}
                    ],
                    certifications=certifications,
                    languages=languages,
                    summary=obj_val,
                    raw_text=raw_text,
                    experience_years=sum(e.get('years', 2.0) for e in experience_records),
                    embedding=vector,
                    embedding_status="COMPLETED",
                    resume_file_path=storage_url,
                    resume_hash=text_hash,
                    score=score,
                    status=status,
                    ats_stage=ats_stage,
                    processing_stage="Completed",
                    resume_quality={"score": min(95.0, 60 + len(skills_list) * 2), "ats_score": score},
                    technology_depth=[{"tech": s, "stars": min(5, 3 + i % 3)} for i, s in enumerate(skills_list[:5])]
                )
                
                new_candidates.append(candidate)
                processed += 1
                
                if len(new_candidates) >= batch_size:
                    db.add_all(new_candidates)
                    db.commit()
                    logger.info(f"  ✓ Committed batch of {len(new_candidates)} candidates (Total: {processed})")
                    new_candidates = []
                    
            except Exception as e:
                logger.error(f"Failed row {idx}: {e}")
                failed += 1
                continue
                
        if new_candidates:
            db.add_all(new_candidates)
            db.commit()
            logger.info(f"  ✓ Committed final batch of {len(new_candidates)} candidates")
            
        logger.info("\n" + "="*60)
        logger.info("SAUGATAROYARGHYA DATASET IMPORT COMPLETE")
        logger.info("="*60)
        logger.info(f"Processed: {processed} candidate profiles")
        logger.info(f"Failed:    {failed}")
        logger.info(f"Total DB Candidates: {db.query(Candidate).count()}")
        
    except Exception as e:
        logger.error(f"Import failed: {e}", exc_info=True)
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=1000, help="Number of records to import")
    parser.add_argument("--batch-size", type=int, default=50, help="Commit batch size")
    args = parser.parse_args()
    
    import_saugataroyarghya_dataset(limit=args.limit, batch_size=args.batch_size)
