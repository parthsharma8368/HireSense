"""
Re-Score All Existing Candidates Using the New 9-Component Deterministic Engine.

Run from project root:
  cd "HireSense AI"
  source backend/.venv/bin/activate
  python backend/re_score_existing.py

This script:
1. Loads all candidates from the database
2. For each candidate, fetches or re-parses the job's _parsed_requirements
3. Runs the new deterministic scoring engine on each candidate's stored data
4. Persists the new score, match_details, and candidate_profile to the DB
"""
import os
import sys
import asyncio
import logging

# Ensure backend/ is on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Load .env manually
env_path = os.path.join(os.path.dirname(__file__), "..", ".env")
if os.path.exists(env_path):
    with open(env_path) as _f:
        for _line in _f:
            _line = _line.strip()
            if "=" in _line and not _line.startswith("#"):
                _k, _v = _line.split("=", 1)
                os.environ.setdefault(_k.strip(), _v.strip())

from backend.app.core.database import SessionLocal
from backend.app.models.candidate import Candidate
from backend.app.models.job import Job
from backend.app.models.ai_generation_log import AIGenerationLog
from backend.app.services.pipeline.stage4_scoring import compute_candidate_scoring_and_confidence
from backend.app.services.ai_parser import parse_job_description_with_llm

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger("re_score")


async def ensure_jd_parsed(db, job: Job) -> Job:
    """Parse and cache _parsed_requirements for jobs that don't have it yet."""
    if job.custom_weightage and "_parsed_requirements" in job.custom_weightage:
        pr = job.custom_weightage["_parsed_requirements"]
        if pr and pr.get("domain") and pr.get("required_skills"):
            logger.info(f"  JD already parsed for job '{job.title}' — using cached version")
            return job

    logger.info(f"  Parsing JD for job '{job.title}'...")
    try:
        description = job.description or job.title or ""
        parsed_jd = await parse_job_description_with_llm(description)

        # Populate from job.required_skills if LLM returned empty skills
        if not parsed_jd.get("required_skills") and job.required_skills:
            parsed_jd["required_skills"] = list(job.required_skills)

        if not job.custom_weightage:
            job.custom_weightage = {}
        job.custom_weightage["_parsed_requirements"] = parsed_jd

        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(job, "custom_weightage")
        db.add(job)
        db.commit()
        db.refresh(job)

        domain = parsed_jd.get("domain", "Unknown")
        skills = parsed_jd.get("required_skills", [])
        logger.info(f"  JD parsed for '{job.title}' → domain='{domain}', {len(skills)} required skills")
    except Exception as e:
        logger.warning(f"  JD parsing failed for job '{job.title}': {e}. Will use fallback.")

    return job


def build_parsed_data_from_candidate(cand: Candidate, gen_log=None) -> dict:
    """Build parsed_data dict from the best available source."""
    if gen_log and gen_log.response_json:
        pd = dict(gen_log.response_json)
        # Make sure match_details is present
        if "match_details" not in pd:
            pd["match_details"] = cand.match_details or {}
        return pd

    # Fallback: reconstruct from ORM fields
    return {
        "full_name": cand.full_name,
        "email": cand.email,
        "summary": cand.summary,
        "detected_domain": (cand.match_details or {}).get("detected_domain", ""),
        "education": cand.education or [],
        "experience": cand.experience or [],
        "internships": [],
        "projects": cand.projects or [],
        "skills": cand.skills or [],
        "certifications": cand.certifications or [],
        "match_details": cand.match_details or {},
        "candidate_profile": cand.candidate_profile or {},
    }


async def re_score_all():
    db = SessionLocal()
    try:
        candidates = db.query(Candidate).all()
        logger.info(f"Found {len(candidates)} candidates to re-score.")

        # Pre-cache all jobs and ensure their JDs are parsed
        job_map: dict[int, Job] = {}
        for cand in candidates:
            if cand.campaign_id and cand.campaign_id not in job_map:
                job = db.query(Job).filter(Job.id == cand.campaign_id).first()
                if job:
                    job = await ensure_jd_parsed(db, job)
                    job_map[cand.campaign_id] = job

        # Re-score each candidate
        updated = 0
        skipped = 0
        score_distribution = {}

        for cand in candidates:
            job = job_map.get(cand.campaign_id)
            if not job:
                logger.warning(f"  Skipping {cand.full_name} — no job found for campaign_id={cand.campaign_id}")
                skipped += 1
                continue

            # Get best available parsed data
            gen_log = (
                db.query(AIGenerationLog)
                .filter(AIGenerationLog.candidate_id == cand.id)
                .order_by(AIGenerationLog.created_at.desc())
                .first()
            )
            parsed_data = build_parsed_data_from_candidate(cand, gen_log)
            ocr_quality = (cand.confidence_metrics or {}).get("ocr_quality_score", 1.0)

            # Compute new deterministic score
            overall_score, m_details, profile, confidence_metrics = compute_candidate_scoring_and_confidence(
                candidate=cand,
                job=job,
                parsed_data=parsed_data,
                ocr_quality=ocr_quality,
            )

            old_score = cand.score or 0

            # Persist updated fields
            cand.score = overall_score
            cand.match_details = m_details
            cand.candidate_profile = profile
            cand.confidence_metrics = confidence_metrics
            db.add(cand)

            # Track distribution
            bucket = round(overall_score / 10) * 10
            score_distribution[bucket] = score_distribution.get(bucket, 0) + 1

            tenth = profile.get("report", {}).get("tenth_percentage", "N/A")
            twelfth = profile.get("report", {}).get("twelfth_percentage", "N/A")
            cgpa = profile.get("report", {}).get("cgpa", "N/A")
            detected = m_details.get("detected_domain", "?")
            hiring = m_details.get("hiring_recommendation", "?")

            logger.info(
                f"  [{cand.id}] {cand.full_name}: {old_score:.1f}% → {overall_score:.1f}% | "
                f"domain={detected} | rec={hiring} | CGPA={cgpa} | 10th={tenth} | 12th={twelfth}"
            )
            updated += 1

        db.commit()
        logger.info(f"\n✅ Re-scoring complete: {updated} updated, {skipped} skipped")
        logger.info(f"Score distribution: { {f'{k}-{k+9}%': v for k, v in sorted(score_distribution.items())} }")

    except Exception as e:
        db.rollback()
        logger.error(f"Re-scoring FAILED: {e}", exc_info=True)
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(re_score_all())
