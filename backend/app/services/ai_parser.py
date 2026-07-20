import re
import httpx
import json
import logging
from typing import Dict, Any, Optional
from backend.app.core.config import settings
from backend.app.services.parser import extract_contact_info_fallback

logger = logging.getLogger(__name__)

async def parse_resume_text_with_gemini(raw_text: str) -> Dict[str, Any]:
    """
    Main entry point for parsing unstructured resume text.
    Checks for GROQ_API_KEY first, then GEMINI_API_KEY, falling back to regex.
    """
    if settings.GROQ_API_KEY:
        logger.info("Using Groq API parser...")
        return await parse_resume_text_with_groq(raw_text)
    return await parse_resume_text_with_gemini_direct(raw_text)

async def parse_resume_text_with_groq(raw_text: str) -> Dict[str, Any]:
    """
    Calls the Groq API (OpenAI-compatible) to parse unstructured resume text into structured JSON.
    """
    url = "https://api.groq.com/openai/v1/chat/completions"
    
    system_instruction = (
        "You are an expert AI resume parsing agent. Your task is to analyze the resume text provided "
        "and return a structured JSON response matching the following schema. "
        "Respond ONLY with a valid JSON object. Do not include markdown code block characters like ```json. "
        "JSON Schema:\n"
        "{\n"
        '  "full_name": "string (Candidate name)",\n'
        '  "email": "string",\n'
        '  "phone": "string",\n'
        '  "linkedin": "string (LinkedIn profile URL or null)",\n'
        '  "github": "string (GitHub profile URL or null)",\n'
        '  "education": [{"school": "string", "degree": "string", "field_of_study": "string", "cgpa": "string"}],\n'
        '  "experience": [{"company": "string", "role": "string", "years": "number (years of experience as a float, e.g. 2.5)", "description": "string"}],\n'
        '  "projects": [{"title": "string", "description": "string", "link": "string"}],\n'
        '  "skills": ["string"],\n'
        '  "certifications": ["string"],\n'
        '  "summary": "string (2-3 sentence recruiter profile overview)"\n'
        "}"
    )
    
    payload = {
        "model": settings.GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": f"Here is the resume text to parse:\n\n{raw_text}"}
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.1
    }
    
    headers = {
        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            if response.status_code != 200:
                logger.error(f"Groq API returned status code {response.status_code}: {response.text}")
                if settings.GEMINI_API_KEY:
                    logger.info("Groq failed. Trying Gemini API...")
                    return await parse_resume_text_with_gemini_direct(raw_text)
                return generate_fallback_structure(raw_text)
                
            res_json = response.json()
            content = res_json["choices"][0]["message"]["content"]
            parsed_data = json.loads(content)
            return parsed_data
            
    except Exception as e:
        logger.error(f"Error during Groq parsing call: {e}")
        if settings.GEMINI_API_KEY:
            logger.info("Groq failed with exception. Trying Gemini API...")
            return await parse_resume_text_with_gemini_direct(raw_text)
        return generate_fallback_structure(raw_text)

async def parse_resume_text_with_gemini_direct(raw_text: str) -> Dict[str, Any]:
    """
    Calls the Gemini API directly to parse unstructured resume text into structured JSON.
    """
    if not settings.GEMINI_API_KEY:
        logger.warning("Neither GROQ_API_KEY nor GEMINI_API_KEY is set. Using basic regex fallback parser.")
        return generate_fallback_structure(raw_text)

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={settings.GEMINI_API_KEY}"
    
    # Define schema for structured JSON output
    response_schema = {
        "type": "OBJECT",
        "properties": {
            "full_name": {"type": "STRING"},
            "email": {"type": "STRING"},
            "phone": {"type": "STRING"},
            "linkedin": {"type": "STRING"},
            "github": {"type": "STRING"},
            "education": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "school": {"type": "STRING"},
                        "degree": {"type": "STRING"},
                        "field_of_study": {"type": "STRING"},
                        "cgpa": {"type": "STRING"}
                    }
                }
            },
            "experience": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "company": {"type": "STRING"},
                        "role": {"type": "STRING"},
                        "years": {"type": "NUMBER"},
                        "description": {"type": "STRING"}
                    }
                }
            },
            "projects": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "title": {"type": "STRING"},
                        "description": {"type": "STRING"},
                        "link": {"type": "STRING"}
                    }
                }
            },
            "skills": {
                "type": "ARRAY",
                "items": {"type": "STRING"}
            },
            "certifications": {
                "type": "ARRAY",
                "items": {"type": "STRING"}
            },
            "summary": {"type": "STRING"}
        },
        "required": ["full_name", "email", "skills"]
    }

    prompt = (
        "Analyze the following resume text and extract the candidate profile information. "
        "Organize it into the requested structured JSON schema format.\n\n"
        f"Resume Text:\n{raw_text}"
    )

    payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "responseMimeType": "application/json",
            "responseSchema": response_schema
        }
    }

    headers = {
        "Content-Type": "application/json"
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(url, json=payload, headers=headers)
            
            if response.status_code != 200:
                logger.error(f"Gemini API returned status code {response.status_code}: {response.text}")
                return generate_fallback_structure(raw_text)
            
            result = response.json()
            # Extract structured text block
            content_text = result["candidates"][0]["content"]["parts"][0]["text"]
            parsed_data = json.loads(content_text)
            return parsed_data
            
    except Exception as e:
        logger.error(f"Error during Gemini parsing call: {e}")
        return generate_fallback_structure(raw_text)

def generate_fallback_structure(raw_text: str) -> Dict[str, Any]:
    """
    Utility generating a fallback parsing structure when LLM keys are missing or failures occur.
    """
    fallback_contact = extract_contact_info_fallback(raw_text)
    
    # Try to guess candidate name from first line of text
    lines = [line.strip() for line in raw_text.split('\n') if line.strip()]
    candidate_name = lines[0] if lines else "Candidate Profile"
    
    # Simple search for common skills in raw text
    common_skills_map = {
        "python": "Python",
        "javascript": "JavaScript",
        "fastapi": "FastAPI",
        "react": "React",
        "sql": "SQL",
        "postgresql": "PostgreSQL",
        "docker": "Docker",
        "kubernetes": "Kubernetes",
        "aws": "AWS",
        "git": "Git",
        "java": "Java",
        "typescript": "TypeScript",
        "c++": "C++",
        "django": "Django",
        "html": "HTML",
        "css": "CSS"
    }
    detected_skills = []
    text_lower = raw_text.lower()
    for skill_key, display_name in common_skills_map.items():
        if re.search(r'\b' + re.escape(skill_key) + r'\b', text_lower):
            detected_skills.append(display_name)
            
    return {
        "full_name": candidate_name[:50] if len(candidate_name) > 50 else candidate_name,
        "email": fallback_contact.get("email"),
        "phone": fallback_contact.get("phone"),
        "linkedin": None,
        "github": None,
        "education": [],
        "experience": [],
        "projects": [],
        "skills": detected_skills,
        "certifications": [],
        "summary": "AI summary currently unavailable. Parsed using local fallback processor."
    }
