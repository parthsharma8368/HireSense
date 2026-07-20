import logging
import hashlib
import numpy as np
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple, Dict, Any
from backend.app.core.config import settings
from backend.app.core.http_client import get_http_client

logger = logging.getLogger(__name__)

class EmbeddingProvider(ABC):
    """
    Abstract base class for all embedding model providers.
    """
    @abstractmethod
    async def get_embedding(self, text: str) -> Optional[List[float]]:
        pass

class GroqEmbeddingProvider(EmbeddingProvider):
    """
    Embedding provider utilizing the Groq API and nomic-embed-text-v1.5.
    """
    def __init__(self):
        self.api_key = settings.GROQ_API_KEY
        self.url = "https://api.groq.com/openai/v1/embeddings"
        self.model = "nomic-embed-text-v1.5"

    async def get_embedding(self, text: str) -> Optional[List[float]]:
        if not self.api_key:
            return None
        
        payload = {
            "model": self.model,
            "input": text
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        try:
            client = get_http_client()
            response = await client.post(self.url, json=payload, headers=headers, timeout=10.0)
            if response.status_code != 200:
                logger.error(f"Groq Embedding Provider error ({response.status_code}): {response.text}")
                return None
            res_data = response.json()
            return res_data["data"][0]["embedding"]
        except Exception as e:
            logger.error(f"Groq Embedding Provider exception: {e}")
            return None

class GeminiEmbeddingProvider(EmbeddingProvider):
    """
    Embedding provider utilizing Google Gemini API and embedding-001.
    """
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.url = "https://generativelanguage.googleapis.com/v1beta/models/embedding-001:embedContent"
        self.model = "models/embedding-001"

    async def get_embedding(self, text: str) -> Optional[List[float]]:
        if not self.api_key:
            return None
            
        payload = {
            "model": self.model,
            "content": {
                "parts": [{"text": text}]
            }
        }
        headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json"
        }
        
        try:
            client = get_http_client()
            response = await client.post(self.url, json=payload, headers=headers, timeout=10.0)
            if response.status_code != 200:
                logger.error(f"Gemini Embedding Provider error ({response.status_code}): {response.text}")
                return None
            res_data = response.json()
            return res_data["embedding"]["values"]
        except Exception as e:
            logger.error(f"Gemini Embedding Provider exception: {e}")
            return None

class FallbackEmbeddingProvider(EmbeddingProvider):
    """
    Deterministic offline fallback using numpy hashing.
    Generates unit-normalized 768-dimensional float arrays.
    """
    def __init__(self, dimensions: int = 768):
        self.dimensions = dimensions

    async def get_embedding(self, text: str) -> Optional[List[float]]:
        logger.warning("Using Fallback Embedding Provider (NumPy deterministic hashing)")
        hasher = hashlib.sha256(text.encode('utf-8'))
        seed = int(hasher.hexdigest(), 16) % (2**32)
        rng = np.random.default_rng(seed)
        
        vector = rng.normal(loc=0.0, scale=1.0, size=self.dimensions)
        norm = np.linalg.norm(vector)
        if norm > 0:
            vector = vector / norm
            
        return vector.tolist()

class EmbeddingManager:
    """
    Manager class coordinating the fallback chain across multiple providers.
    """
    def __init__(self):
        self.providers = [
            GroqEmbeddingProvider(),
            GeminiEmbeddingProvider()
        ]
        self.fallback = FallbackEmbeddingProvider()

    async def get_embedding(self, text: str) -> Tuple[List[float], Dict[str, Any]]:
        """
        Loops through providers sequentially. If all fail, falls back to the deterministic numpy generator.
        Returns: Tuple of (vector, metadata_dict)
        """
        for provider in self.providers:
            if hasattr(provider, 'api_key') and not provider.api_key:
                continue
                
            logger.info(f"Attempting to generate embedding via {provider.__class__.__name__}...")
            vector = await provider.get_embedding(text)
            if vector is not None:
                metadata = {
                    "model": provider.model,
                    "provider": provider.__class__.__name__.replace("EmbeddingProvider", ""),
                    "dimensions": len(vector)
                }
                return vector, metadata

        # Ultimate fallback
        vector = await self.fallback.get_embedding(text)
        metadata = {
            "model": "numpy-hash-fallback",
            "provider": "Local",
            "dimensions": len(vector) if vector else 768
        }
        return vector, metadata
