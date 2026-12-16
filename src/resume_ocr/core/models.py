"""Structured Pydantic output models for Resume-OCR."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

ExtractionStatus = Literal["success", "partial_success", "invalid_input", "error"]
PageExtractionMethod = Literal["ocr", "pdf_text"]


class PageResult(BaseModel):
    """Extracted text and metadata for a single PDF page."""

    page: int = Field(ge=1, description="1-based page number.")
    text: str = Field(description="Cleaned text extracted from the page.")
    method: PageExtractionMethod = Field(
        default="ocr",
        description="Extraction method used for this page ('ocr' or 'pdf_text').",
    )
    char_count: int = Field(default=0, ge=0, description="Character count of extracted text.")


class ExtractionErrorItem(BaseModel):
    """Structured error detail for failed extraction or per-page errors."""

    page: int | None = Field(
        default=None,
        ge=1,
        description="1-based page number if page-specific, or null for document-level errors.",
    )
    code: str = Field(description="Machine-readable error identifier.")
    message: str = Field(description="Human-readable diagnostic message.")


class ExtractionResult(BaseModel):
    """Canonical machine-readable output contract for Resume-OCR."""

    status: ExtractionStatus = Field(
        description=(
            "Overall extraction status: 'success', 'partial_success', "
            "'invalid_input', or 'error'."
        )
    )
    input_file: str = Field(description="Input PDF filename (sanitized basename).")
    total_pages: int = Field(default=0, ge=0, description="Total pages in the input PDF.")
    processed_pages: int = Field(
        default=0,
        ge=0,
        description="Number of pages successfully extracted.",
    )
    output_format: Literal["json", "txt", "md"] = Field(
        default="json",
        description="Requested output format.",
    )
    mode: Literal["ocr", "auto", "text"] = Field(
        default="ocr",
        description="Extraction mode used.",
    )
    dpi: int = Field(default=300, ge=72, le=600, description="Rasterization DPI used for OCR.")
    language: str = Field(default="eng", description="Tesseract language code(s).")
    extracted_text: list[PageResult] = Field(
        default_factory=list,
        description="Ordered list of extracted page results.",
    )
    output_files: list[str] = Field(
        default_factory=list,
        description="Paths to written output files, if an output destination was provided.",
    )
    errors: list[ExtractionErrorItem] = Field(
        default_factory=list,
        description="List of document-level or page-level errors.",
    )
