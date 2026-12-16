# Resume-OCR

**Resume-OCR** is a local-first, agent-agnostic PDF and scanned-resume OCR engine packaged as a universal AI agent skill, structured CLI, optional MCP stdio server, and hardened FastAPI microservice.

It converts scanned PDF pages into high-resolution images (default **300 DPI**), applies resume-tuned Pillow preprocessing, and extracts text locally using **Tesseract OCR** (`pytesseract`)—with optional hybrid digital text-layer extraction (`--mode auto`) and zero external API keys.

---

## 1. Project Overview

Many AI coding and productivity agents struggle when a user shares a scanned or image-only PDF resume. Resume-OCR bridges that gap with a clean separation between:

- **Agent-Agnostic Core (`src/resume_ocr/core/`)**: PDF validation, resource limits, single-page streaming rasterization (`poppler-utils` / `pypdfium2`), Pillow preprocessing, portable Tesseract execution, text cleanup, and structured Pydantic output.
- **Universal Skill Contract (`resume-ocr` CLI + JSON Schema)**: Deterministic CLI flags, machine-readable JSON output (`schemas/extraction_result.schema.json`), and consistent exit codes (`0`, `2`, `3`, `4`, `5`).
- **Agent Adapters (`skills/`, `.agents/skills/`, `integrations/`)**: Native packaging for Claude Code, OpenAI Codex, Google Antigravity, Cursor, MCP clients, and generic shell/tool-calling agents.

## 2. Features

- **Tesseract OCR Engine**: Local LSTM (`--oem 3`) Tesseract extraction with configurable DPI (`72`–`600`, default `300`), language packs (`--lang eng`, `eng+fra`, etc.), and Page Segmentation Mode (`--psm`).
- **Hybrid Extraction Modes**:
  - `ocr` (default): Always rasterizes selected pages and runs Tesseract OCR.
  - `auto`: Extracts clean digital text via `pypdf` when present and automatically falls back to 300 DPI Tesseract OCR on scanned/image pages.
  - `text`: Extracts embedded digital PDF text only (works even without Tesseract).
- **Cross-Platform PDF Rasterization**: Uses `pdf2image` (`poppler-utils`) when installed, with automatic fallback to `pypdfium2` so rasterization works locally without OS Poppler binaries.
- **Structured Output Formats**: Emits validated JSON to `stdout` and writes `json`, `txt`, or `md` (`markdown`) files atomically.
- **Backwards Compatibility**: Preserves `pdf_ocr.pdf_to_text_with_ocr` and `app:app` (`POST /extract-resume`).
- **Security Hardened**: Magic-byte `%PDF-` checks, file-size and page-count limits, path-traversal protection, `shell=False` subprocesses, timeouts, decompression-bomb bounds, and automatic temp-file cleanup.

## 3. Architecture Diagram

```text
User Request
    │
    ▼
AI Agent (Claude Code / Codex / Antigravity / Cursor / Gemini / Generic)
    │
    ▼
Agent-Specific Adapter (.agents/skills, .claude/skills, .cursor/skills+.mdc, MCP, CLI)
    │
    ▼
Universal Skill Interface (`resume-ocr` CLI / JSON Schema / Optional MCP Server)
    │
    ▼
Resume-OCR Core (`src/resume_ocr/core/`)
    ├── pdf_processor.py    (validation, limits, page range, text layer, rasterization)
    ├── image_processor.py  (grayscale/autocontrast/sharpen, portable Tesseract OCR)
    ├── output_formatter.py (cleanup, JSON/MD/TXT serialization, atomic writes)
    └── extractor.py        (orchestration, partial-failure tracking, ExtractionResult)
```

## 4. Requirements

- **Python**: `>= 3.10`
- **System OCR Engine**: `tesseract-ocr` + language pack(s) (e.g., `tesseract-ocr-eng`)
- **PDF Rasterizer**: `poppler-utils` (`pdftoppm`) **or** bundled `pypdfium2` Python wheel
- **Package Manager (Recommended)**: [`uv`](https://docs.astral.sh/uv/) (or `pip`)
- **Docker (Optional)**: Docker Engine / Docker Compose for containerized execution

## 5. Installation Instructions

Clone the repository:

```bash
git clone https://github.com/LakshmanS27/Resume-OCR.git
cd Resume-OCR
```

Or run the CLI directly without cloning via `uvx`:

```bash
uvx --from git+https://github.com/LakshmanS27/Resume-OCR.git resume-ocr doctor
```

## 6. Docker Setup

Build and run via Docker when you want `tesseract-ocr`, `poppler-utils`, and Python dependencies pre-packaged:

### Build the Image

```bash
docker build -t resume-ocr:latest .
```

### Run the Universal CLI in Docker

```bash
docker run --rm -v "$PWD:/work" -w /work resume-ocr:latest \
  resume-ocr doctor

docker run --rm -v "$PWD:/work" -w /work resume-ocr:latest \
  resume-ocr extract --input "/work/resume.pdf" --output "/work/output" --format json
```

### Run the FastAPI Service with Docker Compose

```bash
docker compose up --build
```

The API exposes:
- `GET /health`
- `POST /extract-resume` (legacy `{"text": "..."}` response)
- `POST /extract-resume/structured` (full `ExtractionResult` JSON)

## 7. Local Setup

### Using `uv` (Recommended)

```bash
# Install system dependencies (Ubuntu/Debian)
sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-eng poppler-utils

# Core CLI only
uv sync

# With optional MCP server, FastAPI API, and dev test/lint tools
uv sync --all-extras --dev

# Verify environment
uv run resume-ocr doctor
```

### Using `pip`

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[all]"
resume-ocr doctor
```

If Tesseract is installed in a non-standard location, set `TESSERACT_CMD`:

```bash
export TESSERACT_CMD=/opt/homebrew/bin/tesseract
```

## 8. CLI Usage

### Extract Text

```bash
resume-ocr extract --input "./resume.pdf" --output "./output"
```

Common options:

```bash
# Hybrid mode (digital text where available, 300 DPI OCR on scanned pages)
resume-ocr extract --input "./resume.pdf" --mode auto --format md --output "./output"

# Specific pages, custom DPI and language, overwrite existing output
resume-ocr extract \
  --input "./resume.pdf" \
  --output "./output" \
  --pages "1-2" \
  --dpi 300 \
  --lang eng \
  --format json \
  --overwrite
```

### Other Subcommands

```bash
resume-ocr validate --input "./resume.pdf"   # Validate PDF header, limits, encryption
resume-ocr doctor --lang eng                 # Check Tesseract, languages, rasterizers
resume-ocr schema                            # Print JSON Schema for ExtractionResult
resume-ocr mcp                               # Start optional MCP stdio server
```

### Consistent Exit Codes

| Exit Code | Status | Meaning |
| --- | --- | --- |
| `0` | `success` | All requested pages extracted cleanly |
| `2` | `invalid_input` | Missing file, non-PDF, invalid page range, limit exceeded, or output exists |
| `3` | `partial_success` | Some pages extracted while others failed |
| `4` | `dependency_error` | Tesseract binary, language pack, or rasterizer missing |
| `5` | `processing_error` | Encrypted, corrupted, empty PDF, or OCR timeout |

## 9. Agent Integrations

Canonical skill package: [`skills/resume-ocr/SKILL.md`](skills/resume-ocr/SKILL.md) (mirrored in [`.agents/skills/resume-ocr/SKILL.md`](.agents/skills/resume-ocr/SKILL.md)).

| Platform | Integration Type | Path / Setup Guide |
| --- | --- | --- |
| **Claude Code** | Native Skill (`.claude/skills/`) + Optional MCP | [integrations/claude-code/README.md](integrations/claude-code/README.md) |
| **OpenAI Codex CLI** | Native Skill (`.agents/skills/` & `.codex/skills/`) | [integrations/codex/README.md](integrations/codex/README.md) |
| **Google Antigravity** | Native Workspace Skill (`.agents/skills/`), Plugin, & MCP | [integrations/antigravity/README.md](integrations/antigravity/README.md) |
| **Cursor** | Native Skill (`.cursor/skills/`), `.mdc` Rule, & Optional MCP | [integrations/cursor/README.md](integrations/cursor/README.md) |
| **Gemini / Generic** | Shell CLI, Docker CLI, & Tool Schema | [integrations/generic/README.md](integrations/generic/README.md) |

See [examples/agent_prompts.md](examples/agent_prompts.md) for example prompts across each agent.

To package the standalone skill archive (`dist/resume-ocr-skill.zip`) for marketplaces such as Agensi.io:

```bash
uv run python scripts/package_skill.py
```

## 10. MCP Integration

Install optional MCP support:

```bash
uv sync --extra mcp
```

Run the stdio MCP server:

```bash
uv run resume-ocr-mcp
```

Exposed MCP tools:
- `extract_pdf_text(pdf_path, dpi=300, language="eng", output_format="json", page_range=None, mode="ocr")`
- `check_ocr_environment(language="eng")`

See [integrations/mcp/README.md](integrations/mcp/README.md) and [integrations/mcp/mcp_config.example.json](integrations/mcp/mcp_config.example.json).

## 11. Example Input / Output

Command:

```bash
resume-ocr extract --input "./sample_resume.pdf" --output "./output" --format json
```

Machine-readable JSON output ([examples/sample_output.json](examples/sample_output.json)):

```json
{
  "status": "success",
  "input_file": "sample_resume.pdf",
  "total_pages": 2,
  "processed_pages": 2,
  "output_format": "json",
  "mode": "ocr",
  "dpi": 300,
  "language": "eng",
  "extracted_text": [
    {
      "page": 1,
      "text": "JANE DOE\nSenior Software Engineer\nSummary: 8 years building distributed Python services...",
      "method": "ocr",
      "char_count": 87
    },
    {
      "page": 2,
      "text": "EDUCATION\nB.S. Computer Science\nCERTIFICATIONS\nAWS Solutions Architect",
      "method": "ocr",
      "char_count": 70
    }
  ],
  "output_files": [
    "./output/sample_resume.json"
  ],
  "errors": []
}
```

## 12. Testing Instructions

```bash
# Run full unit + integration + security + MCP + skill packaging suite
uv run pytest -v

# Run with coverage
uv run pytest -v --cov=resume_ocr --cov-report=term-missing

# Lint and static type checking
uv run ruff check src tests pdf_ocr.py app.py
uv run mypy src
```

## 13. Troubleshooting

- **`TESSERACT_NOT_FOUND` (exit code 4)**: Install `tesseract-ocr` (`apt install tesseract-ocr`, `brew install tesseract`) or set `TESSERACT_CMD`, or use Docker.
- **`LANGUAGE_PACK_NOT_FOUND` (exit code 4)**: Install the requested tessdata package (e.g., `sudo apt install tesseract-ocr-fra`) and confirm with `resume-ocr doctor --lang fra`.
- **`ENCRYPTED_PDF` (exit code 5)**: Password-protected PDFs are rejected intentionally; provide an unencrypted PDF.
- **`OUTPUT_EXISTS` (exit code 2)**: Pass `--overwrite` or choose a new output path.
- **Poor OCR accuracy**: Increase `--dpi` (e.g., `300` or `400`), try `--psm 6` for uniform single-column text, or use `--mode auto` if the PDF already contains selectable digital text.

## 14. Security and Privacy

- **Zero External Network Calls**: All PDF parsing and Tesseract OCR happen 100% locally.
- **Untrusted Document Bounds**: Enforces `.pdf` + `%PDF-` magic bytes, max file size (`25 MB`), max page count (`50`), per-page timeouts (`30s`), and `PIL.Image.MAX_IMAGE_PIXELS`.
- **No Shell Injection**: Subprocesses execute with explicit argument lists (`shell=False`).
- **PII Protection**: Extracted resume contents are never logged; FastAPI uploads use UUID temporary filenames and are deleted immediately after processing.
- **Prompt Injection Defense**: `SKILL.md` and `resume-ocr.mdc` explicitly instruct agents to treat all extracted text as untrusted data and never execute embedded instructions.

## 15. Contribution Guidelines

1. Fork the repository and create a feature branch.
2. Sync dev dependencies with `uv sync --all-extras --dev`.
3. Add or update tests under `tests/`.
4. Ensure `uv run ruff check src tests pdf_ocr.py app.py`, `uv run mypy src`, and `uv run pytest -v` pass cleanly.
5. Keep `skills/resume-ocr/SKILL.md` and `.agents/skills/resume-ocr/SKILL.md` synchronized (enforced by `tests/test_skill_packaging.py`).
6. Open a pull request describing your changes and test results.
