#!/usr/bin/env bash
# Fetch a read-only sparse snapshot of Geant4 tag v11.5.0 (REQ-001).
#
# Usage: bash 05-StaticAnalysis/ToolConfigurations/fetch_snapshot.sh
#
# Result: snapshot/geant4-v11.5.0/ holding
#   examples/basic/B1/ (complete), every CMakeLists.txt and *.cmake under examples/,
#   source/**/include/ (Geant4 public headers), the top-level tests/ directory (if the tag
#   has one) and the top-level CMakeLists.txt.
# Provenance (clone command, checked-out commit, ls-remote output at fetch time, date) is
# written to snapshot/geant4-v11.5.0.fetch_info. Every file and directory is made read-only.
#
# If the snapshot already exists it is left untouched and nothing is downloaded.
# Never calls sudo. Needs network only for the first fetch.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

URL="https://github.com/Geant4/geant4"
TAG="v11.5.0"
SNAPROOT="snapshot"
DEST="$SNAPROOT/geant4-$TAG"
INFO="$SNAPROOT/geant4-$TAG.fetch_info"
PARTIAL="$SNAPROOT/.geant4-$TAG.partial"

SPARSE_PATTERNS=(
  "/CMakeLists.txt"
  "/examples/basic/B1/"
  "/examples/**/CMakeLists.txt"
  "/examples/**/*.cmake"
  "/source/**/include/"
  "/tests/"
)

if [ -d "$DEST" ] && [ -f "$INFO" ]; then
  echo "snapshot: $DEST already present (fetched $(sed -n 's/^date: //p' "$INFO")); not re-downloading"
  exit 0
fi
if [ -e "$DEST" ]; then
  echo "snapshot: $DEST exists but $INFO is missing (incomplete fetch?)." >&2
  echo "Remove it with: chmod -R u+w $SNAPROOT && rm -rf $DEST" >&2
  exit 1
fi

mkdir -p "$SNAPROOT"
if [ -e "$PARTIAL" ]; then
  chmod -R u+w "$PARTIAL"
  rm -rf "$PARTIAL"
fi

CLONE_CMD=(git clone --quiet --filter=blob:none --no-checkout --depth 1 --branch "$TAG" "$URL" "$PARTIAL")
echo "snapshot: ${CLONE_CMD[*]}"
"${CLONE_CMD[@]}"
git -C "$PARTIAL" sparse-checkout set --no-cone "${SPARSE_PATTERNS[@]}"
git -C "$PARTIAL" -c advice.detachedHead=false checkout --quiet "$TAG"
COMMIT="$(git -C "$PARTIAL" rev-parse HEAD)"
LSREMOTE="$(git ls-remote "$URL" "refs/tags/$TAG" "refs/tags/$TAG^{}" || true)"
rm -rf "$PARTIAL/.git"

if [ ! -d "$PARTIAL/examples/basic/B1" ]; then
  echo "snapshot: checkout has no examples/basic/B1; aborting" >&2
  exit 1
fi
mv "$PARTIAL" "$DEST"

{
  echo "# Provenance of $DEST (written by fetch_snapshot.sh)"
  echo "url: $URL"
  echo "tag: $TAG"
  echo "clone_command: ${CLONE_CMD[*]/$PARTIAL/$DEST}"
  echo "sparse_patterns: ${SPARSE_PATTERNS[*]}"
  echo "checkout_commit: $COMMIT"
  echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "ls_remote_command: git ls-remote $URL refs/tags/$TAG refs/tags/$TAG^{}"
  echo "ls_remote_output:"
  printf '%s\n' "$LSREMOTE" | sed 's/^/  /'
} > "$INFO"

chmod -R a-w "$DEST" "$INFO"
echo "snapshot: fetched $TAG at $COMMIT into $DEST (read-only)"
