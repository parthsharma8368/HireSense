import re
import os
import fitz  # PyMuPDF
import docx

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts plain text from a PDF file using PyMuPDF (fitz).
    """
    try:
        text = ""
        with fitz.open(pdf_path) as doc:
            for page in doc:
                text += page.get_text()
        return text
    except Exception as e:
        raise Exception(f"Failed to parse PDF using PyMuPDF: {e}")

def extract_text_from_docx(docx_path: str) -> str:
    """
    Extracts plain text from a Word Document (.docx) using python-docx.
    """
    try:
        doc = docx.Document(docx_path)
        full_text = []
        for para in doc.paragraphs:
            full_text.append(para.text)
        return "\n".join(full_text)
    except Exception as e:
        raise Exception(f"Failed to parse Word Document: {e}")

def extract_text(file_path: str) -> str:
    """
    Determines file extension and extracts text accordingly.
    """
    _, ext = os.path.splitext(file_path.lower())
    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext in [".docx", ".doc"]:
        return extract_text_from_docx(file_path)
    else:
        raise ValueError(f"Unsupported file format: {ext}")

def extract_contact_info_fallback(text: str) -> dict:
    """
    Simple regex-based fallback to extract basic contact details from raw text.
    """
    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    # Match standard international or local phone numbers
    phone_pattern = r'\+?\d[\d\- \(\)]{8,14}\d'
    
    email_match = re.search(email_pattern, text)
    phone_match = re.search(phone_pattern, text)
    
    email = email_match.group(0) if email_match else None
    phone = phone_match.group(0) if phone_match else None
    
    return {
        "email": email,
        "phone": phone
    }
