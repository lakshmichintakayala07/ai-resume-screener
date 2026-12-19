"""
Optional OCR Service using Tesseract OCR (pytesseract + PyMuPDF image rendering).
Never crashes when Tesseract is absent — instead returns a clear, user-friendly
message so the app can continue with normal PDF text extraction.
"""

import io
import os
import shutil
from typing import Optional, Tuple

from backend.app.config import TESSERACT_CMD

try:
    import pymupdf
except ImportError:  # pragma: no cover - fallback for older PyMuPDF releases
    import fitz as pymupdf

try:
    import pytesseract
    from PIL import Image
    HAS_PYTESSERACT = True
except ImportError:
    HAS_PYTESSERACT = False


def get_tesseract_binary() -> Optional[str]:
    """Finds the Tesseract executable if configured or available on PATH."""
    if TESSERACT_CMD and os.path.exists(TESSERACT_CMD):
        return TESSERACT_CMD
    found = shutil.which("tesseract")
    if found:
        return found
    common_windows = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for path in common_windows:
        if os.path.exists(path):
            return path
    return None


def is_ocr_available() -> bool:
    return HAS_PYTESSERACT and get_tesseract_binary() is not None


def extract_text_with_ocr(file_bytes: bytes, file_type: str = "pdf") -> Tuple[str, Optional[str]]:
    """
    Attempts OCR text extraction for scanned PDFs/images.
    Returns (extracted_text, warning_message_or_none).
    """
    if not HAS_PYTESSERACT:
        return (
            "",
            "OCR is unavailable because pytesseract or Pillow is not installed. Continuing with normal text extraction.",
        )

    binary = get_tesseract_binary()
    if not binary:
        return (
            "",
            "Tesseract OCR is not installed on this system, so scanned pages could not be OCR-processed. "
            "Continuing with normal PDF text extraction.",
        )

    pytesseract.pytesseract.tesseract_cmd = binary
    ocr_text = ""
    try:
        if file_type == "pdf":
            doc = pymupdf.open(stream=file_bytes, filetype="pdf")
            try:
                for page in doc:
                    pix = page.get_pixmap(dpi=150)
                    img = Image.open(io.BytesIO(pix.tobytes("png")))
                    ocr_text += pytesseract.image_to_string(img) + "\n"
            finally:
                doc.close()
        else:
            img = Image.open(io.BytesIO(file_bytes))
            ocr_text = pytesseract.image_to_string(img)
        return ocr_text.strip(), None
    except Exception:
        return (
            "",
            "OCR processing failed for this document. Continuing with normal PDF text extraction.",
        )
