# Model Context Protocol (MCP) Integration

**Integration type:** MCP Stdio Server (`resume-ocr-mcp` / `resume-ocr mcp`)

Resume-OCR ships an optional MCP server built with the official Python `mcp` SDK (`FastMCP`) over
`stdio` transport. The core CLI works completely independently without `mcp` installed.

## Installation

```bash
uv sync --extra mcp
# or with pip:
pip install ".[mcp]"
```

## Exposed MCP Tools

### `extract_pdf_text`

- `pdf_path` (`string`, required): Local path to the PDF file.
- `dpi` (`integer`, default `300`): Rasterization DPI (`72`–`600`).
- `language` (`string`, default `"eng"`): Tesseract language pack code(s).
- `output_format` (`string`, default `"json"`): `"json"`, `"txt"`, or `"md"`.
- `page_range` (`string | null`, default `null`): 1-based page range, e.g. `"1-3,5"`.
- `mode` (`string`, default `"ocr"`): `"ocr"`, `"auto"`, or `"text"`.

Returns a structured object matching `schemas/extraction_result.schema.json`.

### `check_ocr_environment`

- `language` (`string`, default `"eng"`): Language pack(s) to check.

Returns `ready_for_ocr`, `tesseract_cmd`, `installed_languages`, `missing_languages`, and
`rasterizers`.

## Testing with MCP Inspector

```bash
uv run --extra mcp mcp dev src/resume_ocr/mcp/server.py
```

## Client Configuration

See [mcp_config.example.json](./mcp_config.example.json) for a portable `uv`-based stdio config.
