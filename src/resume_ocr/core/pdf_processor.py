"""PDF validation, metadata inspection, text extraction, and page rasterization."""

from __future__ import annotations

import importlib.util
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pdf2image import convert_from_path
from PIL import Image
from pypdf import PdfReader
from pypdf.errors import PdfReadError, PdfStreamError

from resume_ocr.core.exceptions import (
    CorruptedPDFError,
    EmptyPDFError,
    EncryptedPDFError,
    InvalidInputError,
    RasterizerNotAvailableError,
)

_PAGE_TOKEN_RE = re.compile(r"^(\d+)(?:-(\d+))?$")
_PDF_MAGIC = b"%PDF-"


@dataclass(frozen=True)
class PDFInspection:
    """Validated PDF reader and page count metadata."""

    reader: PdfReader
    total_pages: int


def validate_pdf_file(pdf_path: Path, *, max_file_size_mb: float) -> Path:
    """Validate that the target path is a readable, non-empty PDF within size limits."""
    resolved = pdf_path.expanduser().resolve()
    if not resolved.exists():
        raise InvalidInputError(f"Input PDF not found: {pdf_path}", code="FILE_NOT_FOUND")
    if not resolved.is_file():
        raise InvalidInputError(f"Input path is not a file: {pdf_path}", code="NOT_A_FILE")
    if resolved.suffix.lower() != ".pdf":
        ext_display = resolved.suffix or "<none>"
        raise InvalidInputError(
            f"Unsupported file type '{ext_display}'. Only .pdf files are supported.",
            code="UNSUPPORTED_FILE_TYPE",
        )

    size_bytes = resolved.stat().st_size
    if size_bytes == 0:
        raise CorruptedPDFError("Input PDF file is empty (0 bytes).", code="CORRUPTED_PDF")

    max_bytes = int(max_file_size_mb * 1024 * 1024)
    if size_bytes > max_bytes:
        raise InvalidInputError(
            f"Input PDF size ({size_bytes / (1024 * 1024):.2f} MB) exceeds limit "
            f"of {max_file_size_mb:.2f} MB.",
            code="FILE_TOO_LARGE",
        )

    with resolved.open("rb") as handle:
        header = handle.read(1024)
    if _PDF_MAGIC not in header:
        raise InvalidInputError(
            "File does not contain a valid %PDF- header.",
            code="INVALID_PDF_HEADER",
        )

    return resolved


def inspect_pdf(pdf_path: Path, *, max_pages: int) -> PDFInspection:
    """Open and inspect PDF structure, encryption state, and page count."""
    try:
        reader = PdfReader(str(pdf_path), strict=False)
    except (PdfReadError, PdfStreamError, ValueError, OSError, EOFError) as exc:
        raise CorruptedPDFError(f"Failed to parse PDF structure: {exc}") from exc

    if reader.is_encrypted:
        raise EncryptedPDFError(
            "PDF is encrypted or password-protected. Provide an unencrypted PDF.",
        )

    try:
        total_pages = len(reader.pages)
    except (PdfReadError, PdfStreamError, ValueError, OSError) as exc:
        raise CorruptedPDFError(f"Failed to read PDF pages: {exc}") from exc

    if total_pages == 0:
        raise EmptyPDFError("PDF contains zero pages.")
    if total_pages > max_pages:
        raise InvalidInputError(
            f"PDF has {total_pages} pages, exceeding configured maximum of {max_pages}.",
            code="PAGE_LIMIT_EXCEEDED",
        )

    return PDFInspection(reader=reader, total_pages=total_pages)


def parse_page_range(page_range: str | None, total_pages: int) -> list[int]:
    """Parse a 1-based page range expression like '1-3,5' into sorted unique page numbers."""
    if page_range is None:
        return list(range(1, total_pages + 1))

    selected: set[int] = set()
    for raw_token in page_range.split(","):
        token = raw_token.strip()
        if not token:
            raise InvalidInputError(
                f"Invalid empty token in page range '{page_range}'.",
                code="INVALID_PAGE_RANGE",
            )
        match = _PAGE_TOKEN_RE.fullmatch(token)
        if not match:
            raise InvalidInputError(
                f"Invalid page range syntax '{token}'. Expected forms like '1', '1-3', or '1-3,5'.",
                code="INVALID_PAGE_RANGE",
            )
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) is not None else start
        if start < 1 or end < start or end > total_pages:
            raise InvalidInputError(
                f"Page range '{token}' is out of bounds for {total_pages}-page document.",
                code="INVALID_PAGE_RANGE",
            )
        selected.update(range(start, end + 1))

    if not selected:
        raise InvalidInputError("No pages selected.", code="INVALID_PAGE_RANGE")

    return sorted(selected)


def extract_page_digital_text(reader: PdfReader, page_num: int) -> str:
    """Extract embedded text from a 1-based page if present."""
    try:
        return reader.pages[page_num - 1].extract_text() or ""
    except Exception:
        return ""


def check_poppler_available() -> bool:
    """Return True when Poppler's pdftoppm binary is on PATH."""
    return shutil.which("pdftoppm") is not None


def check_pypdfium2_available() -> bool:
    """Return True when the pypdfium2 Python package is importable."""
    return importlib.util.find_spec("pypdfium2") is not None


def _resolve_rasterizer(
    requested: Literal["auto", "poppler", "pypdfium2"],
) -> Literal["poppler", "pypdfium2"]:
    if requested == "poppler":
        if not check_poppler_available():
            raise RasterizerNotAvailableError(
                "Poppler ('pdftoppm') is not installed or not on PATH.",
            )
        return "poppler"

    if requested == "pypdfium2":
        if not check_pypdfium2_available():
            raise RasterizerNotAvailableError("pypdfium2 package is not installed.")
        return "pypdfium2"

    if check_poppler_available():
        return "poppler"
    if check_pypdfium2_available():
        return "pypdfium2"
    raise RasterizerNotAvailableError(
        "No PDF rasterizer is available. Install 'poppler-utils' or 'pypdfium2'.",
    )


def rasterize_page(
    pdf_path: Path,
    page_num: int,
    *,
    dpi: int,
    rasterizer: Literal["auto", "poppler", "pypdfium2"] = "auto",
) -> Image.Image:
    """Render a single 1-based PDF page into a PIL Image at the requested DPI."""
    backend = _resolve_rasterizer(rasterizer)

    if backend == "poppler":
        try:
            images = convert_from_path(
                str(pdf_path),
                dpi=dpi,
                first_page=page_num,
                last_page=page_num,
                fmt="png",
            )
        except Exception as exc:
            raise CorruptedPDFError(
                f"Poppler failed to rasterize page {page_num}: {exc}",
            ) from exc
        if not images:
            raise CorruptedPDFError(f"Poppler returned no image for page {page_num}.")
        page_img = images[0].copy()
        for img in images:
            img.close()
        return page_img

    import pypdfium2 as pdfium  # noqa: PLC0415

    scale = dpi / 72.0
    doc = None
    page = None
    bitmap = None
    try:
        doc = pdfium.PdfDocument(str(pdf_path))
        page = doc[page_num - 1]
        bitmap = page.render(scale=scale)
        pil_image = bitmap.to_pil()
        result: Image.Image = pil_image.copy()
        pil_image.close()
        return result
    except Exception as exc:
        raise CorruptedPDFError(
            f"pypdfium2 failed to rasterize page {page_num}: {exc}",
        ) from exc
    finally:
        if bitmap is not None:
            bitmap.close()
        if page is not None:
            page.close()
        if doc is not None:
            doc.close()
