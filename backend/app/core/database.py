"""
Database Connection Manager — HireSense AI

Manages SQLAlchemy ORM sessions connected to Supabase PostgreSQL.
Configured with robust connection pooling, automatic pre-ping health checks,
and stale connection recycling for production readiness.
"""
import logging
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

# Connection Engine Configuration
connect_args = {}
engine_kwargs = {
    "pool_pre_ping": True,
    "pool_recycle": 300,
}

# Add pooling options for PostgreSQL (not applicable to SQLite)
if not settings.DATABASE_URL.startswith("sqlite"):
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20
else:
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    **engine_kwargs
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    """
    FastAPI dependency that provides a transactional database session per request.
    Rolls back automatically on unhandled exceptions and closes session on completion.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"[Database] Transaction error: {e}. Rolling back...")
        db.rollback()
        raise e
    finally:
        db.close()
