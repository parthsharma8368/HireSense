from typing import List
from backend.app.services.intelligence.embeddings_provider import EmbeddingManager

async def get_embedding(text: str) -> List[float]:
    """
    Deprecated: Forward-compatible wrapper. Use EmbeddingManager directly in new code.
    """
    manager = EmbeddingManager()
    return await manager.get_embedding(text)
