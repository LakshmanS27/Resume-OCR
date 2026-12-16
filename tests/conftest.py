"""Shared pytest fixtures generating representative real PDF test documents."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image, ImageDraw
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


def build_text_pdf(target: Path, pages_text: list[str]) -> Path:
    """Create a real multi-page digital PDF containing embedded Helvetica text."""
    writer = PdfWriter()
    font_dict = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    font_ref = writer._add_object(font_dict)

    for text in pages_text:
        page = writer.add_blank_page(612, 792)
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})}
        )
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream = DecodedStreamObject()
        stream.set_data(f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1"))
        page[NameObject("/Contents")] = writer._add_object(stream)

    with target.open("wb") as handle:
        writer.write(handle)
    return target


def build_scanned_pdf(target: Path, pages_lines: list[str], *, dpi: int = 150) -> Path:
    """Create a real image-only (scanned) PDF with no embedded text layer."""
    images: list[Image.Image] = []
    for text in pages_lines:
        img = Image.new("RGB", (1200, 1600), color="white")
        draw = ImageDraw.Draw(img)
        draw.text((80, 120), text, fill="black")
        images.append(img)

    try:
        images[0].save(
            target,
            "PDF",
            resolution=float(dpi),
            save_all=True,
            append_images=images[1:],
        )
    finally:
        for img in images:
            img.close()
    return target


@pytest.fixture
def text_pdf(tmp_path: Path) -> Path:
    """Single-page text-based resume PDF."""
    return build_text_pdf(
        tmp_path / "digital_resume.pdf",
        [
            "JANE DOE - Senior Python Architect - Experience: 8 years in distributed systems.",
        ],
    )


@pytest.fixture
def multipage_text_pdf(tmp_path: Path) -> Path:
    """Three-page text-based resume PDF."""
    return build_text_pdf(
        tmp_path / "multipage_resume.pdf",
        [
            "Page One: Jane Doe - Senior Python Engineer with extensive backend experience.",
            "Page Two: Skills include Python, FastAPI, Docker, PostgreSQL, and Tesseract OCR.",
            "Page Three: Education B.S. Computer Science and AWS Certified Solutions Architect.",
        ],
    )


@pytest.fixture
def scanned_pdf(tmp_path: Path) -> Path:
    """Two-page scanned/image-only PDF."""
    return build_scanned_pdf(
        tmp_path / "scanned_resume.pdf",
        [
            "JANE DOE\nSenior Software Engineer\nPython FastAPI Docker",
            "EDUCATION\nB.S. Computer Science",
        ],
    )


@pytest.fixture
def empty_pdf(tmp_path: Path) -> Path:
    """Valid PDF container with zero pages."""
    target = tmp_path / "empty.pdf"
    writer = PdfWriter()
    with target.open("wb") as handle:
        writer.write(handle)
    return target


@pytest.fixture
def corrupted_pdf(tmp_path: Path) -> Path:
    """Malformed PDF with valid magic header but corrupt body."""
    target = tmp_path / "corrupted.pdf"
    target.write_bytes(b"%PDF-1.4\n1 0 obj\n<< /Broken ")
    return target


@pytest.fixture
def encrypted_pdf(tmp_path: Path) -> Path:
    """Password-protected PDF."""
    plain = build_text_pdf(tmp_path / "plain_src.pdf", ["Confidential Resume Content"])
    target = tmp_path / "encrypted.pdf"
    writer = PdfWriter(clone_from=str(plain))
    writer.encrypt("s3cr3t-password")
    with target.open("wb") as handle:
        writer.write(handle)
    return target
