"""Tests for the universal `resume-ocr` CLI and JSON Schema compliance."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import jsonschema
import pytest

from resume_ocr.cli.main import main
from resume_ocr.core.exceptions import ExitCode

cli_main_mod = importlib.import_module("resume_ocr.cli.main")

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "extraction_result.schema.json"


def test_cli_extract_text_mode_and_schema_validation(
    multipage_text_pdf: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    out_dir = tmp_path / "cli_out"
    code = main(
        [
            "extract",
            "--input",
            str(multipage_text_pdf),
            "--output",
            str(out_dir),
            "--mode",
            "auto",
            "--pages",
            "1,3",
            "--format",
            "json",
        ]
    )
    assert code == int(ExitCode.SUCCESS)
    stdout_data = json.loads(capsys.readouterr().out)
    assert stdout_data["status"] == "success"
    assert stdout_data["processed_pages"] == 2
    assert [p["page"] for p in stdout_data["extracted_text"]] == [1, 3]

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=stdout_data, schema=schema)


def test_cli_invalid_config_returns_structured_json_exit_2(
    text_pdf: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(["extract", "--input", str(text_pdf), "--dpi", "9999"])
    assert code == int(ExitCode.INVALID_INPUT)
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "invalid_input"
    assert payload["errors"][0]["code"] == "INVALID_CONFIG"


def test_cli_validate_and_schema_commands(
    text_pdf: Path,
    encrypted_pdf: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["validate", "--input", str(text_pdf)]) == int(ExitCode.SUCCESS)
    valid_json = json.loads(capsys.readouterr().out)
    assert valid_json["valid"] is True
    assert valid_json["total_pages"] == 1

    assert main(["validate", "--input", str(encrypted_pdf)]) == int(ExitCode.PROCESSING_ERROR)
    enc_json = json.loads(capsys.readouterr().out)
    assert enc_json["valid"] is False
    assert enc_json["errors"][0]["code"] == "ENCRYPTED_PDF"

    assert main(["schema"]) == int(ExitCode.SUCCESS)
    printed_schema = json.loads(capsys.readouterr().out)
    assert printed_schema["title"] == "ExtractionResult"


def test_cli_doctor_reports_missing_tesseract(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(cli_main_mod, "find_tesseract_cmd", lambda: None)
    code = main(["doctor"])
    assert code == int(ExitCode.DEPENDENCY_ERROR)
    diag = json.loads(capsys.readouterr().out)
    assert diag["ready_for_ocr"] is False
    assert diag["ready_for_text_mode"] is True
