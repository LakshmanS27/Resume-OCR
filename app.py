"""Backwards-compatible FastAPI entrypoint (`uvicorn app:app`)."""

from resume_ocr.api.app import app

__all__ = ["app"]
