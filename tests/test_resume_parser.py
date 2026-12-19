"""Unit tests for PDF extraction, DOCX extraction, and error handling edge cases."""

import io
import pytest
import pymupdf

from backend.app.config import SAMPLE_RESUMES_DIR
from backend.app.services import ocr_service
from backend.app.services.docx_parser import extract_text_from_docx
from backend.app.services.pdf_parser import ResumeParsingError, extract_text_from_pdf


def test_valid_pdf_extraction():
    pdf_path = SAMPLE_RESUMES_DIR / "sample_btech_ai_fresher_ananya.pdf"
    text, _ocr_warn = extract_text_from_pdf(pdf_path.read_bytes())
    assert "Ananya Verma" in text
    assert "Python" in text
    assert "Machine Learning" in text


def test_valid_docx_extraction():
    docx_path = SAMPLE_RESUMES_DIR / "sample_ml_engineer.docx"
    text, ocr_warn = extract_text_from_docx(docx_path.read_bytes())
    assert "Priya Sharma" in text
    assert "XGBoost" in text
    assert ocr_warn is None


def test_empty_pdf_and_docx_raise_friendly_error():
    with pytest.raises(ResumeParsingError, match="empty"):
        extract_text_from_pdf(b"")
    with pytest.raises(ResumeParsingError, match="empty"):
        extract_text_from_docx(b"")


def test_txt_renamed_to_pdf_raises_friendly_error():
    fake_pdf = b"Hello, this is just a plain text file renamed to resume.pdf"
    with pytest.raises(ResumeParsingError, match="not a valid PDF"):
        extract_text_from_pdf(fake_pdf)


def test_corrupted_pdf_raises_friendly_error():
    corrupted = b"%PDF-1.7\nthis is corrupted binary garbage \x00\xff\xfe"
    with pytest.raises(ResumeParsingError) as exc_info:
        extract_text_from_pdf(corrupted)
    assert "Traceback" not in str(exc_info.value)


def test_corrupted_docx_raises_friendly_error():
    with pytest.raises(ResumeParsingError, match="not a valid DOCX"):
        extract_text_from_docx(b"not a zip archive at all")


def test_blank_scanned_pdf_reports_ocr_unavailable_gracefully(monkeypatch):
    # Create a valid PDF page with NO embedded text (simulates scanned image PDF)
    doc = pymupdf.open()
    doc.new_page()
    pdf_bytes = doc.tobytes()
    doc.close()

    monkeypatch.setattr(ocr_service, "get_tesseract_binary", lambda: None)
    with pytest.raises(ResumeParsingError) as exc_info:
        extract_text_from_pdf(pdf_bytes)
    msg = str(exc_info.value).lower()
    assert "no readable text" in msg
    assert "tesseract ocr" in msg
