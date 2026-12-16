"""Hardened FastAPI service preserving `/extract-resume` with safe upload handling."""

from __future__ import annotations

import os
import tempfile
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile

from resume_ocr.core.config import DEFAULT_MAX_FILE_SIZE_MB, ExtractionConfig
from resume_ocr.core.exceptions import ExitCode
from resume_ocr.core.extractor import ResumeExtractor

app = FastAPI(title="Resume-OCR API", version="0.2.0")

_MAX_UPLOAD_BYTES = int(
    float(os.environ.get("RESUME_OCR_MAX_SIZE_MB", str(DEFAULT_MAX_FILE_SIZE_MB))) * 1024 * 1024
)
_CHUNK_SIZE = 1024 * 256


async def _save_validated_upload(file: UploadFile, temp_dir: Path) -> Path:
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files allowed")

    safe_temp_path = temp_dir / f"{uuid.uuid4().hex}.pdf"
    total_bytes = 0

    with safe_temp_path.open("wb") as handle:
        while True:
            chunk = await file.read(_CHUNK_SIZE)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > _MAX_UPLOAD_BYTES:
                raise HTTPException(status_code=413, detail="Uploaded PDF exceeds size limit")
            handle.write(chunk)

    if total_bytes == 0:
        raise HTTPException(status_code=400, detail="Uploaded PDF file is empty")

    return safe_temp_path


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/extract-resume")
async def extract_resume(file: UploadFile = File(...)) -> dict[str, str]:  # noqa: B008
    """Extract text from an uploaded PDF resume (backwards-compatible response)."""
    with tempfile.TemporaryDirectory(prefix="resume_ocr_api_") as tmp:
        temp_pdf = await _save_validated_upload(file, Path(tmp))
        extractor = ResumeExtractor(
            ExtractionConfig(dpi=300, language="eng", output_format="txt", mode="ocr")
        )
        result, exit_code = extractor.extract(temp_pdf)

    if exit_code == ExitCode.INVALID_INPUT:
        detail = "; ".join(err.message for err in result.errors) or "Invalid PDF upload"
        raise HTTPException(status_code=400, detail=detail)
    if exit_code not in {ExitCode.SUCCESS, ExitCode.PARTIAL_SUCCESS}:
        detail = "; ".join(err.message for err in result.errors) or "OCR extraction failed"
        raise HTTPException(status_code=500, detail=detail)

    text = "".join(f"\n--- Page {page.page} ---\n{page.text}" for page in result.extracted_text)
    return {"text": text}


@app.post("/extract-resume/structured")
async def extract_resume_structured(
    file: UploadFile = File(...),  # noqa: B008
    mode: str = "auto",
    dpi: int = 300,
    language: str = "eng",
) -> dict[str, Any]:
    """Extract structured JSON from an uploaded PDF resume."""
    try:
        config = ExtractionConfig(
            dpi=dpi,
            language=language,
            output_format="json",
            mode=mode,  # type: ignore[arg-type]
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    with tempfile.TemporaryDirectory(prefix="resume_ocr_api_") as tmp:
        temp_pdf = await _save_validated_upload(file, Path(tmp))
        result, exit_code = ResumeExtractor(config).extract(temp_pdf)

    if exit_code == ExitCode.INVALID_INPUT:
        detail = "; ".join(err.message for err in result.errors) or "Invalid PDF upload"
        raise HTTPException(status_code=400, detail=detail)
    if exit_code not in {ExitCode.SUCCESS, ExitCode.PARTIAL_SUCCESS}:
        detail = "; ".join(err.message for err in result.errors) or "OCR extraction failed"
        raise HTTPException(status_code=500, detail=detail)

    return result.model_dump()
