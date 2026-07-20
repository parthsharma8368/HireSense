from fastapi import APIRouter, status
from typing import Dict, Any
from backend.app.services.health import get_system_health

router = APIRouter()

@router.get("/", status_code=status.HTTP_200_OK)
async def check_health() -> Dict[str, Any]:
    """
    Get system health check statistics for Groq, Gemini, and Qdrant database servers.
    """
    return await get_system_health()
