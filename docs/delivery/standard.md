# Standards

## Code conventions
- Python 3.10+, formatted with `ruff format`, linted with `ruff check` (both in the venv). Bash scripts use `set -euo pipefail` and pass `shellcheck` if available.
- No hard-coded absolute paths; everything is relative to the project root.
- Scripts never modify `snapshot/` and never call sudo.
- Every generated file starts with (or, for CSV, is accompanied in `run_log.txt` by) the command and revision that produced it.

## Testing rules
- Every REQ ID in reqs.md has at least one automated test that names the REQ ID in its title.
- Unit tests live in tests/unit; acceptance tests live in tests/acceptance. Run with `05-StaticAnalysis/.venv/bin/pytest`.
- Acceptance tests check outputs from the outside: file existence, CSV headers and row counts, cross-file consistency (e.g. WMC vs lizard CSV, file:line vs snapshot), exit codes.
- Network is needed once for the snapshot; tests reuse an existing snapshot.

## Definition of done
- The slice's check command passes.
- The testing agent has signed off every REQ the feature traces to.
- The user has approved it in the dashboard.
- Nothing in Findings.md sections 8–9 or the EV-07 evidence level was written by AI.
