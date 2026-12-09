# Architecture

## Overview
A reproducible static-analysis pipeline for Geant4 Basic Example B1 at v11.5.0. Plain shell + Python scripts fetch a read-only source snapshot, run open-source analysis tools, post-process their output into CSV/DOT/Markdown evidence, and assemble a draft Findings.md. Nothing builds or runs Geant4. The deliverables are the output files themselves; the scripts exist so every number can be regenerated.

## Tech stack
- Bash (entry point `run_all.sh`, `verify_zip.sh`), Python 3 (post-processing, CK script, report generation).
- Python venv at `05-StaticAnalysis/.venv/`, pinned in `05-StaticAnalysis/ToolConfigurations/requirements.txt`: `lizard`, `libclang` (pip wheel; no system clang needed), `pytest`.
- System tools installed once by the user with `sudo apt install cppcheck cccc cloc graphviz`; the pipeline only checks they exist and records versions. Never call sudo.
- git (blobless + sparse clone of `https://github.com/Geant4/geant4` at tag `v11.5.0`) for the snapshot.
- Tests: pytest. Acceptance tests in `tests/acceptance/` run the pipeline once (session fixture) and check the output files and their consistency with the snapshot; unit tests in `tests/unit/`.

## Components
- `05-StaticAnalysis/ToolConfigurations/` (source; the tester may not read it): `run_all.sh`, `verify_zip.sh`, `fetch_snapshot.sh`, Python package `sa/` (complexity summary, ck_metrics.py, includes/graphs, scoring chain, cppcheck classifier, verification search, EV check, findings generator), tool config files, `tools.md`, `requirements.txt`.
- `snapshot/geant4-v11.5.0/`: read-only sparse checkout (examples/, tests/, source/**/include, top-level CMake). Gitignored.
- `05-StaticAnalysis/RawResults/`, `05-StaticAnalysis/CKMetrics/`, `05-StaticAnalysis/Findings.md`: generated outputs.
- `07-Evidence/`: RepositoryVersion.md, DecisionLog.md, EvidenceRegister_EV07.md, AIUsage.md.
- `geant4-11.3.2-win64/`: unrelated Windows install, not used by the pipeline.

## Data model
- `ck_metrics.csv`: class, WMC, DIT_B1_only, DIT_incl_Geant4, NOC, CBO_internal, CBO_external, RFC, LCOM, LCOM_variant, tool_method.
- `complexity_summary.csv`: scope (file|class), name, function_count, mean_cc, max_cc, nloc.
- `cppcheck_classified.csv`: id, file, line, severity, message, classification, rationale, reviewed_by_person3.
- Dependency edges: from, to, kind (inherits|includes|uses|creates), internal (bool), file:line.

## Data flow
fetch snapshot → record/check revision (stop on MISMATCH) → check tools, record versions → inventory + cloc → lizard → CCCC → libclang CK script → merge into ck_metrics.csv → includes → DOT/PNG graphs → scoring-chain table → cppcheck + classification → verification search + EV check → Findings.md + evidence stubs. Each step logs its command and exit code to `RawResults/run_log.txt`.

## Key decisions
- Open-source tools instead of Understand: no licence; recorded in DecisionLog.md.
- Download tag v11.5.0 instead of the team ZIP: ZIP not on disk; `verify_zip.sh` closes the gap later.
- libclang via the pip wheel: avoids needing sudo for clang.
- Parse with the snapshot's own Geant4 headers: better parse accuracy, same revision.
- WMC counts constructors and destructors (CK's "all methods"); stated in the decision log.
- DIT and CBO are reported twice (B1-only and including Geant4 bases/API), because B1's only bases are Geant4 classes.
- LCOM: LCOM4 (connected components of methods sharing fields or calling each other), with LCOM1 reported in the working files; LCOM4 is easier to explain for tiny classes.
- Cyclomatic complexity guideline: 10 per function (McCabe), labelled literature-based.
- Output folder names follow the team's numbering (`05-StaticAnalysis/`, `07-Evidence/`).
