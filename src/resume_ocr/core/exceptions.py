"""Typed domain exceptions and consistent CLI exit codes."""

from __future__ import annotations

from enum import IntEnum


class ExitCode(IntEnum):
    """Standard process exit codes returned by the Resume-OCR CLI."""

    SUCCESS = 0
    INVALID_INPUT = 2
    PARTIAL_SUCCESS = 3
    DEPENDENCY_ERROR = 4
    PROCESSING_ERROR = 5


class ResumeOCRError(Exception):
    """Base exception for all Resume-OCR errors."""

    exit_code: ExitCode = ExitCode.PROCESSING_ERROR
    default_code: str = "PROCESSING_ERROR"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.code = code or self.default_code


class InvalidInputError(ResumeOCRError):
    """Raised when input paths, files, limits, or arguments are invalid."""

    exit_code = ExitCode.INVALID_INPUT
    default_code = "INVALID_INPUT"


class DependencyError(ResumeOCRError):
    """Raised when required local OCR or PDF system tools are missing."""

    exit_code = ExitCode.DEPENDENCY_ERROR
    default_code = "DEPENDENCY_ERROR"


class TesseractNotFoundError(DependencyError):
    """Raised when the Tesseract OCR binary cannot be located."""

    default_code = "TESSERACT_NOT_FOUND"


class LanguagePackNotFoundError(DependencyError):
    """Raised when requested Tesseract language data is unavailable."""

    default_code = "LANGUAGE_PACK_NOT_FOUND"


class RasterizerNotAvailableError(DependencyError):
    """Raised when neither Poppler nor pypdfium2 is available to render PDF pages."""

    default_code = "RASTERIZER_NOT_AVAILABLE"


class ProcessingError(ResumeOCRError):
    """Raised when PDF parsing or OCR execution fails."""

    exit_code = ExitCode.PROCESSING_ERROR
    default_code = "PROCESSING_ERROR"


class CorruptedPDFError(ProcessingError):
    """Raised when the PDF structure is malformed or unreadable."""

    default_code = "CORRUPTED_PDF"


class EncryptedPDFError(ProcessingError):
    """Raised when a PDF is password-protected or encrypted."""

    default_code = "ENCRYPTED_PDF"


class EmptyPDFError(ProcessingError):
    """Raised when a PDF contains zero pages."""

    default_code = "EMPTY_PDF"


class OCRTimeoutError(ProcessingError):
    """Raised when Tesseract OCR exceeds the configured per-page timeout."""

    default_code = "OCR_TIMEOUT"
