# OpenAI Codex CLI Integration

**Integration type:** Native Agent Skill (`.agents/skills/` and `.codex/skills/`)

OpenAI Codex CLI discovers skills using the open Agent Skills `SKILL.md` format from
`.agents/skills/` and `.codex/skills/` (project-scoped) as well as `~/.codex/skills/` (global).

## Installation

### Inside this repository

This repository already ships `.agents/skills/resume-ocr/SKILL.md`, so Codex discovers it
automatically when launched inside the `Resume-OCR` directory.

### In another project

```bash
mkdir -p .codex/skills
cp -r /path/to/Resume-OCR/skills/resume-ocr .codex/skills/resume-ocr
```

### Global installation

```bash
mkdir -p ~/.codex/skills
cp -r /path/to/Resume-OCR/skills/resume-ocr ~/.codex/skills/resume-ocr
```

## Example Usage in Codex

```text
Use the resume-ocr skill to extract text from ./scanned_resume.pdf into ./output/resume.json
```

Codex will read `.agents/skills/resume-ocr/SKILL.md` (or `.codex/skills/resume-ocr/SKILL.md`),
validate the PDF, invoke `resume-ocr extract`, and inspect the JSON response before answering.
