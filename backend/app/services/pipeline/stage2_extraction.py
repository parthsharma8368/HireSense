"""
Stage 2: Text Extraction & OCR Validation Service

Extracts plain text from PDF and DOCX files.
Evaluates text quality and computes an OCR confidence score (0.0 to 1.0).
Prevents truncated or unreadable text from entering the AI pipeline.
"""
import logging
from typing import Tuple, Dict, Any, Optional
from backend.app.services.parser import (
    extract_text,
    extract_text_from_bytes,
    extract_contact_info_fallback,
    clean_extracted_text,
)

logger = logging.getLogger(__name__)


def extract_and_validate_resume_text(
    file_bytes: Optional[bytes] = None,
    file_path: Optional[str] = None,
    filename: str = "resume.pdf"
) -> Tuple[str, float, Dict[str, Any]]:
    """
    Extracts plain text and calculates OCR quality metrics.
    
    Returns:
        Tuple[raw_text, ocr_quality_score, contact_fallback_dict]
    """
    if file_bytes:
        raw_text = extract_text_from_bytes(file_bytes, filename)
    elif file_path:
        raw_text = extract_text(file_path)
    else:
        raise ValueError("Either file_bytes or file_path must be provided for text extraction.")

    clean_text = clean_extracted_text(raw_text or "")

    # Calculate OCR quality score
    char_count = len(clean_text)
    if char_count == 0:
        ocr_quality = 0.0
    elif char_count < 100:
        ocr_quality = 0.4
    else:
        # Check ratio of readable alphanumeric characters to total symbols
        alpha_count = sum(1 for c in clean_text if c.isalnum() or c.isspace())
        ocr_quality = round(min(alpha_count / max(char_count, 1), 1.0), 2)

    contact_fallback = extract_contact_info_fallback(clean_text)

    logger.info(f"[Stage2 Extraction] Extracted {char_count} chars. OCR Quality Score: {ocr_quality}")
    return clean_text, ocr_quality, contact_fallback

