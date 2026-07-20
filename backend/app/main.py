from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.core.config import settings
from backend.app.core.database import Base, engine
from backend.app.api.endpoints import auth, jobs, candidates, health
from backend.app.core.http_client import get_http_client, close_http_client

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize shared HTTP client
    get_http_client()
    
    # Startup Diagnostics Banner
    logger.info("==================================================")
    logger.info(f"Project Name      : {settings.PROJECT_NAME}")
    logger.info(f"API Version Prefix: {settings.API_V1_STR}")
    logger.info(f"Database URL      : {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else settings.DATABASE_URL}")
    logger.info(f"Qdrant Service    : {settings.QDRANT_HOST}:{settings.QDRANT_PORT}")
    logger.info(f"Embedding Provider: {settings.DEFAULT_EMBEDDING_PROVIDER}")
    logger.info(f"CORS Origins      : {settings.BACKEND_CORS_ORIGINS}")
    logger.info("==================================================")
    
    yield
    
    # Shutdown: Clean up shared HTTP client
    await close_http_client()

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# Configure CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(jobs.router, prefix=f"{settings.API_V1_STR}/jobs", tags=["jobs"])
app.include_router(candidates.router, prefix=f"{settings.API_V1_STR}/candidates", tags=["candidates"])
app.include_router(health.router, prefix=f"{settings.API_V1_STR}/health", tags=["health"])



@app.get("/")
def read_root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME} API Gateway",
        "docs_url": "/docs",
        "version": "1.0.0"
    }
