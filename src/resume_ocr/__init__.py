"""Resume-OCR: Agent-agnostic PDF and scanned resume OCR package."""

from resume_ocr.core.config import ExtractionConfig
from resume_ocr.core.extractor import ResumeExtractor
from resume_ocr.core.models import ExtractionErrorItem, ExtractionResult, PageResult

__all__ = [
    "ExtractionConfig",
    "ExtractionErrorItem",
    "ExtractionResult",
    "PageResult",
    "ResumeExtractor",
]
__version__ = "0.2.0"
