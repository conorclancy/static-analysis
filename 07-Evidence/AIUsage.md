# AI usage declaration

AIAS Level 3: AI assisted with the work; Person 3 is responsible for reviewing it. Each run of the pipeline adds a dated section.

## 2026-12-11: delivery pipeline run

An AI coding assistant wrote the analysis scripts and generated the artefacts below. All numbers come from the open-source tools listed in `05-StaticAnalysis/ToolConfigurations/tools.md`, run by those scripts.

AI output is support, not verification evidence.

| Artefact | Needs Person 3 review |
|---|---|
| Pipeline scripts: `run_all.sh`, `fetch_snapshot.sh`, `verify_zip.sh`, `ensure_venv.sh`, `sa/*.py`, `ck_metrics.py` | yes (spot-check the methods and options) |
| Automated tests in `tests/` | no (they check the outputs; read to understand) |
| cppcheck classifications and rationales (`RawResults/cppcheck_classified.csv`) | yes (set `reviewed_by_person3` per row) |
| Scoring-chain table (`RawResults/dependencies/scoring_chain.md`) | yes (purpose and mechanism wording) |
| Class dependency graph rules (`RawResults/dependencies/class_deps.*`) | yes (edge kinds are rule-based) |
| FR verification classification (`RawResults/verification_evidence.md`) | yes (with Person 1) |
| EV location check (`RawResults/ev_location_check.md`) | yes (quick check) |
| Decision log entries (`07-Evidence/DecisionLog.md`) | yes (you must be able to defend them) |
| Findings.md draft (sections 1-7, 10, 11; tables copied from tool outputs) | yes; sections 8-9 are Person 3's own |
| EV-07 register stub (factual fields only) | yes; evidence level is Person 3's |

Not written by AI: Findings.md sections 8 (Interpretation) and 9 (Input to quality relationships), and the EV-07 evidence level, reasoning and limitations.

## 2026-12-12: delivery pipeline run

An AI coding assistant wrote the analysis scripts and generated the artefacts below. All numbers come from the open-source tools listed in `05-StaticAnalysis/ToolConfigurations/tools.md`, run by those scripts.

AI output is support, not verification evidence.

| Artefact | Needs Person 3 review |
|---|---|
| Pipeline scripts: `run_all.sh`, `fetch_snapshot.sh`, `verify_zip.sh`, `ensure_venv.sh`, `sa/*.py`, `ck_metrics.py` | yes (spot-check the methods and options) |
| Automated tests in `tests/` | no (they check the outputs; read to understand) |
| cppcheck classifications and rationales (`RawResults/cppcheck_classified.csv`) | yes (set `reviewed_by_person3` per row) |
| Scoring-chain table (`RawResults/dependencies/scoring_chain.md`) | yes (purpose and mechanism wording) |
| Class dependency graph rules (`RawResults/dependencies/class_deps.*`) | yes (edge kinds are rule-based) |
| FR verification classification (`RawResults/verification_evidence.md`) | yes (with Person 1) |
| EV location check (`RawResults/ev_location_check.md`) | yes (quick check) |
| Decision log entries (`07-Evidence/DecisionLog.md`) | yes (you must be able to defend them) |
| Findings.md draft (sections 1-7, 10, 11; tables copied from tool outputs) | yes; sections 8-9 are Person 3's own |
| EV-07 register stub (factual fields only) | yes; evidence level is Person 3's |

Not written by AI: Findings.md sections 8 (Interpretation) and 9 (Input to quality relationships), and the EV-07 evidence level, reasoning and limitations.
