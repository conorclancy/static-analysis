#!/usr/bin/env bash
# Single entry point for the B1 static-analysis pipeline (REQ-017).
# Usage: bash 05-StaticAnalysis/ToolConfigurations/run_all.sh [--until <step>]
# Steps (in order) are listed in STEPS below; --until stops after the named step.
# Skeleton created at setup; each slice adds its step implementation.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
SA="05-StaticAnalysis"
TC="$SA/ToolConfigurations"

STEPS=(snapshot revision tools inventory complexity cccc ck includes graphs scoring cppcheck verification evlocations findings)

UNTIL=""
while [ $# -gt 0 ]; do
  case "$1" in
    --until) UNTIL="${2:?--until needs a step name}"; shift 2 ;;
    -h|--help) echo "Usage: $0 [--until <step>]"; echo "Steps: ${STEPS[*]}"; exit 0 ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
done
if [ -n "$UNTIL" ] && [[ ! " ${STEPS[*]} " == *" $UNTIL "* ]]; then
  echo "Unknown step: $UNTIL (steps: ${STEPS[*]})" >&2; exit 2
fi

bash "$TC/ensure_venv.sh"

mkdir -p "$SA/RawResults"
LOG="$SA/RawResults/run_log.txt"
echo "# run_all.sh started $(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$LOG"
PY="$SA/.venv/bin/python"

# run_cmd <cmd...>: run a command, appending the command line, its output and exit code to
# run_log.txt (REQ-017). Returns the command's exit code.
run_cmd() {
  local rc=0
  printf '$ %s\n' "$*" >> "$LOG"
  "$@" >> "$LOG" 2>&1 || rc=$?
  printf '# exit %d\n' "$rc" >> "$LOG"
  return "$rc"
}

# pyrun <module> [args...]: run a sa.* module with the venv python.
pyrun() { run_cmd env PYTHONPATH="$TC" "$PY" -m "$@"; }

# --- steps (REQ order) -------------------------------------------------------------------
step_snapshot() { run_cmd bash "$TC/fetch_snapshot.sh"; }          # REQ-001
step_revision() { pyrun sa.revision --root .; }                    # REQ-002 (stops on MISMATCH)
# REQ-005: stops before any analysis if cppcheck/cccc/cloc/dot are missing; writes tools.md.
step_tools() { pyrun sa.tools --root .; }
step_inventory() { pyrun sa.complexity inventory --root .; }      # REQ-006
# REQ-007: lizard_functions.csv, cloc.csv, complexity_summary.csv, cc_over_guideline.csv
step_complexity() { pyrun sa.complexity complexity --root .; }
step_cccc() { pyrun sa.cccc --root .; }                            # REQ-008: RawResults/cccc/
# REQ-009/REQ-010: CKMetrics/working/<Class>.md, ck_parse_diagnostics.txt, ck_metrics.csv
step_ck() { run_cmd "$PY" "$TC/ck_metrics.py" --root .; }
step_includes() { pyrun sa.deps includes --root .; }               # REQ-011: RawResults/includes.txt
# REQ-012: RawResults/dependencies/{file,class}_deps.{dot,png}, class_deps.csv
step_graphs() { pyrun sa.deps graphs --root .; }
step_scoring() { pyrun sa.deps scoring --root .; }                 # REQ-013: scoring_chain.md
# REQ-014: RawResults/cppcheck.txt, cppcheck_classified.csv
step_cppcheck() { pyrun sa.cppcheck --root .; }
step_verification() { pyrun sa.verification search --root .; }    # REQ-015: verification_evidence.md
step_evlocations() { pyrun sa.verification evlocations --root .; } # REQ-016: ev_location_check.md
# REQ-018..020: Findings.md, 07-Evidence/EvidenceRegister_EV07.md, 07-Evidence/AIUsage.md
step_findings() { pyrun sa.findings --root .; }

for step in "${STEPS[@]}"; do
  fn="step_$step"
  if declare -F "$fn" >/dev/null; then
    start_ms=$(( ${EPOCHREALTIME/./} / 1000 ))
    rc=0
    "$fn" || rc=$?
    if [ "$rc" -eq 0 ]; then
      el=$(( ${EPOCHREALTIME/./} / 1000 - start_ms ))
      printf '[ok] %s (%d.%01ds)\n' "$step" $((el / 1000)) $(((el % 1000) / 100))
    else
      echo "[FAIL] $step: exit $rc (last lines of $LOG follow)"
      tail -n 6 "$LOG" | sed 's/^/  /'
      exit "$rc"
    fi
  else
    echo "[skip] $step (not implemented yet)"
  fi
  if [ "$step" = "$UNTIL" ]; then break; fi
done

# Summary of the files written (design.md).
echo "Files written (see $LOG for every command and its exit code):"
for f in 07-Evidence/RepositoryVersion.md "$TC/tools.md" "$SA/RawResults"/*.txt "$SA/RawResults"/*.csv \
  "$SA/RawResults"/*.md "$SA/RawResults/cccc/cccc.xml" "$SA/RawResults/dependencies"/* \
  "$SA/CKMetrics/ck_metrics.csv" "$SA/CKMetrics/working"/*.md "$SA/Findings.md" \
  07-Evidence/EvidenceRegister_EV07.md 07-Evidence/AIUsage.md; do
  if [ -e "$f" ]; then echo "  $f"; fi
done
