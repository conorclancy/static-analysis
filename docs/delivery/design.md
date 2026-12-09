# Design

## Screens
None: CLI only. Commands:
- `bash 05-StaticAnalysis/ToolConfigurations/run_all.sh`: runs every step, printing one line per step (`[ok] lizard (0.4s)` / `[FAIL] cppcheck: <reason>`), then a summary of the files written. Exit 0 on success, non-zero on the first failing step.
- `bash 05-StaticAnalysis/ToolConfigurations/verify_zip.sh <zip>`: prints SHA-256, ZIP comment and MATCH/MISMATCH lines.
- `05-StaticAnalysis/.venv/bin/python 05-StaticAnalysis/ToolConfigurations/ck_metrics.py --help`.

## Flows
1. First run: user installs apt tools → `run_all.sh` → reviews `Findings.md`, `cppcheck_classified.csv`, scoring chain → writes sections 8–9 and EV-07 level.
2. Team ZIP arrives: `verify_zip.sh` → RepositoryVersion.md updated.
3. Re-run after a fix: `run_all.sh` regenerates outputs; Person 3's text under `<!-- person3 -->` markers survives.

## Visual rules
- Markdown outputs: plain GitHub-flavoured Markdown, tables over prose, every table followed by `Source: <relative path>`.
- Graphs: B1 classes as filled boxes, Geant4 classes as plain ellipses, internal edges solid, external edges dashed and grey, left-to-right layout following the scoring chain.
- Report tone: neutral, academic, no claims beyond the evidence; overhead claims labelled "hypothesis".

## Accessibility
Graph distinctions use line style and shape as well as colour. PNGs rendered at 150 dpi minimum.
