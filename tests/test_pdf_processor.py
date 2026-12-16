"""Tests for PDF validation, inspection, page range parsing, and rasterization."""

from __future__ import annotations

from pathlib import Path

import pytest

from resume_ocr.core.exceptions import (
    CorruptedPDFError,
    EmptyPDFError,
    EncryptedPDFError,
    InvalidInputError,
)
from resume_ocr.core.pdf_processor import (
    inspect_pdf,
    parse_page_range,
    rasterize_page,
    validate_pdf_file,
)


def test_validate_pdf_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InvalidInputError) as exc:
        validate_pdf_file(tmp_path / "missing.pdf", max_file_size_mb=25.0)
    assert exc.value.code == "FILE_NOT_FOUND"


def test_validate_pdf_rejects_unsupported_extension(tmp_path: Path) -> None:
    txt = tmp_path / "resume.txt"
    txt.write_text("not a pdf", encoding="utf-8")
    with pytest.raises(InvalidInputError) as exc:
        validate_pdf_file(txt, max_file_size_mb=25.0)
    assert exc.value.code == "UNSUPPORTED_FILE_TYPE"


def test_validate_pdf_rejects_fake_pdf_without_magic_header(tmp_path: Path) -> None:
    fake = tmp_path / "fake.pdf"
    fake.write_text("MZ executable pretending to be a PDF", encoding="utf-8")
    with pytest.raises(InvalidInputError) as exc:
        validate_pdf_file(fake, max_file_size_mb=25.0)
    assert exc.value.code == "INVALID_PDF_HEADER"


def test_validate_pdf_rejects_oversized_file(text_pdf: Path) -> None:
    with pytest.raises(InvalidInputError) as exc:
        validate_pdf_file(text_pdf, max_file_size_mb=0.0001)
    assert exc.value.code == "FILE_TOO_LARGE"


def test_validate_pdf_rejects_zero_byte_file(tmp_path: Path) -> None:
    zero = tmp_path / "zero.pdf"
    zero.write_bytes(b"")
    with pytest.raises(CorruptedPDFError):
        validate_pdf_file(zero, max_file_size_mb=25.0)


def test_inspect_pdf_rejects_empty_corrupted_encrypted_and_oversized_pages(
    empty_pdf: Path,
    corrupted_pdf: Path,
    encrypted_pdf: Path,
    multipage_text_pdf: Path,
) -> None:
    with pytest.raises(EmptyPDFError):
        inspect_pdf(empty_pdf, max_pages=50)

    with pytest.raises(CorruptedPDFError):
        inspect_pdf(corrupted_pdf, max_pages=50)

    with pytest.raises(EncryptedPDFError):
        inspect_pdf(encrypted_pdf, max_pages=50)

    with pytest.raises(InvalidInputError) as exc:
        inspect_pdf(multipage_text_pdf, max_pages=2)
    assert exc.value.code == "PAGE_LIMIT_EXCEEDED"


@pytest.mark.parametrize(
    ("expr", "expected"),
    [
        (None, [1, 2, 3, 4]),
        ("1", [1]),
        ("2-4", [2, 3, 4]),
        ("1,3-4,2", [1, 2, 3, 4]),
    ],
)
def test_parse_page_range_valid(expr: str | None, expected: list[int]) -> None:
    assert parse_page_range(expr, total_pages=4) == expected


@pytest.mark.parametrize("expr", ["0", "5", "3-1", "1-5", "abc", "1,,2", " "])
def test_parse_page_range_invalid(expr: str) -> None:
    with pytest.raises(InvalidInputError) as exc:
        parse_page_range(expr, total_pages=4)
    assert exc.value.code == "INVALID_PAGE_RANGE"


def test_rasterize_page_dpi_scaling_with_pypdfium2(scanned_pdf: Path) -> None:
    img_150 = rasterize_page(scanned_pdf, 1, dpi=150, rasterizer="pypdfium2")
    img_300 = rasterize_page(scanned_pdf, 1, dpi=300, rasterizer="pypdfium2")
    try:
        assert img_300.width > img_150.width
        assert img_300.height > img_150.height
        assert abs((img_300.width / img_150.width) - 2.0) < 0.05
    finally:
        img_150.close()
        img_300.close()
