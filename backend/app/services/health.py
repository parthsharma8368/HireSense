import httpx
import logging
from typing import Dict, Any
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

async def check_qdrant_health() -> Dict[str, Any]:
    if not settings.QDRANT_HOST:
        return {"status": "unconfigured", "message": "Qdrant host is not configured."}
    url = f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}/healthz"
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                return {"status": "healthy", "message": "Qdrant container is online."}
            return {"status": "unhealthy", "message": f"Qdrant returned code {resp.status_code}"}
    except Exception as e:
        return {"status": "unhealthy", "message": f"Connection failed: {e}"}

async def check_groq_health() -> Dict[str, Any]:
    if not settings.GROQ_API_KEY:
        return {"status": "unconfigured", "message": "GROQ_API_KEY is not set."}
    url = "https://api.groq.com/openai/v1/models"
    headers = {"Authorization": f"Bearer {settings.GROQ_API_KEY}"}
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                return {"status": "healthy", "message": f"Groq API connection verified. Active model: {settings.GROQ_MODEL}"}
            return {"status": "unhealthy", "message": f"Groq API returned error code {resp.status_code}: {resp.text}"}
    except Exception as e:
        return {"status": "unhealthy", "message": f"Connection failed: {e}"}

async def check_gemini_health() -> Dict[str, Any]:
    if not settings.GEMINI_API_KEY:
        return {"status": "unconfigured", "message": "GEMINI_API_KEY is not set."}
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={settings.GEMINI_API_KEY}"
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                return {"status": "healthy", "message": "Gemini API connection verified."}
            return {"status": "unhealthy", "message": f"Gemini API returned error code {resp.status_code}: {resp.text}"}
    except Exception as e:
        return {"status": "unhealthy", "message": f"Connection failed: {e}"}

async def get_system_health() -> Dict[str, Any]:
    """
    Orchestrates health status checks across all infrastructure dependencies.
    """
    qdrant = await check_qdrant_health()
    groq = await check_groq_health()
    gemini = await check_gemini_health()
    
    overall = "healthy"
    # If any configured system is unhealthy, overall becomes degraded
    unconfigured_count = 0
    unhealthy_count = 0
    
    for service in [qdrant, groq, gemini]:
        if service["status"] == "unhealthy":
            unhealthy_count += 1
        elif service["status"] == "unconfigured":
            unconfigured_count += 1
            
    if unhealthy_count > 0:
        overall = "unhealthy"
    elif unconfigured_count > 0:
        overall = "degraded"
        
    return {
        "status": overall,
        "services": {
            "qdrant": qdrant,
            "groq": groq,
            "gemini": gemini
        }
    }
