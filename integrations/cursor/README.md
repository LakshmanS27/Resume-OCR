# Cursor IDE Integration

**Integration type:** Native Skill (`.cursor/skills/`), Cursor Rule (`.cursor/rules/*.mdc`), and
Optional MCP (`.cursor/mcp.json`)

Cursor supports both the open Agent Skills `SKILL.md` standard (`.cursor/skills/`) and native
`.mdc` rules (`.cursor/rules/`).

## Installation

### 1. Install the Cursor Skill

```bash
mkdir -p .cursor/skills
cp -r /path/to/Resume-OCR/skills/resume-ocr .cursor/skills/resume-ocr
```

### 2. Install the Cursor Rule (`.mdc`)

```bash
mkdir -p .cursor/rules
cp /path/to/Resume-OCR/integrations/cursor/resume-ocr.mdc .cursor/rules/resume-ocr.mdc
```

The included [resume-ocr.mdc](./resume-ocr.mdc) uses `alwaysApply: false` with a `description`
trigger so it loads dynamically only when PDF/resume OCR tasks arise.

### 3. Optional MCP Server (`.cursor/mcp.json`)

Copy [../mcp/mcp_config.example.json](../mcp/mcp_config.example.json) to `.cursor/mcp.json` and
point `--project` to your local `Resume-OCR` directory.

## Example Prompt in Cursor Agent

```text
@resume-ocr Extract text from ./docs/scanned_cv.pdf and write Markdown output to ./output/cv.md
```
