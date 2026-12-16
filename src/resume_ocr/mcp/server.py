"""MCP stdio server exposing Resume-OCR tools via the official Python MCP SDK."""

from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

from resume_ocr.core.config import ExtractionConfig
from resume_ocr.core.exceptions import ResumeOCRError
from resume_ocr.core.extractor import ResumeExtractor
from resume_ocr.core.image_processor import find_tesseract_cmd, get_installed_languages
from resume_ocr.core.models import ExtractionErrorItem, ExtractionResult
from resume_ocr.core.pdf_processor import check_poppler_available, check_pypdfium2_available


def extract_pdf_text(
    pdf_path: str,
    dpi: int = 300,
    language: str = "eng",
    output_format: str = "json",
    page_range: str | None = None,
    mode: str = "ocr",
) -> dict[str, Any]:
    """Extract text page-by-page from a local PDF file using Resume-OCR.

    Args:
        pdf_path: Path to the local PDF file to process.
        dpi: Rasterization DPI for OCR (72-600, default 300).
        language: Tesseract language pack code(s), e.g. 'eng' or 'eng+fra'.
        output_format: Result format metadata ('json', 'txt', or 'md').
        page_range: Optional 1-based page selection, e.g. '1', '1-3', or '1-3,5'.
        mode: Extraction mode: 'ocr' (default), 'auto' (digital + OCR), or 'text'.
    """
    try:
        config = ExtractionConfig(
            dpi=dpi,
            language=language,
            output_format=output_format,  # type: ignore[arg-type]
            page_range=page_range,
            mode=mode,  # type: ignore[arg-type]
        )
    except ValidationError as exc:
        err = ExtractionResult(
            status="invalid_input",
            input_file=pdf_path,
            errors=[ExtractionErrorItem(page=None, code="INVALID_CONFIG", message=str(exc))],
        )
        return err.model_dump()

    result, _exit_code = ResumeExtractor(config).extract(pdf_path)
    return result.model_dump()


def check_ocr_environment(language: str = "eng") -> dict[str, Any]:
    """Check whether Tesseract OCR, language packs, and PDF rasterizers are ready."""
    tesseract_cmd = find_tesseract_cmd()
    installed_langs: list[str] = []
    if tesseract_cmd:
        try:
            installed_langs = get_installed_languages(tesseract_cmd)
        except ResumeOCRError:
            installed_langs = []

    requested = [part.strip() for part in language.split("+") if part.strip()]
    missing = (
        [lang for lang in requested if lang not in installed_langs]
        if tesseract_cmd and installed_langs
        else (requested if not tesseract_cmd else [])
    )

    poppler_ok = check_poppler_available()
    pypdfium2_ok = check_pypdfium2_available()
    return {
        "ready_for_ocr": bool(tesseract_cmd and not missing and (poppler_ok or pypdfium2_ok)),
        "ready_for_text_mode": True,
        "tesseract_cmd": tesseract_cmd,
        "installed_languages": installed_langs,
        "missing_languages": missing,
        "rasterizers": {
            "poppler": poppler_ok,
            "pypdfium2": pypdfium2_ok,
        },
    }


def create_mcp_server() -> FastMCP:
    """Create and configure the FastMCP server instance."""
    server = FastMCP("resume-ocr")
    server.tool()(extract_pdf_text)
    server.tool()(check_ocr_environment)
    return server


def main() -> None:
    """Run the Resume-OCR MCP server over stdio transport."""
    server = create_mcp_server()
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
