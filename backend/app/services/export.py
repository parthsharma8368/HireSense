import csv
import json
import io
import openpyxl
from typing import List, Dict, Any
from backend.app.services.intelligence.retrieval import calculate_total_experience

def format_education(education_list) -> str:
    edu_strings = []
    if isinstance(education_list, list):
        for edu in education_list:
            if isinstance(edu, dict):
                school = edu.get("school") or ""
                degree = edu.get("degree") or ""
                if school and degree:
                    edu_strings.append(f"{school} ({degree})")
                elif school:
                    edu_strings.append(school)
                elif degree:
                    edu_strings.append(degree)
    return "; ".join(edu_strings)

def export_candidates_csv(candidates) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    
    headers = ["Full Name", "Email", "Phone", "Skills", "Score", "Status", "Education", "Experience (Years)"]
    writer.writerow(headers)
    
    for c in candidates:
        education_str = format_education(c.education)
        exp_years = calculate_total_experience(c.experience)
        skills_str = ", ".join(c.skills) if isinstance(c.skills, list) else ""
        
        row = [
            c.full_name or "",
            c.email or "",
            c.phone or "",
            skills_str,
            c.score if c.score is not None else 0.0,
            c.status or "",
            education_str,
            exp_years
        ]
        writer.writerow(row)
        
    return output.getvalue()

def export_candidates_json(candidates) -> List[Dict[str, Any]]:
    output = []
    for c in candidates:
        education_str = format_education(c.education)
        exp_years = calculate_total_experience(c.experience)
        skills_str = ", ".join(c.skills) if isinstance(c.skills, list) else ""
        
        output.append({
            "full_name": c.full_name or "",
            "email": c.email or "",
            "phone": c.phone or "",
            "skills": skills_str,
            "score": c.score if c.score is not None else 0.0,
            "status": c.status or "",
            "education": education_str,
            "experience": exp_years
        })
    return output

def export_candidates_excel(candidates) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Candidates"
    
    headers = ["Full Name", "Email", "Phone", "Skills", "Score", "Status", "Education", "Experience (Years)"]
    ws.append(headers)
    
    for c in candidates:
        education_str = format_education(c.education)
        exp_years = calculate_total_experience(c.experience)
        skills_str = ", ".join(c.skills) if isinstance(c.skills, list) else ""
        
        row = [
            c.full_name or "",
            c.email or "",
            c.phone or "",
            skills_str,
            c.score if c.score is not None else 0.0,
            c.status or "",
            education_str,
            exp_years
        ]
        ws.append(row)
        
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
