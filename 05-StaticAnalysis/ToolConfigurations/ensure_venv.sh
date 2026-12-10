#!/usr/bin/env bash
# Create/refresh the project venv at 05-StaticAnalysis/.venv with pinned tools.
# Never calls sudo. Idempotent: skips pip when requirements.txt is unchanged.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SA="$ROOT/05-StaticAnalysis"
VENV="$SA/.venv"
REQ="$SA/ToolConfigurations/requirements.txt"
STAMP="$VENV/.requirements.sha256"

if [ ! -x "$VENV/bin/python" ]; then
  python3 -m venv "$VENV"
fi

want="$(sha256sum "$REQ" | cut -d' ' -f1)"
have="$(cat "$STAMP" 2>/dev/null || true)"
if [ "$want" != "$have" ]; then
  "$VENV/bin/pip" install -q --disable-pip-version-check -r "$REQ"
  echo "$want" > "$STAMP"
fi
