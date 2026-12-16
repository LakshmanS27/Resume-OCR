"""Text cleanup, structured output serialization, and safe atomic file writing."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path
from typing import Literal

from resume_ocr.core.exceptions import InvalidInputError
from resume_ocr.core.models import ExtractionResult

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_MULTI_BLANK_LINES_RE = re.compile(r"\n{3,}")
_UNSAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_FORMAT_EXT: dict[str, str] = {
    "json": ".json",
    "txt": ".txt",
    "md": ".md",
}


def clean_extracted_text(text: str) -> str:
    """Normalize line endings, strip control characters, and collapse excessive blank lines."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    cleaned = _CONTROL_CHARS_RE.sub("", normalized)
    lines = [line.rstrip() for line in cleaned.split("\n")]
    collapsed = _MULTI_BLANK_LINES_RE.sub("\n\n", "\n".join(lines))
    return collapsed.strip()


def sanitize_filename_stem(filename: str) -> str:
    """Produce a safe single-segment filename stem from an untrusted file name."""
    base = Path(filename).stem
    safe = _UNSAFE_FILENAME_RE.sub("_", base).strip("._-")
    return safe or "resume"


def format_result(result: ExtractionResult, output_format: Literal["json", "txt", "md"]) -> str:
    """Serialize an ExtractionResult into json, txt, or markdown format."""
    if output_format == "json":
        return result.model_dump_json(indent=2)

    if output_format == "txt":
        chunks = [f"\n--- Page {page.page} ---\n{page.text}" for page in result.extracted_text]
        return "".join(chunks).lstrip("\n")

    lines: list[str] = [f"# Extracted Text: {result.input_file}", ""]
    lines.append(
        f"- **Status:** {result.status}  "
    )
    lines.append(
        f"- **Pages Processed:** {result.processed_pages}/{result.total_pages}  "
    )
    lines.append(
        f"- **Mode:** {result.mode} | **DPI:** {result.dpi} | **Language:** {result.language}"
    )
    lines.append("")
    for page in result.extracted_text:
        lines.append(f"## Page {page.page}")
        lines.append("")
        lines.append(page.text or "_No text extracted on this page._")
        lines.append("")
    if result.errors:
        lines.append("## Errors")
        lines.append("")
        for err in result.errors:
            prefix = f"Page {err.page}: " if err.page is not None else ""
            lines.append(f"- `{err.code}` {prefix}{err.message}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def resolve_safe_output_path(
    output_arg: Path,
    input_pdf: Path,
    output_format: Literal["json", "txt", "md"],
    *,
    base_dir: Path | None = None,
    overwrite: bool = False,
) -> Path:
    """Resolve and validate a safe output file path with optional base-directory confinement."""
    ext = _FORMAT_EXT[output_format]
    expanded = output_arg.expanduser()

    is_explicit_file = (
        expanded.suffix.lower() in {".json", ".txt", ".md"}
        and not expanded.exists()
    ) or (expanded.exists() and expanded.is_file())

    if is_explicit_file:
        target = expanded.resolve()
    else:
        stem = sanitize_filename_stem(input_pdf.name)
        target = (expanded / f"{stem}{ext}").resolve()

    if base_dir is not None:
        resolved_base = base_dir.expanduser().resolve()
        if not target.is_relative_to(resolved_base):
            raise InvalidInputError(
                f"Output path '{target}' escapes allowed directory '{resolved_base}'.",
                code="PATH_TRAVERSAL",
            )

    if target.exists() and not overwrite:
        raise InvalidInputError(
            f"Output file already exists: {target}. Use --overwrite to replace it.",
            code="OUTPUT_EXISTS",
        )

    return target


def write_text_atomic(target: Path, content: str) -> None:
    """Write text atomically to target via a temporary file in the same directory."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".resume_ocr_", suffix=".tmp", dir=str(target.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(tmp_path, target)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
