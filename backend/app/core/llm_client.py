"""
Centralized LLM Client for HireSense AI.

All AI features route through this single client — no scattered Gemini/Groq logic.
Uses Groq exclusively with exponential backoff retry and structured JSON validation.
"""
import json
import logging
import asyncio
from typing import Any, Dict, List, Optional

from backend.app.core.config import settings
from backend.app.core.http_client import get_http_client

logger = logging.getLogger(__name__)

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"

# Available models (ordered by preference)
GROQ_JSON_MODEL = "llama-3.3-70b-versatile"      # Best for structured JSON
GROQ_TEXT_MODEL = "llama-3.3-70b-versatile"       # Best for text generation


class LLMError(Exception):
    """Raised when all LLM retries are exhausted or response is invalid."""
    pass


async def _groq_request(
    messages: List[Dict[str, str]],
    temperature: float = 0.0,
    json_mode: bool = False,
    model: Optional[str] = None,
    timeout: float = 60.0,
    api_key: Optional[str] = None,
) -> str:
    """
    Makes a single raw request to the Groq chat completions API with automatic key failover.
    Returns the assistant message content as a string.
    Raises LLMError on failure.
    """
    keys_to_try = []
    if api_key:
        keys_to_try.append(api_key)
    if settings.GROQ_SECONDARY_API_KEY and settings.GROQ_SECONDARY_API_KEY not in keys_to_try:
        keys_to_try.append(settings.GROQ_SECONDARY_API_KEY)
    if settings.GROQ_API_KEY and settings.GROQ_API_KEY not in keys_to_try:
        keys_to_try.append(settings.GROQ_API_KEY)

    valid_keys = [k for k in keys_to_try if k and k != "your_groq_api_key_here" and not k.startswith("your_")]
    if not valid_keys:
        raise LLMError("GROQ_API_KEY is not configured. Please set it in .env file.")

    selected_model = model or (GROQ_JSON_MODEL if json_mode else GROQ_TEXT_MODEL)
    client = get_http_client()
    last_exc = None

    for key_idx, current_key in enumerate(valid_keys):
        payload: Dict[str, Any] = {
            "model": selected_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 8192,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {current_key}",
            "Content-Type": "application/json",
        }

        try:
            response = await client.post(GROQ_CHAT_URL, json=payload, headers=headers, timeout=timeout)
        except RuntimeError as re_err:
            if "loop is closed" in str(re_err).lower():
                logger.warning("[LLMClient] Event loop was closed. Recreating async HTTP client...")
                from backend.app.core.http_client import close_http_client
                await close_http_client()
                client = get_http_client()
                response = await client.post(GROQ_CHAT_URL, json=payload, headers=headers, timeout=timeout)
            else:
                last_exc = re_err
                continue

        if response.status_code == 429:
            # Rate limited on 70b model -> Fallback instantly to ultra-fast 8b model
            fallback_model = "llama-3.1-8b-instant"
            logger.warning(f"[LLMClient] 429 Rate limit reached for key {key_idx+1}. Trying {fallback_model}...")
            payload["model"] = fallback_model
            try:
                response = await client.post(GROQ_CHAT_URL, json=payload, headers=headers, timeout=timeout)
            except Exception as e:
                last_exc = e
                continue

        if response.status_code == 200:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            return content.strip()
        else:
            logger.warning(f"[LLMClient] Key {key_idx+1} failed with status {response.status_code}: {response.text[:200]}")
            last_exc = LLMError(f"Groq API returned HTTP {response.status_code}: {response.text[:300]}")

    raise LLMError(f"All configured Groq API keys failed. Last error: {last_exc}")


async def groq_text_completion(
    system: str,
    user: str,
    temperature: float = 0.7,
    max_attempts: int = 3,
) -> str:
    """
    Generates a free-text completion using Groq.
    Returns the assistant response string.
    Retries up to max_attempts times with exponential backoff.
    """
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    last_error: Optional[Exception] = None
    for attempt in range(1, max_attempts + 1):
        try:
            return await _groq_request(messages, temperature=temperature, json_mode=False)
        except LLMError as e:
            last_error = e
            if "not configured" in str(e):
                break
            if attempt < max_attempts:
                delay = 2.0 ** (attempt - 1)
                logger.warning(f"[LLMClient] Attempt {attempt}/{max_attempts} failed: {e}. Retrying in {delay:.1f}s...")
                await asyncio.sleep(delay)
            else:
                logger.error(f"[LLMClient] All {max_attempts} attempts exhausted for text completion.")
    raise LLMError(f"Text completion failed after {max_attempts} attempts. Last error: {last_error}")


async def groq_json_completion(
    system: str,
    user: str,
    temperature: float = 0.0,
    max_attempts: int = 3,
    validate_keys: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generates a structured JSON completion using Groq with json_object mode.
    Validates the JSON before returning. Retries on malformed output.
    
    Args:
        system: System instruction string
        user: User content string
        temperature: Sampling temperature (0.0 for deterministic JSON)
        max_attempts: Number of retry attempts
        validate_keys: If provided, checks these keys exist in the response
    
    Returns:
        Parsed JSON dict
    
    Raises:
        LLMError: When all attempts fail or validation fails permanently
    """
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    last_error: Optional[Exception] = None

    for attempt in range(1, max_attempts + 1):
        try:
            raw = await _groq_request(messages, temperature=temperature, json_mode=True)

            # Parse JSON
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as json_err:
                raise LLMError(f"Groq returned invalid JSON (attempt {attempt}): {json_err}. Raw: {raw[:300]}")

            # Validate required keys if specified
            if validate_keys:
                missing = [k for k in validate_keys if k not in parsed]
                if missing:
                    raise LLMError(f"JSON response missing required keys {missing} (attempt {attempt})")

            logger.info(f"[LLMClient] JSON completion succeeded on attempt {attempt}.")
            return parsed

        except LLMError as e:
            last_error = e
            if "not configured" in str(e):
                break
            if attempt < max_attempts:
                delay = 2.0 ** (attempt - 1)
                logger.warning(f"[LLMClient] Attempt {attempt}/{max_attempts} failed: {e}. Retrying in {delay:.1f}s...")
                await asyncio.sleep(delay)
            else:
                logger.error(f"[LLMClient] All {max_attempts} attempts exhausted for JSON completion.")

    raise LLMError(f"JSON completion failed after {max_attempts} attempts. Last error: {last_error}")


async def groq_chat_with_history(
    system: str,
    history: List[Dict[str, str]],
    current_message: str,
    temperature: float = 0.7,
    max_attempts: int = 2,
) -> str:
    """
    Generates a chat response with message history (for Copilot).
    Returns the assistant reply string.
    """
    messages = [{"role": "system", "content": system}]
    for msg in history:
        role = "user" if msg.get("sender") == "user" else "assistant"
        messages.append({"role": role, "content": msg.get("text", "")})
    messages.append({"role": "user", "content": current_message})

    last_error: Optional[Exception] = None
    for attempt in range(1, max_attempts + 1):
        try:
            return await _groq_request(messages, temperature=temperature, json_mode=False)
        except LLMError as e:
            last_error = e
            if attempt < max_attempts:
                await asyncio.sleep(2.0)
            else:
                logger.error(f"[LLMClient] Chat completion failed after {max_attempts} attempts.")
    raise LLMError(f"Chat completion failed: {last_error}")
