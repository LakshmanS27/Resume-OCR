# Generic & Gemini Agent Integration

**Integration type:** Command-based CLI (`resume-ocr`), Docker CLI, or Function/Tool Calling Schema

Any AI agent or orchestration framework (Google Gemini ADK, Gemini CLI, LangGraph, CrewAI, custom
tool-calling runners) that can execute shell commands or bind JSON tool schemas can invoke
Resume-OCR directly.

## 1. Direct CLI Invocation

```bash
resume-ocr extract --input "./resume.pdf" --output "./output" --format json
```

Always read `stdout` as JSON (matching `schemas/extraction_result.schema.json`) and check the
process exit code (`0` = success, `3` = partial success, `2` = invalid input, `4` = missing
dependency, `5` = processing failure).

## 2. Docker Invocation (No Local Tesseract Required)

```bash
docker run --rm -v "$PWD:/work" -w /work resume-ocr:latest \
  resume-ocr extract --input "/work/resume.pdf" --output "/work/output"
```

## 3. Tool / Function Schema

Use [tool_definition.json](./tool_definition.json) to register `extract_pdf_text` in Gemini
function declarations, OpenAI tool schemas, or custom agent runtimes that wrap the CLI.
