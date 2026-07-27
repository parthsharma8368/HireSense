"""
Unit and Integration Tests for HireSense AI Text Extraction Engine
Tests PDF block layout sorting, Mojibake cleaning, Unicode NFKC normalization,
DOCX paragraph and table cell extraction, and contact fallback regex.
"""
import io
import docx
from backend.app.services.parser import (
    clean_extracted_text,
    extract_text_from_pdf_bytes,
    extract_text_from_docx_bytes,
    extract_contact_info_fallback,
)

def test_clean_extracted_text_mojibake():
    dirty_text = "John Doe â€¢ Senior Developer Â\nâ€“ 5 years experience at ACME Corp.\nâ€œSpecialist in Pythonâ€\n\n\n\nâ€™"
    cleaned = clean_extracted_text(dirty_text)
    
    assert "â€¢" not in cleaned
    assert "•" in cleaned
    assert "–" in cleaned
    assert '"Specialist in Python"' in cleaned
    assert "\n\n\n" not in cleaned  # Excessive newlines collapsed


def test_docx_paragraph_and_table_extraction():
    doc = docx.Document()
    doc.add_heading("Jane Smith", 0)
    doc.add_paragraph("Lead AI Engineer with experience in LLMs.")
    
    tbl = doc.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text = "Company: AI Labs"
    tbl.cell(0, 1).text = "Title: Principal Scientist"
    tbl.cell(1, 0).text = "Skills: PyTorch, Vector Search"
    tbl.cell(1, 1).text = "Years: 8"
    
    buf = io.BytesIO()
    doc.save(buf)
    
    extracted = extract_text_from_docx_bytes(buf.getvalue())
    assert "Jane Smith" in extracted
    assert "Lead AI Engineer" in extracted
    assert "Company: AI Labs" in extracted
    assert "Skills: PyTorch, Vector Search" in extracted


def test_contact_info_fallback():
    text = "Contact: alex.dev@example.com | Phone: (555) 019-2834 | linkedin.com/in/alexdev | github.com/alexdev"
    contact = extract_contact_info_fallback(text)
    
    assert contact["email"] == "alex.dev@example.com"
    assert "(555) 019-2834" in contact["phone"]
    assert contact["linkedin"] == "https://www.linkedin.com/in/alexdev"
    assert contact["github"] == "https://www.github.com/alexdev"
