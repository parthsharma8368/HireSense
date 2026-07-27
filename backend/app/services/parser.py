import re
import os
import io
import unicodedata
import logging
import fitz  # PyMuPDF
import docx

logger = logging.getLogger(__name__)

def clean_extracted_text(text: str) -> str:
    """
    Sanitizes and normalizes raw text extracted from documents:
    - Fixes UTF-8 Mojibake / Latin-1 encoding corruption (e.g. â€¢ -> •, Â -> ' ')
    - Normalizes Unicode representations via NFKC
    - Replaces ligatures (fi -> fi, fl -> fl)
    - Replaces non-standard whitespace (\xa0, \t) with single space
    - Preserves paragraph linebreaks (\n\n) while stripping excess blank lines
    """
    if not text:
        return ""
    
    # Common UTF-8 / Latin-1 Mojibake replacements
    mojibake = {
        'â€¢': '•', 'â€“': '–', 'â€”': '—', 'â€': '"', 'â€™': "'", 'â€˜': "'",
        'â€œ': '"', 'Â': ' ', '\xa0': ' ', '\x0c': '\n', '\x00': '',
        'Ã©': 'é', 'Ã ': 'à', 'Ã¨': 'è', 'Ã§': 'ç', 'Ã´': 'ô', 'Ãª': 'ê',
        'Ã¯': 'ï', 'Ã®': 'î', 'Ã«': 'ë', 'Ã¤': 'ä', 'Ã¶': 'ö', 'Ã¼': 'ü'
    }
    # Sort keys by length descending to prevent shorter prefix replacements (e.g. 'â€' matching inside 'â€œ')
    for bad, good in sorted(mojibake.items(), key=lambda x: len(x[0]), reverse=True):
        text = text.replace(bad, good)

        
    # Unicode NFKC normalization
    text = unicodedata.normalize('NFKC', text)
    
    # Common typographic ligatures
    ligatures = {
        'ﬁ': 'fi', 'ﬂ': 'fl', 'æ': 'ae', 'œ': 'oe', 'Ĳ': 'IJ', 'ĳ': 'ij'
    }
    for lig, replacement in ligatures.items():
        text = text.replace(lig, replacement)
        
    # Normalize line breaks and spaces
    lines = text.splitlines()
    cleaned_lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in lines]
    
    # Join lines and collapse 3+ consecutive newlines to double newlines
    joined = '\n'.join(cleaned_lines)
    cleaned_text = re.sub(r'\n{3,}', '\n\n', joined)
    return cleaned_text.strip()


def _perform_ocr_on_fitz_doc(doc: fitz.Document) -> str:
    """
    Renders PDF pages to high-resolution images (300 DPI) and performs Tesseract OCR.
    """
    ocr_lines = []
    try:
        import pytesseract
        from PIL import Image
        for page in doc:
            # 300 DPI zoom factor (300 / 72 = 4.1666)
            zoom = 300 / 72
            mat = fitz.Matrix(zoom, zoom)
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            text = pytesseract.image_to_string(img)
            if text.strip():
                ocr_lines.append(text.strip())
    except Exception as e:
        logger.warning(f"OCR fallback note: {e}")
    return "\n\n".join(ocr_lines)


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """
    Extracts plain text from PDF bytes using PyMuPDF (fitz) with layout-aware block sorting.
    Falls back to high-DPI image OCR parsing if extracted text is below threshold.
    """
    try:
        text_blocks = []
        with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
            for page in doc:
                page_text = page.get_text("text")
                if page_text and len(page_text.strip()) > 30:
                    text_blocks.append(page_text.strip())
                else:
                    blocks = page.get_text("blocks", sort=True)
                    for b in blocks:
                        block_text = b[4].strip() if len(b) > 4 and isinstance(b[4], str) else ""
                        if block_text:
                            text_blocks.append(block_text)
                        
            extracted_text = "\n\n".join(text_blocks)
            
            # OCR fallback for scanned/image PDFs (< 50 characters)
            if len(extracted_text.strip()) < 50:
                ocr_text = _perform_ocr_on_fitz_doc(doc)
                if len(ocr_text.strip()) > len(extracted_text.strip()):
                    extracted_text = ocr_text

        return clean_extracted_text(extracted_text)
    except Exception as e:
        logger.error(f"PDF bytes extraction error: {e}")
        # Try raw decode as fallback
        try:
            return clean_extracted_text(pdf_bytes.decode("utf-8", errors="ignore"))
        except Exception:
            raise Exception(f"Failed to parse PDF bytes: {e}")


def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts plain text from a PDF file path using PyMuPDF with layout-aware block sorting
    and high-resolution OCR fallback for scanned documents.
    """
    try:
        text_blocks = []
        with fitz.open(pdf_path) as doc:
            for page in doc:
                page_text = page.get_text("text")
                if page_text and len(page_text.strip()) > 30:
                    text_blocks.append(page_text.strip())
                else:
                    blocks = page.get_text("blocks", sort=True)
                    for b in blocks:
                        block_text = b[4].strip() if len(b) > 4 and isinstance(b[4], str) else ""
                        if block_text:
                            text_blocks.append(block_text)
                        
            extracted_text = "\n\n".join(text_blocks)
            
            # OCR fallback for scanned/image PDFs
            if len(extracted_text.strip()) < 50:
                ocr_text = _perform_ocr_on_fitz_doc(doc)
                if len(ocr_text.strip()) > len(extracted_text.strip()):
                    extracted_text = ocr_text

        return clean_extracted_text(extracted_text)
    except Exception as e:
        logger.error(f"PDF path extraction error for {pdf_path}: {e}")
        raise Exception(f"Failed to parse PDF using PyMuPDF: {e}")


def extract_text_from_docx_bytes(docx_bytes: bytes) -> str:
    """
    Extracts plain text from Word Document (.docx) bytes using python-docx.
    Extracts both paragraphs and table cells in document flow order.
    """
    try:
        doc = docx.Document(io.BytesIO(docx_bytes))
        full_text = []
        
        # Traverse paragraphs and tables in body order
        for element in doc.element.body:
            if element.tag.endswith('p'):
                p = docx.text.paragraph.Paragraph(element, doc)
                if p.text.strip():
                    full_text.append(p.text.strip())
            elif element.tag.endswith('tbl'):
                tbl = docx.table.Table(element, doc)
                for row in tbl.rows:
                    row_text = []
                    for cell in row.cells:
                        cell_str = cell.text.strip()
                        if cell_str and cell_str not in row_text:
                            row_text.append(cell_str)
                    if row_text:
                        full_text.append(" | ".join(row_text))
                        
        # Fallback if body iteration missed elements
        if not full_text:
            for para in doc.paragraphs:
                if para.text.strip():
                    full_text.append(para.text.strip())
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if row_text:
                        full_text.append(" | ".join(row_text))

        return clean_extracted_text("\n".join(full_text))
    except Exception as e:
        logger.error(f"DOCX bytes extraction error: {e}")
        raise Exception(f"Failed to parse Word Document bytes: {e}")


def extract_text_from_docx(docx_path: str) -> str:
    """
    Extracts plain text from a Word Document (.docx) file path using python-docx.
    Extracts both paragraphs and table cells.
    """
    try:
        with open(docx_path, "rb") as f:
            content = f.read()
        return extract_text_from_docx_bytes(content)
    except Exception as e:
        logger.error(f"DOCX file extraction error for {docx_path}: {e}")
        raise Exception(f"Failed to parse Word Document: {e}")


def extract_text_from_image_bytes(image_bytes: bytes) -> str:
    """
    Extracts text from direct image file bytes (PNG, JPG, TIFF) via Tesseract OCR.
    """
    try:
        import pytesseract
        from PIL import Image
        img = Image.open(io.BytesIO(image_bytes))
        ocr_text = pytesseract.image_to_string(img)
        return clean_extracted_text(ocr_text)
    except Exception as e:
        logger.error(f"Image OCR error: {e}")
        return ""


def extract_text_from_bytes(file_bytes: bytes, filename: str) -> str:
    """
    Extracts text from file bytes based on filename extension.
    Supports PDF, DOCX, DOC, PNG, JPG, JPEG, TXT, MD, RTF.
    """
    _, ext = os.path.splitext(filename.lower())
    if ext == ".pdf":
        try:
            return extract_text_from_pdf_bytes(file_bytes)
        except Exception:
            return clean_extracted_text(file_bytes.decode("utf-8", errors="ignore"))
    elif ext in [".docx", ".doc"]:
        try:
            return extract_text_from_docx_bytes(file_bytes)
        except Exception:
            return clean_extracted_text(file_bytes.decode("utf-8", errors="ignore"))
    elif ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
        return extract_text_from_image_bytes(file_bytes)
    else:
        return clean_extracted_text(file_bytes.decode("utf-8", errors="ignore"))


def extract_text(file_path: str) -> str:
    """
    Determines file extension and extracts text accordingly.
    Supports both disk paths and URLs.
    """
    if file_path.startswith(("http://", "https://")):
        import httpx
        resp = httpx.get(file_path, timeout=30.0)
        resp.raise_for_status()
        return extract_text_from_bytes(resp.content, file_path)

    _, ext = os.path.splitext(file_path.lower())
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        return extract_text_from_docx(file_path)
    elif ext in [".png", ".jpg", ".jpeg", ".tiff", ".bmp"]:
        with open(file_path, "rb") as f:
            return extract_text_from_image_bytes(f.read())
    else:
        with open(file_path, "rb") as f:
            return clean_extracted_text(f.read().decode("utf-8", errors="ignore"))


def extract_contact_info_fallback(text: str) -> dict:
    """
    Regex-based fallback to extract contact details from raw text.
    """
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    phone_pattern = r'(?:\+\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
    linkedin_pattern = r'linkedin\.com/in/[a-zA-Z0-9_-]+'
    github_pattern = r'github\.com/[a-zA-Z0-9_-]+'

    email_match = re.search(email_pattern, text)
    phone_match = re.search(phone_pattern, text)
    linkedin_match = re.search(linkedin_pattern, text, re.IGNORECASE)
    github_match = re.search(github_pattern, text, re.IGNORECASE)

    return {
        "email": email_match.group(0) if email_match else None,
        "phone": phone_match.group(0) if phone_match else None,
        "linkedin": f"https://www.{linkedin_match.group(0)}" if linkedin_match else None,
        "github": f"https://www.{github_match.group(0)}" if github_match else None,
    }

