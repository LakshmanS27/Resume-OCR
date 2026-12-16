# Claude Code Integration

**Integration type:** Native Agent Skill (`.claude/skills/`) + Optional MCP (`.mcp.json`)

Claude Code follows the Agent Skills open standard (`SKILL.md` with YAML frontmatter).

## Option A: Native Skill Installation

### Project-scoped (recommended for teams)

From your project root:

```bash
mkdir -p .claude/skills
cp -r /path/to/Resume-OCR/skills/resume-ocr .claude/skills/resume-ocr
```

### Personal / Global

```bash
mkdir -p ~/.claude/skills
cp -r /path/to/Resume-OCR/skills/resume-ocr ~/.claude/skills/resume-ocr
```

If Claude Code is already running, reload skills with:

```text
/reload-skills
```

## Option B: Optional MCP Server (`.mcp.json`)

Copy [mcp.example.json](./mcp.example.json) to `.mcp.json` in your project root and update the
repository path:

```json
{
  "mcpServers": {
    "resume-ocr": {
      "command": "uv",
      "args": [
        "run",
        "--project",
        "/absolute/path/to/Resume-OCR",
        "--extra",
        "mcp",
        "resume-ocr-mcp"
      ]
    }
  }
}
```

## Example Usage in Claude Code

- Natural prompt: `"Extract the text from ./candidates/alice_resume.pdf and save it as Markdown."`
- Explicit slash invocation: `"/resume-ocr Extract ./candidates/alice_resume.pdf with --mode auto"`
