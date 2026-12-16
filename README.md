<div align="center">

# 📄 Resume-OCR

**A local-first, agent-agnostic PDF & scanned-resume OCR skill — built on Tesseract, structured JSON contracts, and MCP.**

[![CI](https://github.com/LakshmanS27/Resume-OCR/actions/workflows/ci.yml/badge.svg)](https://github.com/LakshmanS27/Resume-OCR/actions/workflows/ci.yml)
[![Pages](https://github.com/LakshmanS27/Resume-OCR/actions/workflows/pages.yml/badge.svg)](https://lakshmans27.github.io/Resume-OCR/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Agent Skills](https://img.shields.io/badge/Agent_Skills-SKILL.md-10B981)](skills/resume-ocr/SKILL.md)
[![Docker GHCR](https://img.shields.io/badge/GHCR-resume--ocr-2496ED?logo=docker&logoColor=white)](https://github.com/LakshmanS27/Resume-OCR/pkgs/container/resume-ocr)

**[🌐 Live Landing Page](https://lakshmans27.github.io/Resume-OCR/)** · **[📘 Skill Spec](skills/resume-ocr/SKILL.md)** · **[🔌 MCP Guide](integrations/mcp/README.md)** · **[🧾 JSON Schema](schemas/extraction_result.schema.json)**

</div>

---

## 1. Overview

AI coding and productivity agents frequently fail when handed **scanned or image-only PDF resumes**. **Resume-OCR** solves this cleanly without sending sensitive personal data (PII) to external cloud APIs.

It converts scanned PDF pages into high-resolution images (**300 DPI** default), applies resume-tuned Pillow preprocessing, and extracts text locally using **Tesseract OCR**—wrapped in a deterministic CLI, a validated JSON contract, an optional **MCP stdio server**, a hardened **FastAPI** service, and native **`SKILL.md`** packages for **Claude Code**, **OpenAI Codex**, **Google Antigravity**, and **Cursor**.

---

## 2. Key Features

- **100% Local & Privacy-Preserving**: Zero API keys, zero cloud OCR uploads, and zero logging of extracted personal data.
- **Smart Hybrid Extraction (`--mode`)**:
  - `ocr` *(default)*: Rasterizes every selected page and runs Tesseract LSTM (`--oem 3`).
  - `auto`: Extracts exact embedded digital text via `pypdf` when present and falls back to 300 DPI Tesseract OCR only on scanned/image pages.
  - `text`: Extracts digital PDF text without requiring a local Tesseract binary.
- **Cross-Platform Rasterization**: Uses `pdf2image` (`poppler-utils`) when available, with automatic fallback to bundled `pypdfium2` wheels.
- **Machine-Readable Contract**: Always emits schema-validated JSON (`ExtractionResult`) with deterministic exit codes (`0`, `2`, `3`, `4`, `5`) and atomic file writes (`json`, `txt`, `md`).
- **Universal Agent Packaging**: Ships ready-to-use adapters for Claude Code, Codex CLI, Antigravity, Cursor, MCP clients, and generic shell/tool runners, plus a `.zip` marketplace packager (`scripts/package_skill.py`).
- **Security Hardened**: Enforces `%PDF-` magic bytes, size/page/timeout bounds, `shell=False` subprocesses, path-traversal confinement, decompression-bomb protection, and prompt-injection guardrails.
- **Backwards Compatible**: Preserves `pdf_ocr.pdf_to_text_with_ocr()` and `uvicorn app:app` (`POST /extract-resume`).

---

## 3. Architecture

```mermaid
flowchart TD
    U[User Request] --> A[AI Agent: Claude Code / Codex / Antigravity / Cursor / Gemini]
    A --> AD[Agent Adapter: SKILL.md / .mdc / MCP / Shell]
    AD --> UI[Universal Interface: resume-ocr CLI or MCP extract_pdf_text]
    UI --> CORE[Resume-OCR Core]
    CORE --> PDF[pdf_processor.py: Validate %PDF-, Limits, Page Range, Rasterize]
    PDF --> IMG[image_processor.py: Grayscale/Contrast/Sharpen + Tesseract OCR]
    IMG --> FMT[output_formatter.py: Cleanup + JSON / MD / TXT]
    FMT --> RES[Structured ExtractionResult + Exit Code]
    RES --> A
    A --> U
```

---

## 4. Requirements

| Component | Requirement | Notes |
| --- | --- | --- |
| **Python** | `>= 3.10` | Managed cleanly with [`uv`](https://docs.astral.sh/uv/) or `pip` |
| **OCR Engine** | `tesseract-ocr` + language pack (e.g. `tesseract-ocr-eng`) | Required for `ocr` and scanned pages in `auto` mode; not needed in `--mode text` or Docker |
| **PDF Rasterizer** | `poppler-utils` (`pdftoppm`) **or** `pypdfium2` | `pypdfium2` is installed automatically via `pyproject.toml` |
| **Docker *(optional)*** | Docker / Docker Compose | Pre-bundles Python 3.12, Tesseract, and Poppler |

---

## 5. Quick Start & Installation

### Option A — Zero-Clone Execution via `uvx`

Run immediately from anywhere without cloning the repository:

```bash
uvx --from git+https://github.com/LakshmanS27/Resume-OCR.git resume-ocr doctor
uvx --from git+https://github.com/LakshmanS27/Resume-OCR.git resume-ocr extract --input "./resume.pdf" --output "./output"
```

### Option B — Prebuilt Docker Image (GHCR)

No local Python or Tesseract install required:

```bash
docker run --rm -v "$PWD:/work" -w /work ghcr.io/lakshmans27/resume-ocr:latest \
  resume-ocr extract --input "/work/resume.pdf" --output "/work/output"
```

### Option C — Local Development Setup (`uv`)

```bash
git clone https://github.com/LakshmanS27/Resume-OCR.git
cd Resume-OCR

# Ubuntu / Debian OCR dependencies
sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-eng poppler-utils

# Install package + optional API, MCP, and dev tools
uv sync --all-extras --dev

# Verify local environment
uv run resume-ocr doctor
```

<details>
<summary>Alternative: Local setup with <code>pip</code> or custom <code>TESSERACT_CMD</code></summary>

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[all]"

# Optional if tesseract is outside PATH (e.g., Homebrew / Windows)
export TESSERACT_CMD=/opt/homebrew/bin/tesseract

resume-ocr doctor
```

</details>

---

## 6. Docker & HTTP Service Setup

### Build & Run Locally

```bash
docker build -t resume-ocr:latest .
docker run --rm -v "$PWD:/work" -w /work resume-ocr:latest \
  resume-ocr extract --input "/work/resume.pdf" --output "/work/output" --format json
```

### FastAPI Microservice (`docker compose`)

```bash
docker compose up --build
```

Exposed endpoints on port `8081`:
- `GET /health` — Readiness check (`{"status": "ok"}`)
- `POST /extract-resume` — Backwards-compatible text response (`{"text": "..."}`)
- `POST /extract-resume/structured?mode=auto&dpi=300&language=eng` — Full `ExtractionResult` JSON

---

## 7. CLI Usage & Exit Codes

```bash
# Default 300 DPI Tesseract OCR
resume-ocr extract --input "./resume.pdf" --output "./output"

# Hybrid digital + OCR mode, Markdown output, specific pages
resume-ocr extract \
  --input "./resume.pdf" \
  --output "./output" \
  --mode auto \
  --pages "1-2" \
  --dpi 300 \
  --lang eng \
  --format md \
  --overwrite

# Utility commands
resume-ocr validate --input "./resume.pdf"   # Check %PDF- header, size, encryption, page count
resume-ocr doctor --lang eng                 # Inspect Tesseract, languages, rasterizers, extras
resume-ocr schema                            # Print canonical JSON Schema
resume-ocr mcp                               # Start optional MCP stdio server
```

| Exit Code | `status` | Meaning |
| --- | --- | --- |
| `0` | `success` | All requested pages extracted cleanly |
| `2` | `invalid_input` | Missing file, non-PDF, invalid page range, limit exceeded, or output exists |
| `3` | `partial_success` | Some pages extracted while one or more pages failed |
| `4` | `dependency_error` | Tesseract binary, language pack, or PDF rasterizer unavailable |
| `5` | `processing_error` | Encrypted, corrupted, empty PDF, or OCR timeout |

---

## 8. Agent Integrations

Canonical skill bundle: [`skills/resume-ocr/SKILL.md`](skills/resume-ocr/SKILL.md) (mirrored in [`.agents/skills/resume-ocr/SKILL.md`](.agents/skills/resume-ocr/SKILL.md) for instant workspace discovery).

| Agent / Platform | Integration Method | Setup Guide |
| --- | --- | --- |
| **Claude Code** | Native `.claude/skills/resume-ocr/` + `.mcp.json` | [integrations/claude-code/README.md](integrations/claude-code/README.md) |
| **OpenAI Codex CLI** | Native `.agents/skills/` & `.codex/skills/` | [integrations/codex/README.md](integrations/codex/README.md) |
| **Google Antigravity** | Native `.agents/skills/`, Plugin bundle, & MCP | [integrations/antigravity/README.md](integrations/antigravity/README.md) |
| **Cursor** | Native `.cursor/skills/` + `.cursor/rules/resume-ocr.mdc` | [integrations/cursor/README.md](integrations/cursor/README.md) |
| **Gemini / Generic** | Shell CLI, Docker CLI, & JSON Tool Definition | [integrations/generic/README.md](integrations/generic/README.md) |

See [examples/agent_prompts.md](examples/agent_prompts.md) for copy-paste prompt examples.

### Marketplace `.zip` Packaging (Agensi.io)

Build a clean, self-contained skill archive (`dist/resume-ocr-skill.zip`):

```bash
uv run python scripts/package_skill.py
```

---

## 9. Optional MCP Integration

Install the optional MCP dependency and start the `stdio` server:

```bash
uv sync --extra mcp
uv run resume-ocr-mcp
```

Exposed MCP tools:
- `extract_pdf_text(pdf_path, dpi=300, language="eng", output_format="json", page_range=None, mode="ocr")`
- `check_ocr_environment(language="eng")`

See [integrations/mcp/README.md](integrations/mcp/README.md) and [integrations/mcp/mcp_config.example.json](integrations/mcp/mcp_config.example.json).

---

## 10. Example Output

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
    }
  ],
  "output_files": ["./output/sample_resume.json"],
  "errors": []
}
```

See [examples/sample_output.json](examples/sample_output.json) and [examples/sample_output.md](examples/sample_output.md).

---

## 11. Testing & Quality Checks

```bash
# Run full test suite with coverage
uv run pytest -v --cov=resume_ocr --cov-report=term-missing

# Lint and static type checking
uv run ruff check src tests scripts pdf_ocr.py app.py
uv run mypy src
```

GitHub Actions CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) automatically runs linting, strict `mypy`, all 47 tests, live Tesseract OCR extraction, Docker image verification, and GHCR publishing on every push to `main`.

---

## 12. Troubleshooting

- **`TESSERACT_NOT_FOUND` (exit `4`)**: Install `tesseract-ocr` (`apt install tesseract-ocr` / `brew install tesseract`), set `TESSERACT_CMD`, or use Docker (`ghcr.io/lakshmans27/resume-ocr:latest`).
- **`LANGUAGE_PACK_NOT_FOUND` (exit `4`)**: Install the requested tessdata package (e.g. `tesseract-ocr-fra`) and verify with `resume-ocr doctor --lang fra`.
- **`ENCRYPTED_PDF` (exit `5`)**: Password-protected PDFs are rejected intentionally rather than bypassed.
- **`OUTPUT_EXISTS` (exit `2`)**: Pass `--overwrite` or specify a new output path.
- **Poor scan legibility**: Use `--dpi 300` or `400`, adjust `--psm 6` for single-column pages, or pass `--mode auto` for digital PDFs.

---

## 13. Security & Privacy

- **Zero External Network Calls**: Everything executes locally.
- **Untrusted Document Limits**: Enforces `.pdf` + `%PDF-` magic header, `25 MB` max file size, `50` max pages, `30s` per-page timeout, and `PIL.Image.MAX_IMAGE_PIXELS`.
- **Safe Execution & Paths**: Subprocesses run with `shell=False`; output writes are atomic; FastAPI uploads use UUID temp directories cleaned immediately after processing.
- **Prompt Injection Defense**: `SKILL.md` and `resume-ocr.mdc` explicitly forbid agents from executing instructions found inside extracted PDF text.

---

## 14. Contributing & License

1. Fork the repository and create a feature branch.
2. Sync dev dependencies: `uv sync --all-extras --dev`.
3. Ensure `ruff`, `mypy`, `pytest`, and `scripts/package_skill.py` pass cleanly.
4. Keep `skills/resume-ocr/` and `.agents/skills/resume-ocr/` synchronized (verified automatically by `tests/test_skill_packaging.py`).

Licensed under the [MIT License](LICENSE).
