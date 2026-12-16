"""Backwards-compatible module preserving `pdf_to_text_with_ocr` API."""

from __future__ import annotations

import os
from pathlib import Path

from resume_ocr.core.config import ExtractionConfig
from resume_ocr.core.exceptions import ExitCode
from resume_ocr.core.extractor import ResumeExtractor
from resume_ocr.core.image_processor import find_tesseract_cmd

TESSERACT_CMD_PATH = find_tesseract_cmd() or "/usr/bin/tesseract"


def pdf_to_text_with_ocr(pdf_file_path: str) -> str:
    """Extract text from a PDF at 300 DPI using Tesseract OCR (legacy API).

    Raises:
        RuntimeError: If the file does not exist or OCR extraction fails.
    """
    if not os.path.exists(pdf_file_path):
        raise RuntimeError(f"PDF not found: {pdf_file_path}")

    extractor = ResumeExtractor(
        ExtractionConfig(dpi=300, language="eng", output_format="txt", mode="ocr")
    )
    result, exit_code = extractor.extract(Path(pdf_file_path))

    if exit_code not in {ExitCode.SUCCESS, ExitCode.PARTIAL_SUCCESS}:
        detail = "; ".join(err.message for err in result.errors) or "Unknown OCR error"
        raise RuntimeError(detail)

    return "".join(f"\n--- Page {page.page} ---\n{page.text}" for page in result.extracted_text)
