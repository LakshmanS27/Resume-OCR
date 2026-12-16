"""Configuration models and defaults for Resume-OCR."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

DEFAULT_DPI = 300
MIN_DPI = 72
MAX_DPI = 600
DEFAULT_LANGUAGE = "eng"
DEFAULT_MAX_FILE_SIZE_MB = 25.0
DEFAULT_MAX_PAGES = 50
DEFAULT_PAGE_TIMEOUT_SECONDS = 30
DEFAULT_PSM = 3
DEFAULT_OEM = 3
DEFAULT_TEXT_THRESHOLD = 40
MAX_IMAGE_PIXELS = 89_478_485


class ExtractionConfig(BaseModel):
    """Validated runtime configuration for PDF extraction and OCR."""

    dpi: int = Field(default=DEFAULT_DPI, ge=MIN_DPI, le=MAX_DPI)
    language: str = Field(
        default=DEFAULT_LANGUAGE,
        pattern=r"^[A-Za-z0-9_+.-]{1,64}$",
        description="Tesseract language code(s), e.g. 'eng' or 'eng+fra'.",
    )
    output_format: Literal["json", "txt", "md"] = "json"
    mode: Literal["ocr", "auto", "text"] = "ocr"
    rasterizer: Literal["auto", "poppler", "pypdfium2"] = "auto"
    page_range: str | None = None
    overwrite: bool = False
    preprocess: bool = True
    psm: int = Field(default=DEFAULT_PSM, ge=0, le=13)
    oem: int = Field(default=DEFAULT_OEM, ge=0, le=3)
    max_file_size_mb: float = Field(default=DEFAULT_MAX_FILE_SIZE_MB, gt=0.0, le=200.0)
    max_pages: int = Field(default=DEFAULT_MAX_PAGES, ge=1, le=500)
    timeout_seconds: int = Field(default=DEFAULT_PAGE_TIMEOUT_SECONDS, ge=1, le=300)
    text_threshold: int = Field(default=DEFAULT_TEXT_THRESHOLD, ge=1, le=1000)

    @field_validator("output_format", mode="before")
    @classmethod
    def normalize_output_format(cls, value: str) -> str:
        """Normalize format aliases such as 'markdown' to 'md'."""
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized == "markdown":
                return "md"
            return normalized
        return value

    @field_validator("page_range", mode="before")
    @classmethod
    def normalize_page_range(cls, value: str | None) -> str | None:
        """Convert blank page-range strings to None."""
        if value is None:
            return None
        stripped = value.strip()
        return stripped if stripped else None
