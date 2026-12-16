# Google Antigravity Integration

**Integration type:** Native Workspace Skill (`.agents/skills/`), Plugin Bundle (`plugin.json`), and
Optional MCP (`mcp_config.json`)

Antigravity automatically discovers skills under `.agents/skills/<name>/SKILL.md` at the project
root and `~/.gemini/config/skills/<name>/SKILL.md` globally.

## Option A: Native Skill (Already Active in This Repo)

This repository includes `.agents/skills/resume-ocr/SKILL.md`, so Antigravity discovers it
automatically when working in this workspace.

To install globally across all workspaces:

```bash
mkdir -p ~/.gemini/config/skills
cp -r /path/to/Resume-OCR/skills/resume-ocr ~/.gemini/config/skills/resume-ocr
```

## Option B: Antigravity Plugin + MCP Bundle

To register Resume-OCR as an Antigravity plugin with MCP tool support:

```bash
mkdir -p ~/.gemini/config/plugins/resume-ocr/skills
cp /path/to/Resume-OCR/integrations/antigravity/plugin.json ~/.gemini/config/plugins/resume-ocr/
cp /path/to/Resume-OCR/integrations/antigravity/mcp_config.json ~/.gemini/config/plugins/resume-ocr/
cp -r /path/to/Resume-OCR/skills/resume-ocr ~/.gemini/config/plugins/resume-ocr/skills/
```

Update `/absolute/path/to/Resume-OCR` in `mcp_config.json` to your local clone path.

## Example Prompt

```text
Extract the text from ./resumes/candidate.pdf using resume-ocr and summarize any page errors.
```
