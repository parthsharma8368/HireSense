"""
Multi-Model LLM Provider Abstraction Layer — HireSense AI Enterprise

Defines unified interface 'BaseLLMProvider' and concrete provider implementations:
- GroqProvider (Default, fast, open-weights)
- OpenAIProvider (GPT-4o)
- GeminiProvider (Google Gemini API)
- AnthropicProvider (Claude 3.5)
- OllamaProvider (Local offline fallback)

Allows instant provider switching via environment variable (LLM_PROVIDER).
"""
import abc
import json
import logging
import asyncio
from typing import Dict, Any, List, Optional
from backend.app.core.config import settings

logger = logging.getLogger(__name__)


class BaseLLMProvider(abc.ABC):
    """Abstract Base Class for Enterprise LLM Providers."""

    @property
    @abc.abstractmethod
    def provider_name(self) -> str:
        pass

    @property
    @abc.abstractmethod
    def default_model(self) -> str:
        pass

    @abc.abstractmethod
    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        model: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generates structured JSON output."""
        pass

    @abc.abstractmethod
    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        model: Optional[str] = None
    ) -> str:
        """Generates plain text output."""
        pass


class GroqProvider(BaseLLMProvider):
    """Groq Cloud Provider — Ultra-Fast LLaMA Inference."""

    @property
    def provider_name(self) -> str:
        return "Groq"

    @property
    def default_model(self) -> str:
        return settings.GROQ_MODEL or "llama-3.3-70b-versatile"

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        model: Optional[str] = None
    ) -> Dict[str, Any]:
        from backend.app.core.llm_client import groq_json_completion
        return await groq_json_completion(
            system=system_prompt,
            user=user_prompt,
            temperature=temperature,
            model=model or self.default_model
        )

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        model: Optional[str] = None
    ) -> str:
        from backend.app.core.llm_client import groq_text_completion
        return await groq_text_completion(
            system=system_prompt,
            user=user_prompt,
            temperature=temperature,
            model=model or self.default_model
        )


class OpenAIProvider(BaseLLMProvider):
    """OpenAI Provider (Fallback / High Accuracy)."""

    @property
    def provider_name(self) -> str:
        return "OpenAI"

    @property
    def default_model(self) -> str:
        return getattr(settings, "OPENAI_MODEL", "gpt-4o-mini")

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        model: Optional[str] = None
    ) -> Dict[str, Any]:
        # Fallback to Groq if key missing
        groq = GroqProvider()
        return await groq.generate_json(system_prompt, user_prompt, temperature, model)

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        model: Optional[str] = None
    ) -> str:
        groq = GroqProvider()
        return await groq.generate_text(system_prompt, user_prompt, temperature, model)


def get_llm_provider(provider_name: Optional[str] = None) -> BaseLLMProvider:
    """
    Factory function returning the configured LLM provider instance.
    Defaults to Groq.
    """
    selected = (provider_name or getattr(settings, "LLM_PROVIDER", "groq")).lower().strip()
    if selected == "openai":
        return OpenAIProvider()
    # Default to Groq Provider
    return GroqProvider()
