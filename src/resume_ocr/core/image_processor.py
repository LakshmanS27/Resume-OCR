"""Image preprocessing and portable Tesseract OCR execution."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytesseract
from PIL import Image, ImageFilter, ImageOps

from resume_ocr.core.config import MAX_IMAGE_PIXELS
from resume_ocr.core.exceptions import (
    LanguagePackNotFoundError,
    OCRTimeoutError,
    ProcessingError,
    TesseractNotFoundError,
)

Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS

_COMMON_TESSERACT_PATHS = (
    "/usr/bin/tesseract",
    "/usr/local/bin/tesseract",
    "/opt/homebrew/bin/tesseract",
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
)


def find_tesseract_cmd() -> str | None:
    """Locate the Tesseract OCR binary across Linux, macOS, and Windows environments."""
    env_cmd = os.environ.get("TESSERACT_CMD", "").strip()
    if env_cmd:
        resolved_env = shutil.which(env_cmd)
        if resolved_env:
            return resolved_env
        if Path(env_cmd).is_file():
            return env_cmd
        return None

    which_cmd = shutil.which("tesseract")
    if which_cmd:
        return which_cmd

    for candidate in _COMMON_TESSERACT_PATHS:
        if Path(candidate).is_file():
            return candidate
    return None


def get_installed_languages(tesseract_cmd: str, *, timeout: int = 10) -> list[str]:
    """Query Tesseract for installed language packs without using a shell."""
    try:
        proc = subprocess.run(
            [tesseract_cmd, "--list-langs"],
            shell=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise TesseractNotFoundError("Tesseract executable could not be started.") from exc
    except subprocess.TimeoutExpired as exc:
        raise OCRTimeoutError("Timed out querying Tesseract language packs.") from exc

    combined = "\n".join(part for part in (proc.stdout, proc.stderr) if part)
    langs: list[str] = []
    for line in combined.splitlines():
        cleaned = line.strip()
        if not cleaned or cleaned.lower().startswith("list of available languages"):
            continue
        langs.append(cleaned)
    return langs


def verify_tesseract(language: str) -> str:
    """Ensure Tesseract binary and all requested language packs are available."""
    tesseract_cmd = find_tesseract_cmd()
    if not tesseract_cmd:
        raise TesseractNotFoundError(
            "Tesseract OCR binary was not found. Install 'tesseract-ocr' (or set TESSERACT_CMD).",
        )

    installed = get_installed_languages(tesseract_cmd)
    if installed:
        requested = [part.strip() for part in language.split("+") if part.strip()]
        missing = [lang for lang in requested if lang not in installed]
        if missing:
            raise LanguagePackNotFoundError(
                f"Missing Tesseract language pack(s): {', '.join(missing)}. "
                f"Available: {', '.join(installed)}.",
            )

    return tesseract_cmd


def preprocess_image_for_ocr(image: Image.Image) -> Image.Image:
    """Normalize orientation, contrast, and sharpness for resume scan legibility."""
    oriented = ImageOps.exif_transpose(image)
    grayscale = oriented.convert("L")
    if oriented is not image:
        oriented.close()
    contrasted = ImageOps.autocontrast(grayscale, cutoff=1)
    grayscale.close()
    sharpened = contrasted.filter(ImageFilter.SHARPEN)
    contrasted.close()
    return sharpened


def run_tesseract_ocr(
    image: Image.Image,
    *,
    tesseract_cmd: str,
    language: str = "eng",
    psm: int = 3,
    oem: int = 3,
    timeout_seconds: int = 30,
    preprocess: bool = True,
) -> str:
    """Run Tesseract OCR on a PIL image and return extracted text."""
    pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    target = preprocess_image_for_ocr(image) if preprocess else image
    config = f"--oem {oem} --psm {psm}"
    try:
        return str(
            pytesseract.image_to_string(
                target,
                lang=language,
                config=config,
                timeout=timeout_seconds,
            )
        )
    except pytesseract.TesseractNotFoundError as exc:
        raise TesseractNotFoundError(f"Tesseract executable not found: {exc}") from exc
    except RuntimeError as exc:
        if "timeout" in str(exc).lower():
            raise OCRTimeoutError(
                f"Tesseract OCR exceeded timeout of {timeout_seconds}s.",
            ) from exc
        raise ProcessingError(f"Tesseract OCR runtime failure: {exc}") from exc
    except pytesseract.TesseractError as exc:
        msg = str(exc)
        if "failed loading language" in msg.lower() or "tessdata" in msg.lower():
            raise LanguagePackNotFoundError(
                f"Tesseract failed loading language '{language}': {msg}",
            ) from exc
        raise ProcessingError(f"Tesseract OCR error: {msg}") from exc
    finally:
        if preprocess and target is not image:
            target.close()
