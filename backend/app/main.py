from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.core.config import settings
from backend.app.core.database import Base, engine
from backend.app.api.endpoints import auth, jobs, candidates, health, interviews, copilot
from backend.app.api import analytics
from backend.app.core.http_client import get_http_client, close_http_client

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize shared HTTP client
    get_http_client()
    
    # Auto-create tables & seed default recruiter user if missing
    try:
        from backend.app.core.database import Base, engine, SessionLocal
        from backend.app.core.security import get_password_hash
        from backend.app.models.user import User
        from backend.app.models.job import Job
        from backend.app.models.candidate import Candidate
        from backend.app.models.prompt_version import PromptVersion
        from backend.app.models.ai_cache import AICache
        from backend.app.models.ai_generation_log import AIGenerationLog
        from backend.app.models.audit_event import AuditEvent

        Base.metadata.create_all(bind=engine)

        try:
            from backend.app.core.supabase import ensure_supabase_buckets_exist
            ensure_supabase_buckets_exist()
        except Exception as sup_err:
            logger.warning(f"Supabase bucket initialization note: {sup_err}")

        db = SessionLocal()

        user = db.query(User).filter(User.email == "test@hiresense.ai").first()
        if not user:
            user = User(
                email="test@hiresense.ai",
                hashed_password=get_password_hash("Strongpassword123"),
                full_name="Parth Sharma",
                organization="HireSense AI",
                is_active=True,
                is_superuser=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)

            # Seed sample jobs
            j1 = Job(
                user_id=user.id,
                title="Senior Backend Engineer",
                company="HireSense AI",
                department="Engineering",
                experience_years=3,
                required_skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
                location="Remote",
                salary="₹15,00,000 - ₹25,00,000 LPA"
            )
            db.add(j1)
            db.commit()
            db.refresh(j1)

            c1 = Candidate(
                campaign_id=j1.id,
                full_name="Parth Sharma",
                email="14sharmaparth@gmail.com",
                skills=["Python", "FastAPI", "PostgreSQL", "Docker"],
                experience_years=2.8,
                score=84.0,
                ats_stage="Technical Interview"
            )
            db.add(c1)
            db.commit()
        db.close()
    except Exception as e:
        logger.error(f"Lifespan database initialization failed: {e}")

    yield

    # Shutdown: Close shared HTTP client cleanly
    await close_http_client()

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        "Unhandled exception while processing %s %s",
        request.method,
        request.url.path,
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred. Please try again later."},
    )

# Configure CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


from backend.app.api.endpoints import auth, jobs, candidates, health, interviews, copilot, ai_analytics

app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(jobs.router, prefix=f"{settings.API_V1_STR}/jobs", tags=["jobs"])
app.include_router(candidates.router, prefix=f"{settings.API_V1_STR}/candidates", tags=["candidates"])
app.include_router(interviews.router, prefix=f"{settings.API_V1_STR}/interviews", tags=["interviews"])
app.include_router(copilot.router, prefix=f"{settings.API_V1_STR}/copilot", tags=["copilot"])
app.include_router(health.router, prefix=f"{settings.API_V1_STR}/health", tags=["health"])
app.include_router(analytics.router, prefix=f"{settings.API_V1_STR}/dashboard", tags=["dashboard"])
app.include_router(analytics.router, prefix=f"{settings.API_V1_STR}/analytics", tags=["analytics"])
app.include_router(ai_analytics.router, prefix=f"{settings.API_V1_STR}/ai", tags=["ai"])

@app.get("/")
def read_root():
    return {
        "message": f"Welcome to {settings.PROJECT_NAME} API Gateway",
        "docs_url": "/docs",
        "version": "1.0.0"
    }
