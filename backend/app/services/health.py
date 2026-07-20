import logging
from typing import Dict, Any
from backend.app.core.config import settings
from backend.app.core.http_client import get_http_client

logger = logging.getLogger(__name__)

async def check_qdrant_health() -> Dict[str, Any]:
    if not settings.QDRANT_HOST:
        return {"status": "unconfigured", "message": "Qdrant host is not configured."}
    url = f"http://{settings.QDRANT_HOST}:{settings.QDRANT_PORT}/healthz"
    try:
        client = get_http_client()
        resp = await client.get(url, timeout=5.0)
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
        client = get_http_client()
        resp = await client.get(url, headers=headers, timeout=5.0)
        if resp.status_code == 200:
            return {"status": "healthy", "message": f"Groq API connection verified. Active model: {settings.GROQ_MODEL}"}
        return {"status": "unhealthy", "message": f"Groq API returned error code {resp.status_code}: {resp.text}"}
    except Exception as e:
        return {"status": "unhealthy", "message": f"Connection failed: {e}"}

async def check_gemini_health() -> Dict[str, Any]:
    if not settings.GEMINI_API_KEY:
        return {"status": "unconfigured", "message": "GEMINI_API_KEY is not set."}
    url = "https://generativelanguage.googleapis.com/v1beta/models"
    headers = {"x-goog-api-key": settings.GEMINI_API_KEY}
    try:
        client = get_http_client()
        resp = await client.get(url, headers=headers, timeout=5.0)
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
