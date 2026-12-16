"""Tests for text cleanup, formatting, schema validation, and extractor orchestration."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pdf_ocr
import pytest

from resume_ocr.core import extractor as extractor_mod
from resume_ocr.core.config import ExtractionConfig
from resume_ocr.core.exceptions import ExitCode, OCRTimeoutError
from resume_ocr.core.extractor import ResumeExtractor
from resume_ocr.core.output_formatter import clean_extracted_text

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "extraction_result.schema.json"


def _validate_against_schema(payload: dict[str, object]) -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=payload, schema=schema)


def test_clean_extracted_text_normalizes_whitespace_and_control_chars() -> None:
    raw = "Line 1  \r\n\r\n\r\n\r\nLine 2\x00\x07  \r"
    assert clean_extracted_text(raw) == "Line 1\n\nLine 2"


def test_extract_text_based_pdf_in_auto_mode(multipage_text_pdf: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    extractor = ResumeExtractor(
        ExtractionConfig(mode="auto", output_format="json", page_range="1-2")
    )
    result, code = extractor.extract(multipage_text_pdf, out_dir)

    assert code == ExitCode.SUCCESS
    assert result.status == "success"
    assert result.total_pages == 3
    assert result.processed_pages == 2
    assert [p.page for p in result.extracted_text] == [1, 2]
    assert all(p.method == "pdf_text" for p in result.extracted_text)
    assert "Jane Doe" in result.extracted_text[0].text
    assert len(result.output_files) == 1
    assert Path(result.output_files[0]).is_file()
    _validate_against_schema(result.model_dump())


def test_extract_scanned_pdf_via_ocr_mode_with_mocked_tesseract(
    scanned_pdf: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(extractor_mod, "verify_tesseract", lambda _lang: "/usr/bin/tesseract")
    seen_dpis: list[int] = []

    orig_rasterize = extractor_mod.rasterize_page

    def spy_rasterize(path: Path, page_num: int, *, dpi: int, rasterizer: str = "auto"):
        seen_dpis.append(dpi)
        return orig_rasterize(path, page_num, dpi=dpi, rasterizer="pypdfium2")

    monkeypatch.setattr(extractor_mod, "rasterize_page", spy_rasterize)
    monkeypatch.setattr(
        extractor_mod,
        "run_tesseract_ocr",
        lambda _img, **kwargs: f"Mocked OCR text ({kwargs['language']})",
    )

    out_dir = tmp_path / "md_out"
    extractor = ResumeExtractor(
        ExtractionConfig(dpi=200, language="eng", output_format="md", mode="ocr")
    )
    result, code = extractor.extract(scanned_pdf, out_dir)

    assert code == ExitCode.SUCCESS
    assert result.status == "success"
    assert seen_dpis == [200, 200]
    assert result.processed_pages == 2
    assert Path(result.output_files[0]).suffix == ".md"
    _validate_against_schema(result.model_dump())


def test_partial_ocr_failure_returns_partial_success(
    scanned_pdf: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(extractor_mod, "verify_tesseract", lambda _lang: "/usr/bin/tesseract")

    call_count = 0

    def flaky_ocr(_img, **_kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 2:
            raise OCRTimeoutError("Page 2 timed out")
        return "Page 1 extracted cleanly"

    monkeypatch.setattr(extractor_mod, "run_tesseract_ocr", flaky_ocr)
    extractor = ResumeExtractor(ExtractionConfig(mode="ocr", rasterizer="pypdfium2"))
    result, code = extractor.extract(scanned_pdf)

    assert code == ExitCode.PARTIAL_SUCCESS
    assert result.status == "partial_success"
    assert result.total_pages == 2
    assert result.processed_pages == 1
    assert len(result.errors) == 1
    assert result.errors[0].page == 2
    assert result.errors[0].code == "OCR_TIMEOUT"
    _validate_against_schema(result.model_dump())


def test_overwrite_protection(multipage_text_pdf: Path, tmp_path: Path) -> None:
    out_dir = tmp_path / "out"
    extractor1 = ResumeExtractor(ExtractionConfig(mode="text", output_format="txt"))
    _, code1 = extractor1.extract(multipage_text_pdf, out_dir)
    assert code1 == ExitCode.SUCCESS

    res2, code2 = extractor1.extract(multipage_text_pdf, out_dir)
    assert code2 == ExitCode.INVALID_INPUT
    assert res2.status == "invalid_input"
    assert res2.errors[0].code == "OUTPUT_EXISTS"

    extractor_overwrite = ResumeExtractor(
        ExtractionConfig(mode="text", output_format="txt", overwrite=True)
    )
    res3, code3 = extractor_overwrite.extract(multipage_text_pdf, out_dir)
    assert code3 == ExitCode.SUCCESS
    assert res3.status == "success"


def test_legacy_pdf_to_text_with_ocr_compatibility(
    scanned_pdf: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(extractor_mod, "verify_tesseract", lambda _lang: "/usr/bin/tesseract")
    monkeypatch.setattr(
        extractor_mod,
        "run_tesseract_ocr",
        lambda _img, **_kwargs: "Legacy OCR Text",
    )
    text = pdf_ocr.pdf_to_text_with_ocr(str(scanned_pdf))
    assert "--- Page 1 ---" in text
    assert "--- Page 2 ---" in text
    assert "Legacy OCR Text" in text

    with pytest.raises(RuntimeError, match="PDF not found"):
        pdf_ocr.pdf_to_text_with_ocr(str(scanned_pdf.parent / "missing.pdf"))
