import os
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "HireSense AI"
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "super_secret_key_change_me_in_production_1234567890")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Databases
    # Defaults to a local SQLite database in the backend directory
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./hiresense.db")
    
    # CORS Origins
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000", "https://your-domain.com"]
    
    # Storage
    UPLOAD_DIR: str = os.getenv(
        "UPLOAD_DIR",
        os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "uploads"))
    )
    
    # Qdrant Vector DB
    QDRANT_HOST: Optional[str] = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT: int = int(os.getenv("QDRANT_PORT", "6333"))
    QDRANT_API_KEY: Optional[str] = os.getenv("QDRANT_API_KEY", None)
    
    # AI Keys
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY", None)
    GROQ_API_KEY: Optional[str] = os.getenv("GROQ_API_KEY", None)
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    
    # Vector Search Parameters Configuration
    DEFAULT_TOP_K: int = int(os.getenv("DEFAULT_TOP_K", "50"))
    DEFAULT_SIMILARITY_THRESHOLD: float = float(os.getenv("DEFAULT_SIMILARITY_THRESHOLD", "0.60"))
    MAX_SEARCH_LIMIT: int = int(os.getenv("MAX_SEARCH_LIMIT", "100"))
    DEFAULT_EMBEDDING_PROVIDER: str = os.getenv("DEFAULT_EMBEDDING_PROVIDER", "Groq")
    
    class Config:
        case_sensitive = True
        env_file = ".env"

settings = Settings()

# Validate SECRET_KEY security strength at startup
if (not settings.SECRET_KEY or 
    settings.SECRET_KEY == "super_secret_key_change_me_in_production_1234567890" or 
    len(settings.SECRET_KEY) < 32):
    raise ValueError("SECRET_KEY must be configured in environment/env-file and be at least 32 characters long.")
