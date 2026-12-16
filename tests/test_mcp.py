"""Tests for the optional MCP server tools, FastMCP registration, and stdio round-trip."""

from __future__ import annotations

import sys
from pathlib import Path

import anyio
from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from resume_ocr.mcp.server import check_ocr_environment, create_mcp_server, extract_pdf_text


def test_mcp_extract_pdf_text_digital_mode(multipage_text_pdf: Path) -> None:
    res = extract_pdf_text(str(multipage_text_pdf), mode="auto", page_range="1-2")
    assert res["status"] == "success"
    assert res["processed_pages"] == 2
    assert len(res["extracted_text"]) == 2


def test_mcp_extract_pdf_text_invalid_config(text_pdf: Path) -> None:
    res = extract_pdf_text(str(text_pdf), dpi=50)
    assert res["status"] == "invalid_input"
    assert res["errors"][0]["code"] == "INVALID_CONFIG"


def test_mcp_server_registers_expected_tools() -> None:
    server = create_mcp_server()
    tool_names = {tool.name for tool in server._tool_manager.list_tools()}
    assert {"extract_pdf_text", "check_ocr_environment"} <= tool_names
    env = check_ocr_environment("eng")
    assert "rasterizers" in env


def test_mcp_stdio_roundtrip_over_subprocess(multipage_text_pdf: Path) -> None:
    async def _run() -> None:
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "resume_ocr.mcp.server"],
        )
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            tools_result = await session.list_tools()
            names = {tool.name for tool in tools_result.tools}
            assert {"extract_pdf_text", "check_ocr_environment"} <= names

            call_res = await session.call_tool(
                "extract_pdf_text",
                arguments={"pdf_path": str(multipage_text_pdf), "mode": "auto", "page_range": "1"},
            )
            assert not call_res.isError
            assert call_res.structuredContent is not None
            assert call_res.structuredContent["status"] == "success"
            assert call_res.structuredContent["processed_pages"] == 1

    anyio.run(_run)
