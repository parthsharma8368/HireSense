"""
HireSense AI — Reusable Supabase Client & Storage Engine

Provides type-safe, initialized Supabase clients and Supabase Storage wrappers.
All credentials are read ONLY from environment variables (SUPABASE_URL,
SUPABASE_PUBLISHABLE_KEY, SUPABASE_SECRET_KEY). Zero hardcoding.
"""
import os
import uuid
import logging
from typing import Optional, Tuple
from supabase import create_client, Client
from backend.app.core.config import settings

logger = logging.getLogger(__name__)

_client_instance: Optional[Client] = None
_admin_client_instance: Optional[Client] = None


class SupabaseConfigError(Exception):
    """Raised when required Supabase environment variables are missing."""
    pass


def get_supabase_client() -> Client:
    """
    Returns a reusable client using the public publishable key.
    Use for client-level/authenticated context operations.
    """
    global _client_instance
    if _client_instance is not None:
        return _client_instance

    url = settings.SUPABASE_URL
    key = settings.SUPABASE_PUBLISHABLE_KEY

    if not url or not key:
        raise SupabaseConfigError(
            "Supabase client initialization failed: SUPABASE_URL or "
            "SUPABASE_PUBLISHABLE_KEY environment variables are missing."
        )

    try:
        _client_instance = create_client(url, key)
        logger.info("Successfully initialized reusable Supabase Client (Publishable)")
        return _client_instance
    except Exception as e:
        logger.error(f"Failed to create Supabase client: {e}")
        raise SupabaseConfigError(f"Supabase client creation failed: {e}") from e


def get_supabase_admin_client() -> Client:
    """
    Returns a reusable admin client using the secret key (service_role).
    Use ONLY in secure backend services for elevated DB/Storage access.
    """
    global _admin_client_instance
    if _admin_client_instance is not None:
        return _admin_client_instance

    url = settings.SUPABASE_URL
    key = settings.SUPABASE_SECRET_KEY

    if not url or not key:
        raise SupabaseConfigError(
            "Supabase admin client initialization failed: SUPABASE_URL or "
            "SUPABASE_SECRET_KEY environment variables are missing."
        )

    try:
        _admin_client_instance = create_client(url, key)
        logger.info("Successfully initialized reusable Supabase Admin Client (Secret)")
        return _admin_client_instance
    except Exception as e:
        logger.error(f"Failed to create Supabase admin client: {e}")
        raise SupabaseConfigError(f"Supabase admin client creation failed: {e}") from e


def ensure_supabase_buckets_exist() -> None:
    """
    Ensures 'resumes' and 'reports' storage buckets exist in Supabase Storage.
    Creates them automatically if missing.
    """
    try:
        admin_client = get_supabase_admin_client()
        existing = [b.name for b in admin_client.storage.list_buckets()]

        if "resumes" not in existing:
            admin_client.storage.create_bucket("resumes", options={"public": True})
            logger.info("Created 'resumes' bucket in Supabase Storage")

        if "reports" not in existing:
            admin_client.storage.create_bucket("reports", options={"public": True})
            logger.info("Created 'reports' bucket in Supabase Storage")

    except Exception as e:
        logger.warning(f"Could not verify/create Supabase Storage buckets: {e}")


def upload_resume_to_supabase(
    file_bytes: bytes,
    original_filename: str,
    campaign_id: int,
    content_type: str = "application/pdf"
) -> Tuple[str, str]:
    """
    Uploads a candidate resume to the Supabase Storage 'resumes' bucket.
    
    Returns:
        Tuple[storage_path, public_url]
    """
    ensure_supabase_buckets_exist()
    admin_client = get_supabase_admin_client()

    _, ext = os.path.splitext(original_filename.lower())
    storage_path = f"campaigns/{campaign_id}/{uuid.uuid4().hex}{ext}"

    try:
        admin_client.storage.from_("resumes").upload(
            file=file_bytes,
            path=storage_path,
            file_options={"content-type": content_type, "x-upsert": "true"}
        )
        public_url = admin_client.storage.from_("resumes").get_public_url(storage_path)
        logger.info(f"Uploaded resume to Supabase Storage: {storage_path}")
        return storage_path, public_url
    except Exception as e:
        logger.error(f"Supabase Storage resume upload failed for {storage_path}: {e}")
        raise e


def create_signed_url_for_resume(storage_path: str, expires_in_seconds: int = 900) -> str:
    """
    Generates a secure, temporary presigned URL for candidate resume access (default 15 minutes).
    """
    try:
        admin_client = get_supabase_admin_client()
        res = admin_client.storage.from_("resumes").create_signed_url(storage_path, expires_in_seconds)
        if isinstance(res, dict) and "signedURL" in res:
            return res["signedURL"]
        return res
    except Exception as e:
        logger.warning(f"Failed to generate signed URL for {storage_path}, falling back to public: {e}")
        return admin_client.storage.from_("resumes").get_public_url(storage_path)



def upload_report_to_supabase(
    file_bytes: bytes,
    filename: str,
    campaign_id: Optional[int] = None,
    content_type: str = "text/csv"
) -> str:
    """
    Uploads a generated recruitment report to the Supabase Storage 'reports' bucket.
    
    Returns:
        public_url of the uploaded report
    """
    ensure_supabase_buckets_exist()
    admin_client = get_supabase_admin_client()

    folder = f"campaign_{campaign_id}" if campaign_id else "global"
    storage_path = f"exports/{folder}/{uuid.uuid4().hex}_{filename}"

    try:
        admin_client.storage.from_("reports").upload(
            file=file_bytes,
            path=storage_path,
            file_options={"content-type": content_type, "x-upsert": "true"}
        )
        public_url = admin_client.storage.from_("reports").get_public_url(storage_path)
        logger.info(f"Uploaded report to Supabase Storage: {storage_path}")
        return public_url
    except Exception as e:
        logger.warning(f"Supabase Storage report upload failed (non-fatal): {e}")
        return ""
