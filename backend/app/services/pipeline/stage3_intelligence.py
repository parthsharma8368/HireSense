"""
Stage 3: Structured AI Intelligence Execution Service

Coordinates AI parsing with caching, prompt versioning, provider selection,
and deterministic fallback protection.
Ensures zero debug strings or unhandled exceptions reach recruiters.
"""
import time
import logging
from typing import Dict, Any, Tuple, Optional
from sqlalchemy.orm import Session

from backend.app.services.intelligence.llm_provider import get_llm_provider
from backend.app.services.intelligence.ai_cache_service import get_cached_ai_analysis, store_in_ai_cache, compute_sha256
from backend.app.services.intelligence.prompt_service import get_active_prompt
from backend.app.services.ai_parser import parse_resume_with_groq, _generate_fallback_structure

logger = logging.getLogger(__name__)


async def execute_ai_resume_analysis(
    db: Session,
    raw_text: str,
    job_description: str,
    force_regenerate: bool = False
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """
    Executes AI resume analysis through Cache → Provider → Fallback chain.
    
    Returns:
        Tuple[parsed_data_json, telemetry_metadata]
    """
    start_time = time.time()
    
    # 1. Fetch active prompt version
    prompt_template, prompt_version, model, provider_name = get_active_prompt(db, name="resume_parser")

    # 2. Check Cache (if not force_regenerate)
    if not force_regenerate:
        cached_result = get_cached_ai_analysis(db, raw_text, job_description, prompt_template, model)
        if cached_result:
            cached_json, cached_ver = cached_result
            elapsed_ms = round((time.time() - start_time) * 1000, 2)
            telemetry = {
                "provider": provider_name,
                "model": model,
                "prompt_version": cached_ver,
                "generation_source": "cache_hit",
                "processing_time_ms": elapsed_ms,
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "total_tokens": 0,
                "estimated_cost": 0.0,
                "retry_count": 0,
                "status": "COMPLETED",
            }
            return cached_json, telemetry

    # 3. Call Provider LLM (Groq / OpenAI)
    retry_count = 0
    max_retries = 2
    parsed_json = None
    exec_source = "LLM"

    for attempt in range(max_retries + 1):
        try:
            logger.info(f"[Stage3 AI] Invoking {provider_name} model {model} (Attempt {attempt+1}/{max_retries+1})...")
            parsed_json = await parse_resume_with_groq(raw_text, job_description)
            if parsed_json and parsed_json.get("full_name"):
                break
        except Exception as e:
            retry_count = attempt + 1
            logger.warning(f"[Stage3 AI] LLM execution attempt {attempt+1} failed: {e}")

    # 4. Fallback Protection
    if not parsed_json or parsed_json.get("meta", {}).get("source") == "rule_fallback":
        exec_source = "rule_fallback"
        logger.info("[Stage3 AI] Generating clean rule-based fallback analysis...")
        parsed_json = _generate_fallback_structure(raw_text, job_description)

    elapsed_ms = round((time.time() - start_time) * 1000, 2)

    # Calculate token & cost estimates
    est_prompt_tokens = len(raw_text.split()) + len(job_description.split()) + 300
    est_completion_tokens = 600
    total_tokens = est_prompt_tokens + est_completion_tokens
    # LLaMA 3.3 70B pricing: ~$0.59 per million tokens
    estimated_cost = round((total_tokens / 1_000_000) * 0.59, 6)

    telemetry = {
        "provider": provider_name,
        "model": model,
        "prompt_version": prompt_version,
        "generation_source": exec_source,
        "processing_time_ms": elapsed_ms,
        "prompt_tokens": est_prompt_tokens,
        "completion_tokens": est_completion_tokens,
        "total_tokens": total_tokens,
        "estimated_cost": estimated_cost,
        "retry_count": retry_count,
        "status": "COMPLETED" if exec_source == "LLM" else "FALLBACK",
    }

    # 5. Store in Cache
    if parsed_json:
        store_in_ai_cache(db, raw_text, job_description, prompt_template, model, provider_name, prompt_version, parsed_json)

    return parsed_json, telemetry
