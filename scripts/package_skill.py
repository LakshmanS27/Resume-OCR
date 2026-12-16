"""Build a clean, marketplace-ready `.zip` archive from `skills/resume-ocr/`."""

from __future__ import annotations

import argparse
import re
import stat
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SKILL_DIR = ROOT / "skills" / "resume-ocr"
DEFAULT_OUTPUT = ROOT / "dist" / "resume-ocr-skill.zip"

_EXCLUDED_PARTS = {"__pycache__", ".DS_Store", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
_NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")


def validate_skill_bundle(skill_dir: Path) -> None:
    """Verify required SKILL.md structure and agentskills.io frontmatter rules."""
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        raise FileNotFoundError(f"Missing required SKILL.md at {skill_md}")

    content = skill_md.read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", content, flags=re.DOTALL)
    if match is None:
        raise ValueError("SKILL.md must begin with YAML frontmatter enclosed by --- lines.")

    frontmatter = match.group(1)
    name_match = re.search(r"^name:\s*(\S+)\s*$", frontmatter, flags=re.MULTILINE)
    if not name_match:
        raise ValueError("SKILL.md frontmatter missing required 'name' field.")
    name = name_match.group(1).strip("'\"")
    if not _NAME_RE.fullmatch(name):
        raise ValueError(f"Invalid skill name '{name}'. Must match agentskills.io naming rules.")
    if name != skill_dir.name:
        raise ValueError(f"Skill name '{name}' must match directory name '{skill_dir.name}'.")
    if not re.search(r"^description:\s*.+", frontmatter, flags=re.MULTILINE):
        raise ValueError("SKILL.md frontmatter missing required 'description' field.")


def package_skill(skill_dir: Path = DEFAULT_SKILL_DIR, output_zip: Path = DEFAULT_OUTPUT) -> Path:
    """Package `skill_dir` into a clean zip archive rooted at `<skill_dir.name>/`."""
    validate_skill_bundle(skill_dir)
    output_zip.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(skill_dir.rglob("*")):
            if not file_path.is_file():
                continue
            rel = file_path.relative_to(skill_dir)
            if any(part in _EXCLUDED_PARTS or part.endswith(".pyc") for part in rel.parts):
                continue

            arcname = (Path(skill_dir.name) / rel).as_posix()
            data = file_path.read_bytes()
            info = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
            info.create_system = 3  # Unix permissions
            mode = 0o755 if file_path.suffix == ".sh" else 0o644
            info.external_attr = (stat.S_IFREG | mode) << 16
            zf.writestr(info, data)

    return output_zip


def main() -> int:
    parser = argparse.ArgumentParser(description="Package Resume-OCR skill into a .zip bundle.")
    parser.add_argument("--skill-dir", type=Path, default=DEFAULT_SKILL_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    out = package_skill(args.skill_dir, args.output)
    print(f"Created skill archive: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
