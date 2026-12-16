#!/usr/bin/env bash
set -euo pipefail

# Portable runner for the Resume-OCR skill.
# Priority:
#   1. Local `resume-ocr` on PATH
#   2. Local repo checkout via `uv run`
#   3. Zero-clone ephemeral install via `uvx --from git+https://github.com/LakshmanS27/Resume-OCR.git`
#   4. Local or published Docker image (`resume-ocr:latest` or `ghcr.io/lakshmans27/resume-ocr:latest`)

if command -v resume-ocr >/dev/null 2>&1; then
  exec resume-ocr "$@"
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../../.." 2>/dev/null && pwd || true)"

if [ -n "${REPO_ROOT}" ] && command -v uv >/dev/null 2>&1 && [ -f "${REPO_ROOT}/pyproject.toml" ]; then
  exec uv run --project "${REPO_ROOT}" resume-ocr "$@"
fi

if command -v uvx >/dev/null 2>&1; then
  exec uvx --from "git+https://github.com/LakshmanS27/Resume-OCR.git" resume-ocr "$@"
fi

if command -v docker >/dev/null 2>&1; then
  if docker image inspect resume-ocr:latest >/dev/null 2>&1; then
    exec docker run --rm -v "${PWD}:/work" -w /work resume-ocr:latest resume-ocr "$@"
  fi
  exec docker run --rm -v "${PWD}:/work" -w /work ghcr.io/lakshmans27/resume-ocr:latest resume-ocr "$@"
fi

echo '{"status":"error","errors":[{"page":null,"code":"RUNNER_NOT_FOUND","message":"Install resume-ocr, uv/uvx, or Docker."}]}' >&2
exit 4
