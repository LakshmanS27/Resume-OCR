"""High-level Resume-OCR orchestrator coordinating validation, rasterization, and OCR."""

from __future__ import annotations

import logging
from pathlib import Path

from resume_ocr.core.config import ExtractionConfig
from resume_ocr.core.exceptions import (
    DependencyError,
    ExitCode,
    InvalidInputError,
    ResumeOCRError,
)
from resume_ocr.core.image_processor import run_tesseract_ocr, verify_tesseract
from resume_ocr.core.models import (
    ExtractionErrorItem,
    ExtractionResult,
    ExtractionStatus,
    PageResult,
)
from resume_ocr.core.output_formatter import (
    clean_extracted_text,
    format_result,
    resolve_safe_output_path,
    write_text_atomic,
)
from resume_ocr.core.pdf_processor import (
    extract_page_digital_text,
    inspect_pdf,
    parse_page_range,
    rasterize_page,
    validate_pdf_file,
)

logger = logging.getLogger("resume_ocr.extractor")


class ResumeExtractor:
    """Agent-agnostic OCR extractor turning PDF documents into structured results."""

    def __init__(self, config: ExtractionConfig | None = None) -> None:
        self.config = config or ExtractionConfig()

    def extract(
        self,
        input_path: str | Path,
        output_path: str | Path | None = None,
        *,
        base_output_dir: Path | None = None,
    ) -> tuple[ExtractionResult, ExitCode]:
        """Execute end-to-end PDF validation and extraction with structured error handling."""
        raw_input = Path(input_path)
        display_name = raw_input.name or str(raw_input)
        cfg = self.config

        try:
            validated_pdf = validate_pdf_file(raw_input, max_file_size_mb=cfg.max_file_size_mb)
            display_name = validated_pdf.name

            target_output: Path | None = None
            if output_path is not None:
                target_output = resolve_safe_output_path(
                    Path(output_path),
                    validated_pdf,
                    cfg.output_format,
                    base_dir=base_output_dir,
                    overwrite=cfg.overwrite,
                )

            inspection = inspect_pdf(validated_pdf, max_pages=cfg.max_pages)
            pages_to_process = parse_page_range(cfg.page_range, inspection.total_pages)

            tesseract_cmd: str | None = None
            if cfg.mode == "ocr":
                tesseract_cmd = verify_tesseract(cfg.language)

            logger.info(
                "Processing '%s': total_pages=%d selected=%d mode=%s dpi=%d",
                display_name,
                inspection.total_pages,
                len(pages_to_process),
                cfg.mode,
                cfg.dpi,
            )

            extracted_pages: list[PageResult] = []
            errors: list[ExtractionErrorItem] = []

            for page_num in pages_to_process:
                try:
                    page_result, tesseract_cmd = self._process_single_page(
                        validated_pdf=validated_pdf,
                        reader=inspection.reader,
                        page_num=page_num,
                        tesseract_cmd=tesseract_cmd,
                    )
                    extracted_pages.append(page_result)
                except DependencyError:
                    raise
                except ResumeOCRError as exc:
                    logger.warning(
                        "Page %d extraction error (%s): %s", page_num, exc.code, exc.message
                    )
                    errors.append(
                        ExtractionErrorItem(page=page_num, code=exc.code, message=exc.message)
                    )
                except Exception as exc:
                    logger.warning("Unexpected page %d error: %s", page_num, exc)
                    errors.append(
                        ExtractionErrorItem(
                            page=page_num,
                            code="PAGE_EXTRACTION_ERROR",
                            message=str(exc),
                        )
                    )

            processed_count = len(extracted_pages)
            if processed_count == 0:
                result = ExtractionResult(
                    status="error",
                    input_file=display_name,
                    total_pages=inspection.total_pages,
                    processed_pages=0,
                    output_format=cfg.output_format,
                    mode=cfg.mode,
                    dpi=cfg.dpi,
                    language=cfg.language,
                    extracted_text=[],
                    errors=errors
                    or [
                        ExtractionErrorItem(
                            page=None,
                            code="NO_PAGES_EXTRACTED",
                            message="No pages could be extracted.",
                        )
                    ],
                )
                return result, ExitCode.PROCESSING_ERROR

            status: ExtractionStatus = "partial_success" if errors else "success"
            exit_code = ExitCode.PARTIAL_SUCCESS if errors else ExitCode.SUCCESS

            result = ExtractionResult(
                status=status,
                input_file=display_name,
                total_pages=inspection.total_pages,
                processed_pages=processed_count,
                output_format=cfg.output_format,
                mode=cfg.mode,
                dpi=cfg.dpi,
                language=cfg.language,
                extracted_text=extracted_pages,
                output_files=[],
                errors=errors,
            )

            if target_output is not None:
                serialized = format_result(result, cfg.output_format)
                write_text_atomic(target_output, serialized)
                result.output_files = [str(target_output)]

            return result, exit_code

        except InvalidInputError as exc:
            logger.warning("Invalid input for '%s': %s", display_name, exc.message)
            return (
                ExtractionResult(
                    status="invalid_input",
                    input_file=display_name,
                    output_format=cfg.output_format,
                    mode=cfg.mode,
                    dpi=cfg.dpi,
                    language=cfg.language,
                    errors=[ExtractionErrorItem(page=None, code=exc.code, message=exc.message)],
                ),
                exc.exit_code,
            )
        except ResumeOCRError as exc:
            logger.warning(
                "Extraction failed for '%s' (%s): %s", display_name, exc.code, exc.message
            )
            return (
                ExtractionResult(
                    status="error",
                    input_file=display_name,
                    output_format=cfg.output_format,
                    mode=cfg.mode,
                    dpi=cfg.dpi,
                    language=cfg.language,
                    errors=[ExtractionErrorItem(page=None, code=exc.code, message=exc.message)],
                ),
                exc.exit_code,
            )
        except Exception as exc:
            logger.exception("Unhandled error processing '%s'", display_name)
            return (
                ExtractionResult(
                    status="error",
                    input_file=display_name,
                    output_format=cfg.output_format,
                    mode=cfg.mode,
                    dpi=cfg.dpi,
                    language=cfg.language,
                    errors=[
                        ExtractionErrorItem(
                            page=None,
                            code="INTERNAL_ERROR",
                            message=f"Unexpected failure: {exc}",
                        )
                    ],
                ),
                ExitCode.PROCESSING_ERROR,
            )

    def _process_single_page(
        self,
        *,
        validated_pdf: Path,
        reader: object,
        page_num: int,
        tesseract_cmd: str | None,
    ) -> tuple[PageResult, str | None]:
        cfg = self.config

        if cfg.mode in {"auto", "text"}:
            from pypdf import PdfReader  # noqa: PLC0415

            assert isinstance(reader, PdfReader)
            raw_digital = extract_page_digital_text(reader, page_num)
            cleaned_digital = clean_extracted_text(raw_digital)
            non_ws_len = len("".join(cleaned_digital.split()))
            if cfg.mode == "text" or non_ws_len >= cfg.text_threshold:
                return (
                    PageResult(
                        page=page_num,
                        text=cleaned_digital,
                        method="pdf_text",
                        char_count=len(cleaned_digital),
                    ),
                    tesseract_cmd,
                )

        if tesseract_cmd is None:
            tesseract_cmd = verify_tesseract(cfg.language)

        page_image = rasterize_page(
            validated_pdf,
            page_num,
            dpi=cfg.dpi,
            rasterizer=cfg.rasterizer,
        )
        try:
            raw_ocr = run_tesseract_ocr(
                page_image,
                tesseract_cmd=tesseract_cmd,
                language=cfg.language,
                psm=cfg.psm,
                oem=cfg.oem,
                timeout_seconds=cfg.timeout_seconds,
                preprocess=cfg.preprocess,
            )
        finally:
            page_image.close()

        cleaned_ocr = clean_extracted_text(raw_ocr)
        return (
            PageResult(
                page=page_num,
                text=cleaned_ocr,
                method="ocr",
                char_count=len(cleaned_ocr),
            ),
            tesseract_cmd,
        )
