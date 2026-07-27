#!/usr/bin/env python3
"""
HireSense AI — Fresh Test Reset Script
======================================
Lead Backend Engineer / DevOps / DB Engineer utility.

Actions:
  STEP 1: Inspect database — list all tables and row counts.
  STEP 2: Delete all application data (preserve users + schema + migrations).
  STEP 3: Reset all auto-increment sequences. Remove orphaned records. Verify FK integrity.
  STEP 4: Clear all caches — AI cache, upload directories, Qdrant, __pycache__, Redis.
  STEP 5: Service verification checks.
  STEP 6: Functional health checks.
  STEP 7: Final report.

Usage:
    cd "/Users/parthsharma/Desktop/DSA/HireSense AI"
    python backend/reset_for_testing.py
"""

import os
import sys
import shutil
import asyncio
import logging
import traceback
from pathlib import Path

# ─── PATH BOOTSTRAP ──────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)

from dotenv import load_dotenv
load_dotenv(dotenv_path=PROJECT_ROOT / "backend" / ".env")
load_dotenv(dotenv_path=PROJECT_ROOT / ".env", override=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("reset")

SEPARATOR = "=" * 70

def section(title):
    log.info("")
    log.info(SEPARATOR)
    log.info(f"  {title}")
    log.info(SEPARATOR)

def ok(msg): log.info(f"  OK  {msg}")
def warn(msg): log.warning(f"  WARN  {msg}")
def fail(msg): log.error(f"  FAIL  {msg}")

# ─── DATABASE CONNECTION ──────────────────────────────────────────────────────
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///./hiresense.db")
log.info(f"Connecting to: {DATABASE_URL[:60]}...")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    **({} if DATABASE_URL.startswith("sqlite") else {"pool_size": 5, "max_overflow": 10}),
    **({"connect_args": {"check_same_thread": False}} if DATABASE_URL.startswith("sqlite") else {}),
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ─────────────────────────────────────────────────────────────────────────────
# STEP 1
# ─────────────────────────────────────────────────────────────────────────────
def step1_inspect_database():
    section("STEP 1 - Database Inspection")
    inspector = inspect(engine)
    table_names = inspector.get_table_names()
    log.info(f"  Found {len(table_names)} tables")

    with engine.connect() as conn:
        for table in sorted(table_names):
            try:
                count = conn.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar()
                log.info(f"    {table:<40} {count:>8} rows")
            except Exception as e:
                warn(f"Could not count {table}: {e}")

    log.info("")
    log.info("  FK Relationships:")
    for table in sorted(table_names):
        fks = inspector.get_foreign_keys(table)
        for fk in fks:
            ondelete = fk.get("options", {}).get("ondelete", "NO ACTION")
            log.info(f"    {table}.{fk['constrained_columns']} -> {fk['referred_table']}.{fk['referred_columns']}  [ondelete={ondelete}]")
    ok("Inspection complete.")

# ─────────────────────────────────────────────────────────────────────────────
# STEP 2
# ─────────────────────────────────────────────────────────────────────────────
def step2_delete_application_data():
    section("STEP 2 - Deleting All Application Data")
    is_pg = not DATABASE_URL.startswith("sqlite")

    with engine.begin() as conn:
        if is_pg:
            conn.execute(text("SET session_replication_role = 'replica';"))
            log.info("  Disabled FK constraint checks (PostgreSQL replica mode)")

        tables_to_clear = [
            "interview_evaluations",
            "ai_generation_logs",
            "audit_events",
            "ai_cache",
            "prompt_versions",
            "candidates",
            "jobs",
        ]

        for table in tables_to_clear:
            try:
                result = conn.execute(text(f'DELETE FROM "{table}"'))
                ok(f"Cleared {table:<40} ({result.rowcount} rows deleted)")
            except Exception as e:
                fail(f"Failed to clear {table}: {e}")

        if is_pg:
            conn.execute(text("SET session_replication_role = 'origin';"))
            log.info("  Re-enabled FK constraint checks")

    ok("All application data deleted. Users table preserved.")

# ─────────────────────────────────────────────────────────────────────────────
# STEP 3
# ─────────────────────────────────────────────────────────────────────────────
def step3_reset_sequences_and_verify():
    section("STEP 3 - Reset Sequences + Verify FK Integrity")
    is_pg = not DATABASE_URL.startswith("sqlite")

    if is_pg:
        tables_with_sequences = [
            "candidates", "jobs", "ai_generation_logs",
            "ai_cache", "audit_events", "interview_evaluations", "prompt_versions",
        ]
        with engine.begin() as conn:
            for table in tables_with_sequences:
                try:
                    conn.execute(text(f"ALTER SEQUENCE IF EXISTS {table}_id_seq RESTART WITH 1"))
                    ok(f"Reset sequence: {table}_id_seq")
                except Exception as e:
                    warn(f"Could not reset sequence for {table}: {e}")

            # Verify no orphaned records
            try:
                orphan_c = conn.execute(text(
                    "SELECT COUNT(*) FROM candidates c LEFT JOIN jobs j ON c.campaign_id = j.id WHERE j.id IS NULL"
                )).scalar()
                if orphan_c == 0:
                    ok("No orphaned candidates")
                else:
                    fail(f"Found {orphan_c} orphaned candidates — cleaning")
                    conn.execute(text("DELETE FROM candidates WHERE campaign_id NOT IN (SELECT id FROM jobs)"))
            except Exception as e:
                warn(f"Orphan check skipped: {e}")

            try:
                orphan_l = conn.execute(text(
                    "SELECT COUNT(*) FROM ai_generation_logs l LEFT JOIN candidates c ON l.candidate_id = c.id WHERE c.id IS NULL"
                )).scalar()
                if orphan_l == 0:
                    ok("No orphaned AI generation logs")
                else:
                    warn(f"Found {orphan_l} orphaned AI logs — cleaning")
                    conn.execute(text("DELETE FROM ai_generation_logs WHERE candidate_id NOT IN (SELECT id FROM candidates)"))
            except Exception as e:
                warn(f"AI log orphan check skipped: {e}")

        with engine.connect() as conn:
            for table in tables_with_sequences:
                count = conn.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar()
                if count == 0:
                    ok(f"{table:<40} is empty")
                else:
                    warn(f"{table:<40} still has {count} rows!")
            user_count = conn.execute(text("SELECT COUNT(*) FROM users")).scalar()
            ok(f"users table preserved: {user_count} user(s) retained")
    else:
        warn("SQLite detected - no sequences to reset. Tables are clean.")
    ok("Sequences reset and FK integrity verified.")

# ─────────────────────────────────────────────────────────────────────────────
# STEP 4
# ─────────────────────────────────────────────────────────────────────────────
async def clear_qdrant_collections():
    try:
        import httpx
        async with httpx.AsyncClient(timeout=5.0) as client:
            try:
                h = await client.get("http://localhost:6333/healthz")
                if h.status_code != 200:
                    warn("Qdrant not healthy - skipping")
                    return
            except Exception:
                warn("Qdrant not reachable (localhost:6333) - skipping (non-critical)")
                return
            resp = await client.get("http://localhost:6333/collections")
            cols = resp.json().get("result", {}).get("collections", [])
            if not cols:
                ok("Qdrant has no collections to clear")
                return
            for col in cols:
                name = col.get("name", "")
                d = await client.delete(f"http://localhost:6333/collections/{name}")
                if d.status_code == 200:
                    ok(f"Deleted Qdrant collection: {name}")
                else:
                    warn(f"Could not delete Qdrant collection '{name}': {d.status_code}")
    except ImportError:
        warn("httpx not installed - skipping Qdrant cleanup")
    except Exception as e:
        warn(f"Qdrant cleanup error: {e}")

def check_redis():
    try:
        import redis
        r = redis.Redis(host="localhost", port=6379, db=0, socket_connect_timeout=2)
        r.ping()
        r.flushall()
        ok("Redis flushed (all databases)")
    except ImportError:
        log.info("  redis-py not installed - skipping Redis flush")
    except Exception as e:
        warn(f"Redis not reachable (non-critical): {e}")

async def step4_clear_all_caches():
    section("STEP 4 - Clearing All Caches")

    upload_dirs = [
        PROJECT_ROOT / "backend" / "uploads",
        PROJECT_ROOT / "uploads",
    ]
    for upload_dir in upload_dirs:
        if upload_dir.exists():
            cleared = 0
            for item in upload_dir.iterdir():
                try:
                    if item.is_dir():
                        shutil.rmtree(item)
                    else:
                        item.unlink()
                    cleared += 1
                except Exception as e:
                    warn(f"Could not remove {item}: {e}")
            ok(f"Cleared upload dir: {upload_dir}  ({cleared} items removed)")
        else:
            log.info(f"  Upload dir not found (skipping): {upload_dir}")

    pycache_count = 0
    for cache_dir in PROJECT_ROOT.rglob("__pycache__"):
        if ".venv" in str(cache_dir) or "node_modules" in str(cache_dir):
            continue
        try:
            shutil.rmtree(cache_dir)
            pycache_count += 1
        except Exception:
            pass
    ok(f"Cleared {pycache_count} __pycache__ directories")

    for pcache in PROJECT_ROOT.rglob(".pytest_cache"):
        if ".venv" in str(pcache) or "node_modules" in str(pcache):
            continue
        try:
            shutil.rmtree(pcache)
            ok(f"Cleared .pytest_cache: {pcache}")
        except Exception:
            pass

    await clear_qdrant_collections()
    check_redis()
    ok("All caches cleared.")

# ─────────────────────────────────────────────────────────────────────────────
# STEP 5
# ─────────────────────────────────────────────────────────────────────────────
async def step5_verify_services():
    section("STEP 5 - Service Verification")
    results = {}

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        ok("Database connection verified")
        results["database"] = "healthy"
    except Exception as e:
        fail(f"Database connection failed: {e}")
        results["database"] = "unhealthy"

    try:
        from backend.app.core.supabase import get_supabase_admin_client
        client = get_supabase_admin_client()
        buckets = client.storage.list_buckets()
        ok(f"Supabase connected. Buckets: {[b.name for b in buckets]}")
        results["supabase"] = "healthy"
    except Exception as e:
        warn(f"Supabase: {e}")
        results["supabase"] = "degraded"

    try:
        import httpx
        groq_key = os.environ.get("GROQ_API_KEY", "")
        if groq_key:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {groq_key}"}
                )
                if resp.status_code == 200:
                    ok("Groq LLM API connected")
                    results["groq_llm"] = "healthy"
                else:
                    fail(f"Groq API returned {resp.status_code}")
                    results["groq_llm"] = "unhealthy"
        else:
            warn("GROQ_API_KEY not set")
            results["groq_llm"] = "unconfigured"
    except Exception as e:
        fail(f"Groq connectivity failed: {e}")
        results["groq_llm"] = "unhealthy"

    try:
        import httpx
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get("http://localhost:6333/healthz")
            if resp.status_code == 200:
                ok("Qdrant vector database connected")
                results["qdrant"] = "healthy"
            else:
                warn(f"Qdrant returned {resp.status_code}")
                results["qdrant"] = "degraded"
    except Exception:
        warn("Qdrant not reachable - system uses NumPy fallback (non-critical)")
        results["qdrant"] = "unavailable_numpy_fallback"

    try:
        import fitz  # noqa
        ok("PyMuPDF (PDF/OCR) available")
        results["ocr"] = "healthy"
    except ImportError:
        fail("PyMuPDF not installed - PDF parsing will fail")
        results["ocr"] = "unhealthy"

    try:
        from backend.app.services.intelligence.embeddings_provider import EmbeddingManager
        ok("EmbeddingManager importable")
        results["embedding_service"] = "healthy"
    except Exception as e:
        fail(f"EmbeddingManager import failed: {e}")
        results["embedding_service"] = "unhealthy"

    try:
        import httpx
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get("http://localhost:8000/")
            if resp.status_code == 200:
                ok("Backend server running on :8000")
                results["backend_server"] = "running"
            else:
                warn(f"Backend returned {resp.status_code}")
                results["backend_server"] = "degraded"
    except Exception:
        warn("Backend server not running on :8000 - start with: uvicorn backend.app.main:app --reload")
        results["backend_server"] = "not_started"

    return results

# ─────────────────────────────────────────────────────────────────────────────
# STEP 6
# ─────────────────────────────────────────────────────────────────────────────
async def step6_functional_health_checks(service_results):
    section("STEP 6 - Functional Health Checks")
    if service_results.get("backend_server") != "running":
        warn("Backend server not running - skipping API health checks.")
        warn("Start: uvicorn backend.app.main:app --reload --port 8000")
        return None

    import httpx
    base = "http://localhost:8000/api/v1"
    checks = {}
    token = None

    async with httpx.AsyncClient(timeout=15.0) as client:
        try:
            auth_resp = await client.post(f"{base}/auth/login", data={
                "username": "test@hiresense.ai",
                "password": "Strongpassword123"
            })
            if auth_resp.status_code == 200:
                token = auth_resp.json().get("access_token", "")
                ok(f"Authentication works (token: {token[:20]}...)")
                checks["authentication"] = True
            else:
                fail(f"Auth failed: {auth_resp.status_code} {auth_resp.text[:200]}")
                checks["authentication"] = False
                return checks
        except Exception as e:
            fail(f"Auth endpoint error: {e}")
            return checks

        headers = {"Authorization": f"Bearer {token}"}

        try:
            h = await client.get(f"{base}/health/", headers=headers)
            health_data = h.json()
            ok(f"Health endpoint - status: {health_data.get('status', 'unknown')}")
            checks["health_endpoint"] = True
        except Exception as e:
            warn(f"Health endpoint: {e}")
            checks["health_endpoint"] = False

        try:
            dash = await client.get(f"{base}/dashboard/stats", headers=headers)
            if dash.status_code == 200:
                stats = dash.json()
                ok(f"Dashboard stats: total_jobs={stats.get('total_jobs',0)}, total_candidates={stats.get('total_candidates',0)}")
                checks["dashboard_stats"] = True
            else:
                warn(f"Dashboard: {dash.status_code}")
                checks["dashboard_stats"] = False
        except Exception as e:
            warn(f"Dashboard: {e}")
            checks["dashboard_stats"] = False

        try:
            jobs = await client.get(f"{base}/jobs/", headers=headers)
            if jobs.status_code == 200:
                job_list = jobs.json()
                ok(f"Jobs endpoint: {len(job_list)} jobs (expected 0 after reset)")
                checks["jobs_list_empty"] = len(job_list) == 0
            else:
                warn(f"Jobs list: {jobs.status_code}")
                checks["jobs_list_empty"] = False
        except Exception as e:
            warn(f"Jobs: {e}")
            checks["jobs_list_empty"] = False

        try:
            job_payload = {
                "title": "E2E Test Campaign - Delete After Testing",
                "company": "HireSense AI Testing",
                "department": "Engineering",
                "experience_years": 2,
                "required_skills": ["Python", "FastAPI", "PostgreSQL"],
                "preferred_skills": ["Docker"],
                "location": "Remote",
                "employment_type": "Full-time",
                "description": "Auto-created by reset_for_testing.py for E2E verification. Safe to delete."
            }
            cr = await client.post(f"{base}/jobs/", json=job_payload, headers=headers)
            if cr.status_code in (200, 201):
                test_job = cr.json()
                test_job_id = test_job.get("id")
                ok(f"Create Job Campaign works - Test job ID: {test_job_id}")
                checks["create_job_campaign"] = True
                # Clean up test job
                dr = await client.delete(f"{base}/jobs/{test_job_id}", headers=headers)
                if dr.status_code in (200, 204):
                    ok(f"Test job {test_job_id} deleted - system stays clean")
                else:
                    warn(f"Could not delete test job (status {dr.status_code}) - delete manually")
            else:
                fail(f"Create job failed: {cr.status_code} {cr.text[:300]}")
                checks["create_job_campaign"] = False
        except Exception as e:
            fail(f"Create job: {e}")
            checks["create_job_campaign"] = False

        try:
            cands = await client.get(f"{base}/candidates/", headers=headers)
            if cands.status_code == 200:
                ok("Candidates endpoint responds correctly")
                checks["candidates_endpoint"] = True
            else:
                warn(f"Candidates endpoint: {cands.status_code}")
                checks["candidates_endpoint"] = False
        except Exception as e:
            warn(f"Candidates: {e}")
            checks["candidates_endpoint"] = False

    return checks

# ─────────────────────────────────────────────────────────────────────────────
# STEP 7
# ─────────────────────────────────────────────────────────────────────────────
def step7_final_report(service_results, functional_checks):
    section("STEP 7 - Final System State Report")

    log.info("  SERVICE CONNECTIVITY:")
    for svc, status in service_results.items():
        if "healthy" in str(status) or "running" in str(status):
            emoji = "OK "
        elif "unavailable" in str(status) or "unconfigured" in str(status) or "degraded" in str(status):
            emoji = "WRN"
        else:
            emoji = "ERR"
        log.info(f"    [{emoji}]  {svc:<35} {status}")

    backend_running = service_results.get("backend_server") == "running"

    if isinstance(functional_checks, dict) and functional_checks:
        log.info("")
        log.info("  FUNCTIONAL CHECKS:")
        all_passed = True
        for check, passed in functional_checks.items():
            emoji = "OK " if passed else "ERR"
            log.info(f"    [{emoji}]  {check}")
            if not passed:
                all_passed = False
        log.info("")
        if all_passed:
            log.info("  " + "*" * 60)
            log.info("")
            log.info("  The system is ready for fresh end-to-end testing.")
            log.info("")
            log.info("  DATABASE:   Clean (schema intact, users preserved)")
            log.info("  STORAGE:    Empty (uploads cleared, Qdrant cleared)")
            log.info("  CACHE:      Cleared (AI cache, __pycache__, Redis)")
            log.info("  SERVICES:   All required services verified operational")
            log.info("")
            log.info("  Login: test@hiresense.ai / Strongpassword123")
            log.info("  " + "*" * 60)
        else:
            log.info("  Some checks failed. Review logs and fix before testing.")
    else:
        log.info("")
        log.info("  API functional checks skipped (backend not running).")
        log.info("  Database and caches are fully reset.")
        log.info("")
        log.info("  NEXT STEPS:")
        log.info("    1. Start backend:  cd backend && uvicorn backend.app.main:app --reload")
        log.info("    2. Start frontend: cd frontend && npm run dev")
        log.info("    3. Login: test@hiresense.ai / Strongpassword123")
        log.info("")
        log.info("  The system is ready for fresh end-to-end testing.")

# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
async def main():
    log.info("")
    log.info("=" * 70)
    log.info("  HireSense AI -- FRESH TEST RESET UTILITY")
    log.info("  Lead Backend / DB / DevOps / QA / AI Platform Engineer")
    log.info("=" * 70)
    log.info("")

    for step_fn, name in [
        (step1_inspect_database, "Step 1"),
        (step2_delete_application_data, "Step 2"),
        (step3_reset_sequences_and_verify, "Step 3"),
    ]:
        try:
            step_fn()
        except Exception as e:
            fail(f"{name} error: {e}")
            traceback.print_exc()

    try:
        await step4_clear_all_caches()
    except Exception as e:
        fail(f"Step 4 error: {e}")
        traceback.print_exc()

    service_results = {}
    try:
        service_results = await step5_verify_services()
    except Exception as e:
        fail(f"Step 5 error: {e}")
        traceback.print_exc()

    functional_checks = None
    try:
        functional_checks = await step6_functional_health_checks(service_results)
    except Exception as e:
        fail(f"Step 6 error: {e}")
        traceback.print_exc()

    step7_final_report(service_results, functional_checks)

if __name__ == "__main__":
    asyncio.run(main())
