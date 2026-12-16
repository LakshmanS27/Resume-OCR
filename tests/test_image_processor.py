"""Tests for image preprocessing and Tesseract discovery/execution."""

from __future__ import annotations

import subprocess
from unittest.mock import MagicMock

import pytesseract
import pytest
from PIL import Image

from resume_ocr.core import image_processor
from resume_ocr.core.exceptions import (
    LanguagePackNotFoundError,
    OCRTimeoutError,
    TesseractNotFoundError,
)


def test_find_tesseract_cmd_prefers_env_var(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:
    fake_bin = tmp_path / "tesseract"
    fake_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    monkeypatch.setenv("TESSERACT_CMD", str(fake_bin))
    assert image_processor.find_tesseract_cmd() == str(fake_bin)


def test_verify_tesseract_missing_binary(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(image_processor, "find_tesseract_cmd", lambda: None)
    with pytest.raises(TesseractNotFoundError):
        image_processor.verify_tesseract("eng")


def test_verify_tesseract_missing_language_pack(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(image_processor, "find_tesseract_cmd", lambda: "/usr/bin/tesseract")
    monkeypatch.setattr(image_processor, "get_installed_languages", lambda _cmd: ["eng", "osd"])
    with pytest.raises(LanguagePackNotFoundError) as exc:
        image_processor.verify_tesseract("eng+fra")
    assert "fra" in exc.value.message


def test_get_installed_languages_uses_no_shell(monkeypatch: pytest.MonkeyPatch) -> None:
    recorded_kwargs: dict[str, object] = {}

    def fake_run(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        recorded_kwargs.update(kwargs)
        assert cmd == ["/usr/bin/tesseract", "--list-langs"]
        return subprocess.CompletedProcess(
            cmd, 0, stdout="List of available languages (2):\neng\nosd\n", stderr=""
        )

    monkeypatch.setattr(subprocess, "run", fake_run)
    langs = image_processor.get_installed_languages("/usr/bin/tesseract")
    assert langs == ["eng", "osd"]
    assert recorded_kwargs["shell"] is False


def test_preprocess_image_converts_to_grayscale() -> None:
    rgb = Image.new("RGB", (200, 100), color="white")
    try:
        processed = image_processor.preprocess_image_for_ocr(rgb)
        try:
            assert processed.mode == "L"
            assert processed.size == (200, 100)
        finally:
            processed.close()
    finally:
        rgb.close()


def test_run_tesseract_ocr_timeout_and_success(monkeypatch: pytest.MonkeyPatch) -> None:
    img = Image.new("RGB", (100, 50), color="white")
    try:
        monkeypatch.setattr(
            pytesseract,
            "image_to_string",
            MagicMock(return_value="JANE DOE\r\nResume\x00"),
        )
        out = image_processor.run_tesseract_ocr(
            img,
            tesseract_cmd="/usr/bin/tesseract",
            language="eng",
            timeout_seconds=10,
        )
        assert "JANE DOE" in out

        monkeypatch.setattr(
            pytesseract,
            "image_to_string",
            MagicMock(side_effect=RuntimeError("Tesseract process timeout")),
        )
        with pytest.raises(OCRTimeoutError):
            image_processor.run_tesseract_ocr(
                img,
                tesseract_cmd="/usr/bin/tesseract",
                timeout_seconds=1,
            )
    finally:
        img.close()
