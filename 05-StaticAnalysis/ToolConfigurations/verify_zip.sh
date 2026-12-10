#!/usr/bin/env bash
# Verify the team's geant4-v11.5.0.zip against the pinned SHA-256 and commit (REQ-003),
# compare its examples/basic/B1/ with the snapshot, and update 07-Evidence/RepositoryVersion.md.
#
# Usage: bash 05-StaticAnalysis/ToolConfigurations/verify_zip.sh <path/to/geant4-v11.5.0.zip>
#        [--snapshot DIR] [--repo-version-file FILE]
# Exit: 0 all match; 1 mismatch or B1 differences (listed); 2 ZIP not found/unreadable.
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <zip> [--snapshot DIR] [--repo-version-file FILE]" >&2
  exit 2
fi

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TC="$ROOT/05-StaticAnalysis/ToolConfigurations"
PY="$ROOT/05-StaticAnalysis/.venv/bin/python"
[ -x "$PY" ] || PY="python3"

# Paths are resolved relative to the caller's directory; defaults come from --root.
ZIP="$1"; shift
if [ ! -f "$ZIP" ]; then
  echo "ZIP not found: $ZIP"
  exit 2
fi

exec env PYTHONPATH="$TC" "$PY" -m sa.zipcheck "$ZIP" --root "$ROOT" "$@"
