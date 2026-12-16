"""Universal CLI entry point for Resume-OCR."""

from __future__ import annotations

import argparse
import importlib.util
import json
import logging
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError

from resume_ocr.core.config import (
    DEFAULT_DPI,
    DEFAULT_LANGUAGE,
    DEFAULT_MAX_FILE_SIZE_MB,
    DEFAULT_MAX_PAGES,
    DEFAULT_OEM,
    DEFAULT_PAGE_TIMEOUT_SECONDS,
    DEFAULT_PSM,
    ExtractionConfig,
)
from resume_ocr.core.exceptions import ExitCode, ResumeOCRError
from resume_ocr.core.extractor import ResumeExtractor
from resume_ocr.core.image_processor import find_tesseract_cmd, get_installed_languages
from resume_ocr.core.models import ExtractionErrorItem, ExtractionResult
from resume_ocr.core.output_formatter import format_result
from resume_ocr.core.pdf_processor import (
    check_poppler_available,
    check_pypdfium2_available,
    inspect_pdf,
    validate_pdf_file,
)


def _configure_logging(level_name: str) -> None:
    level = getattr(logging, level_name.upper(), logging.WARNING)
    logging.basicConfig(
        level=level,
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        stream=sys.stderr,
        force=True,
    )


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the `resume-ocr` CLI."""
    parser = argparse.ArgumentParser(
        prog="resume-ocr",
        description="Extract text from scanned or digital PDF resumes with structured JSON output.",
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["ERROR", "WARNING", "INFO", "DEBUG"],
        help="Diagnostic log level written to stderr (default: WARNING).",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    extract_p = subparsers.add_parser(
        "extract",
        help="Extract text from a PDF file and emit structured JSON.",
    )
    extract_p.add_argument("--input", "-i", required=True, help="Path to input PDF file.")
    extract_p.add_argument(
        "--output",
        "-o",
        default=None,
        help="Output directory or file path to save formatted extraction output.",
    )
    extract_p.add_argument(
        "--dpi",
        type=int,
        default=DEFAULT_DPI,
        help=f"Rasterization DPI for OCR (72-600, default: {DEFAULT_DPI}).",
    )
    extract_p.add_argument(
        "--lang",
        "-l",
        default=DEFAULT_LANGUAGE,
        help=f"Tesseract language code(s), e.g. 'eng' or 'eng+fra' (default: {DEFAULT_LANGUAGE}).",
    )
    extract_p.add_argument(
        "--format",
        "-f",
        dest="output_format",
        default="json",
        choices=["json", "txt", "md", "markdown"],
        help="File output format when --output is provided (default: json).",
    )
    extract_p.add_argument(
        "--pages",
        "-p",
        dest="page_range",
        default=None,
        help="1-based page selection such as '1', '1-3', or '1-3,5'.",
    )
    extract_p.add_argument(
        "--mode",
        default="ocr",
        choices=["ocr", "auto", "text"],
        help="Extraction mode: 'ocr' (default), 'auto' (digital text + OCR fallback), or 'text'.",
    )
    extract_p.add_argument(
        "--rasterizer",
        default="auto",
        choices=["auto", "poppler", "pypdfium2"],
        help="PDF rasterization backend (default: auto).",
    )
    extract_p.add_argument(
        "--psm",
        type=int,
        default=DEFAULT_PSM,
        help=f"Tesseract Page Segmentation Mode 0-13 (default: {DEFAULT_PSM}).",
    )
    extract_p.add_argument(
        "--oem",
        type=int,
        default=DEFAULT_OEM,
        help=f"Tesseract OCR Engine Mode 0-3 (default: {DEFAULT_OEM}).",
    )
    extract_p.add_argument(
        "--no-preprocess",
        action="store_true",
        help="Disable Pillow grayscale/autocontrast/sharpen preprocessing.",
    )
    extract_p.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite output file if it already exists.",
    )
    extract_p.add_argument(
        "--max-size-mb",
        type=float,
        default=DEFAULT_MAX_FILE_SIZE_MB,
        help=f"Maximum allowed input PDF size in MB (default: {DEFAULT_MAX_FILE_SIZE_MB}).",
    )
    extract_p.add_argument(
        "--max-pages",
        type=int,
        default=DEFAULT_MAX_PAGES,
        help=f"Maximum allowed pages per PDF (default: {DEFAULT_MAX_PAGES}).",
    )
    extract_p.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_PAGE_TIMEOUT_SECONDS,
        help=f"Per-page OCR timeout in seconds (default: {DEFAULT_PAGE_TIMEOUT_SECONDS}).",
    )
    extract_p.add_argument(
        "--raw",
        action="store_true",
        help="Print formatted txt/md directly to stdout instead of JSON wrapper (on success).",
    )

    validate_p = subparsers.add_parser(
        "validate",
        help="Validate a PDF without running OCR.",
    )
    validate_p.add_argument("--input", "-i", required=True, help="Path to input PDF file.")
    validate_p.add_argument("--max-size-mb", type=float, default=DEFAULT_MAX_FILE_SIZE_MB)
    validate_p.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES)

    doctor_p = subparsers.add_parser(
        "doctor",
        help="Check local Tesseract, language packs, and PDF rasterizer availability.",
    )
    doctor_p.add_argument(
        "--lang",
        "-l",
        default=DEFAULT_LANGUAGE,
        help="Language pack(s) to check.",
    )

    subparsers.add_parser("schema", help="Print the canonical JSON Schema for extraction output.")
    subparsers.add_parser("mcp", help="Run the optional Resume-OCR MCP stdio server.")

    return parser


def _handle_extract(args: argparse.Namespace) -> int:
    input_name = Path(args.input).name or str(args.input)
    try:
        config = ExtractionConfig(
            dpi=args.dpi,
            language=args.lang,
            output_format=args.output_format,
            mode=args.mode,
            rasterizer=args.rasterizer,
            page_range=args.page_range,
            overwrite=args.overwrite,
            preprocess=not args.no_preprocess,
            psm=args.psm,
            oem=args.oem,
            max_file_size_mb=args.max_size_mb,
            max_pages=args.max_pages,
            timeout_seconds=args.timeout,
        )
    except ValidationError as exc:
        err_result = ExtractionResult(
            status="invalid_input",
            input_file=input_name,
            errors=[
                ExtractionErrorItem(
                    page=None,
                    code="INVALID_CONFIG",
                    message=str(exc),
                )
            ],
        )
        print(err_result.model_dump_json(indent=2))
        return int(ExitCode.INVALID_INPUT)

    extractor = ResumeExtractor(config)
    result, exit_code = extractor.extract(args.input, args.output)

    if args.raw and exit_code in {ExitCode.SUCCESS, ExitCode.PARTIAL_SUCCESS}:
        print(format_result(result, config.output_format), end="")
    else:
        print(result.model_dump_json(indent=2))

    return int(exit_code)


def _handle_validate(args: argparse.Namespace) -> int:
    input_path = Path(args.input)
    payload: dict[str, object] = {
        "valid": False,
        "input_file": input_path.name or str(args.input),
        "total_pages": 0,
        "errors": [],
    }
    try:
        validated = validate_pdf_file(input_path, max_file_size_mb=args.max_size_mb)
        inspection = inspect_pdf(validated, max_pages=args.max_pages)
        payload["valid"] = True
        payload["input_file"] = validated.name
        payload["total_pages"] = inspection.total_pages
        print(json.dumps(payload, indent=2))
        return int(ExitCode.SUCCESS)
    except ResumeOCRError as exc:
        payload["errors"] = [{"page": None, "code": exc.code, "message": exc.message}]
        print(json.dumps(payload, indent=2))
        return int(exc.exit_code)


def _handle_doctor(args: argparse.Namespace) -> int:
    tesseract_cmd = find_tesseract_cmd()
    installed_langs: list[str] = []
    if tesseract_cmd:
        try:
            installed_langs = get_installed_languages(tesseract_cmd)
        except ResumeOCRError:
            installed_langs = []

    requested_langs = [part.strip() for part in args.lang.split("+") if part.strip()]
    missing_langs = (
        [lang for lang in requested_langs if lang not in installed_langs]
        if tesseract_cmd and installed_langs
        else (requested_langs if not tesseract_cmd else [])
    )

    poppler_ok = check_poppler_available()
    pypdfium2_ok = check_pypdfium2_available()
    mcp_ok = importlib.util.find_spec("mcp") is not None
    fastapi_ok = importlib.util.find_spec("fastapi") is not None

    ready_for_ocr = bool(tesseract_cmd and not missing_langs and (poppler_ok or pypdfium2_ok))
    diagnostics = {
        "ready_for_ocr": ready_for_ocr,
        "ready_for_text_mode": True,
        "python_version": sys.version.split()[0],
        "tesseract_cmd": tesseract_cmd,
        "requested_languages": requested_langs,
        "installed_languages": installed_langs,
        "missing_languages": missing_langs,
        "rasterizers": {
            "poppler": poppler_ok,
            "pypdfium2": pypdfium2_ok,
        },
        "optional_extras": {
            "mcp": mcp_ok,
            "api": fastapi_ok,
        },
    }
    print(json.dumps(diagnostics, indent=2))
    return int(ExitCode.SUCCESS if ready_for_ocr else ExitCode.DEPENDENCY_ERROR)


def _handle_schema() -> int:
    schema = ExtractionResult.model_json_schema()
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    print(json.dumps(schema, indent=2))
    return int(ExitCode.SUCCESS)


def _handle_mcp() -> int:
    try:
        from resume_ocr.mcp.server import main as mcp_main  # noqa: PLC0415
    except ImportError:
        err = {
            "status": "error",
            "code": "MCP_NOT_INSTALLED",
            "message": "Optional 'mcp' dependency is not installed. Run: uv sync --extra mcp",
        }
        print(json.dumps(err, indent=2), file=sys.stderr)
        return int(ExitCode.DEPENDENCY_ERROR)
    mcp_main()
    return int(ExitCode.SUCCESS)


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint returning a standardized exit code."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    _configure_logging(args.log_level)

    if args.command == "extract":
        return _handle_extract(args)
    if args.command == "validate":
        return _handle_validate(args)
    if args.command == "doctor":
        return _handle_doctor(args)
    if args.command == "schema":
        return _handle_schema()
    if args.command == "mcp":
        return _handle_mcp()
    return int(ExitCode.INVALID_INPUT)


if __name__ == "__main__":
    raise SystemExit(main())
