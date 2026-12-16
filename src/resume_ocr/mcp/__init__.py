"""Optional Model Context Protocol (MCP) stdio server for Resume-OCR."""

from resume_ocr.mcp.server import check_ocr_environment, create_mcp_server, extract_pdf_text, main

__all__ = ["check_ocr_environment", "create_mcp_server", "extract_pdf_text", "main"]
