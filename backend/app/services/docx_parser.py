"""
DOCX Document Processing Service.
Validates ZIP/OOXML signatures and extracts paragraphs and table cells using python-docx.
"""

import io
import zipfile
from typing import Optional, Tuple

import docx

from backend.app.services.pdf_parser import ResumeParsingError


def _validate_docx_bytes(file_bytes: bytes) -> None:
    if not file_bytes:
        raise ResumeParsingError("The uploaded file is empty (0 bytes).")
    if not zipfile.is_zipfile(io.BytesIO(file_bytes)):
        raise ResumeParsingError(
            "This file is not a valid DOCX document. Please save it as a Word .docx file and try again."
        )


def extract_text_from_docx(file_bytes: bytes) -> Tuple[str, Optional[str]]:
    """
    Extracts text from DOCX bytes.
    Returns (extracted_text, None).
    Raises ResumeParsingError with a user-friendly message on invalid/corrupted DOCX files.
    """
    _validate_docx_bytes(file_bytes)

    parts = []
    try:
        document = docx.Document(io.BytesIO(file_bytes))
        for para in document.paragraphs:
            if para.text and para.text.strip():
                parts.append(para.text.strip())
        for table in document.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                if cells:
                    # Deduplicate merged cell text while keeping order
                    deduped = list(dict.fromkeys(cells))
                    parts.append(" | ".join(deduped))
    except Exception as exc:
        raise ResumeParsingError(
            "The uploaded DOCX file appears to be corrupted or unreadable."
        ) from exc

    extracted_text = "\n".join(parts).strip()
    if not extracted_text:
        raise ResumeParsingError("The uploaded DOCX document does not contain any readable text.")

    return extracted_text, None
