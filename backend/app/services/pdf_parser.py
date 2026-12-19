"""
PDF Document Processing Service.
Validates PDF signatures, extracts text using PyMuPDF (pymupdf), and optionally
falls back to Tesseract OCR for scanned/image-only PDFs with clear status messages.
"""

from typing import Optional, Tuple

try:
    import pymupdf
except ImportError:  # pragma: no cover
    import fitz as pymupdf

from backend.app.services.ocr_service import extract_text_with_ocr


class ResumeParsingError(Exception):
    """Raised when an uploaded resume document is invalid, corrupted, or unreadable."""


def _validate_pdf_bytes(file_bytes: bytes) -> None:
    if not file_bytes:
        raise ResumeParsingError("The uploaded file is empty (0 bytes).")
    # Check PDF magic header (allow minor leading whitespace/BOM)
    header = file_bytes[:1024]
    if b"%PDF-" not in header:
        raise ResumeParsingError(
            "This file is not a valid PDF document (for example, a text or image file renamed to .pdf)."
        )


def extract_text_from_pdf(file_bytes: bytes) -> Tuple[str, Optional[str]]:
    """
    Extracts text from PDF bytes.
    Returns (extracted_text, optional_ocr_warning).
    Raises ResumeParsingError with a user-friendly message on invalid/corrupted PDFs.
    """
    _validate_pdf_bytes(file_bytes)

    extracted_parts = []
    ocr_warning: Optional[str] = None

    try:
        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    except Exception as exc:
        raise ResumeParsingError(
            "The uploaded PDF file appears to be corrupted or cannot be opened."
        ) from exc

    try:
        if doc.is_encrypted:
            raise ResumeParsingError(
                "This PDF is password-protected. Please upload an unlocked PDF file."
            )
        for page in doc:
            extracted_parts.append(page.get_text("text"))
    except ResumeParsingError:
        raise
    except Exception as exc:
        raise ResumeParsingError(
            "Could not read pages from the PDF file. The document may be damaged."
        ) from exc
    finally:
        doc.close()

    extracted_text = "\n".join(extracted_parts).strip()

    # Optional OCR fallback for scanned/image-based PDFs with very little embedded text
    if len(extracted_text) < 50:
        ocr_text, ocr_warning = extract_text_with_ocr(file_bytes, file_type="pdf")
        if len(ocr_text.strip()) > len(extracted_text):
            extracted_text = ocr_text.strip()

    if not extracted_text:
        base_msg = "No readable text could be found in this PDF."
        if ocr_warning:
            raise ResumeParsingError(f"{base_msg} {ocr_warning}")
        raise ResumeParsingError(f"{base_msg} Please upload a text-based PDF or DOCX resume.")

    return extracted_text, ocr_warning
