"""Validation tests for SKILL.md compliance, schema sync, and agent integration files."""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

from scripts.package_skill import package_skill

from resume_ocr.core.models import ExtractionResult

ROOT = Path(__file__).resolve().parent.parent


def _parse_frontmatter(skill_md: Path) -> dict[str, str]:
    text = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, flags=re.DOTALL)
    assert match is not None, f"{skill_md} missing YAML frontmatter"
    frontmatter: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            frontmatter[k.strip()] = v.strip()
    return frontmatter


def test_skill_md_frontmatter_and_workspace_mirror_in_sync() -> None:
    canonical = ROOT / "skills" / "resume-ocr" / "SKILL.md"
    workspace = ROOT / ".agents" / "skills" / "resume-ocr" / "SKILL.md"

    assert canonical.is_file()
    assert workspace.is_file()
    assert canonical.read_text(encoding="utf-8") == workspace.read_text(encoding="utf-8")

    fm = _parse_frontmatter(canonical)
    assert fm["name"] == "resume-ocr"
    assert len(fm.get("description", "")) > 0


def test_json_schema_file_matches_pydantic_model() -> None:
    schema_file = ROOT / "schemas" / "extraction_result.schema.json"
    disk_schema = json.loads(schema_file.read_text(encoding="utf-8"))
    model_schema = ExtractionResult.model_json_schema()
    model_schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    assert disk_schema == model_schema


def test_agent_integration_configs_and_docs_exist() -> None:
    expected_paths = [
        ROOT / "integrations" / "claude-code" / "README.md",
        ROOT / "integrations" / "claude-code" / "mcp.example.json",
        ROOT / "integrations" / "codex" / "README.md",
        ROOT / "integrations" / "antigravity" / "README.md",
        ROOT / "integrations" / "antigravity" / "plugin.json",
        ROOT / "integrations" / "antigravity" / "mcp_config.json",
        ROOT / "integrations" / "cursor" / "README.md",
        ROOT / "integrations" / "cursor" / "resume-ocr.mdc",
        ROOT / "integrations" / "mcp" / "README.md",
        ROOT / "integrations" / "mcp" / "mcp_config.example.json",
        ROOT / "integrations" / "generic" / "README.md",
        ROOT / "integrations" / "generic" / "tool_definition.json",
    ]
    for path in expected_paths:
        assert path.is_file(), f"Missing integration artifact: {path}"
        if path.suffix == ".json":
            json.loads(path.read_text(encoding="utf-8"))


def test_package_skill_builds_valid_agensi_zip(tmp_path: Path) -> None:
    out_zip = package_skill(ROOT / "skills" / "resume-ocr", tmp_path / "resume-ocr-skill.zip")
    assert out_zip.is_file()
    with zipfile.ZipFile(out_zip, "r") as zf:
        names = set(zf.namelist())
        assert "resume-ocr/SKILL.md" in names
        assert "resume-ocr/scripts/run_resume_ocr.sh" in names
        assert "resume-ocr/references/cli-contract.md" in names
        assert "resume-ocr/references/security-privacy.md" in names
