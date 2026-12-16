"""Tests for the hardened FastAPI HTTP endpoints."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from resume_ocr.api.app import app
from resume_ocr.core import extractor as extractor_mod

client = TestClient(app)


def test_health_endpoint() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_extract_resume_rejects_non_pdf_and_traversal_filename(
    scanned_pdf: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    resp_txt = client.post(
        "/extract-resume",
        files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
    )
    assert resp_txt.status_code == 400

    monkeypatch.setattr(extractor_mod, "verify_tesseract", lambda _lang: "/usr/bin/tesseract")
    monkeypatch.setattr(extractor_mod, "run_tesseract_ocr", lambda _img, **_kw: "Safe Upload Text")

    pdf_bytes = scanned_pdf.read_bytes()
    resp_ok = client.post(
        "/extract-resume",
        files={"file": ("../../evil_traversal.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
    )
    assert resp_ok.status_code == 200
    assert "Safe Upload Text" in resp_ok.json()["text"]
    assert not Path("evil_traversal.pdf").exists()


def test_extract_resume_structured_digital_pdf(multipage_text_pdf: Path) -> None:
    resp = client.post(
        "/extract-resume/structured?mode=auto",
        files={
            "file": (
                "candidate.pdf",
                io.BytesIO(multipage_text_pdf.read_bytes()),
                "application/pdf",
            )
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "success"
    assert body["processed_pages"] == 3
