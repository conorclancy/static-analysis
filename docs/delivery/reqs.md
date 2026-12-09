# Requirements

Source of truth, together with features.md. Every requirement has an ID (REQ-001, REQ-002, ...) and
testable acceptance criteria. The testing agent writes at least one test per REQ ID from these criteria.

Paths below are relative to the project root. `SA/` means `05-StaticAnalysis/` and `EV/` means `07-Evidence/`.
"The pipeline" means the single entry command `SA/ToolConfigurations/run_all.sh` (see REQ-017).
B1 classes in scope: DetectorConstruction, PrimaryGeneratorAction, ActionInitialization, SteppingAction, EventAction, RunAction.

### REQ-001: Fetch the pinned Geant4 v11.5.0 snapshot
Priority: must
Description: Person 3 needs the exact B1 sources of release 11.5.0, plus the files needed to parse them and to search for tests, in one read-only folder that the analysis never modifies.
Acceptance criteria:
- Given no snapshot exists, when the fetch step runs, then `snapshot/geant4-v11.5.0/` contains `examples/basic/B1/` with `exampleB1.cc`, `CMakeLists.txt`, `src/` (6 `.cc` files), `include/` (6 `.hh` files), `exampleB1.in`, `run1.mac`, `run2.mac` and `exampleB1.out`.
- Given the fetch has run, then the snapshot also contains the Geant4 public headers (`source/**/include/*.hh`), the `examples/` CMake files and the top-level `tests/` directory if the tag has one.
- Given the fetch has run, then every file under `snapshot/` is read-only (no write permission bit for the owner).
- Given a snapshot already exists, when the fetch step runs again, then it does not re-download and does not change any snapshot file.

### REQ-002: Record and check the repository revision
Priority: must
Description: Every number must trace to a confirmed revision, so the commit that tag v11.5.0 resolves to is recorded and compared with the pinned commit.
Acceptance criteria:
- Given the fetch has run, then `EV/RepositoryVersion.md` states the tag, the resolved commit ID, the `git ls-remote` command and its output, the Geant4 version number read from the snapshot (`G4Version.hh`, expected 1150) and the date.
- Given the resolved commit equals `fa6599bdfb5e87df16513f09129c692d1805bf13`, then the file shows `Commit check: MATCH`.
- Given the resolved commit differs, then the file shows `Commit check: MISMATCH` with both IDs, and the pipeline exits non-zero before any metric step runs.
- Given the team ZIP was not supplied, then the file shows `ZIP SHA-256 check: NOT DONE (team ZIP not supplied)`.

### REQ-003: Verify the team ZIP later
Priority: should
Description: When the team's `geant4-v11.5.0.zip` becomes available, one command checks it against the pinned values without redoing the analysis.
Acceptance criteria:
- Given a ZIP path, when `SA/ToolConfigurations/verify_zip.sh <path>` runs, then it prints the computed SHA-256, the ZIP comment and MATCH or MISMATCH for each against `42b7b1417b914033c4f8d2d0ba7c86066f1855207cb2db6b5a670920aa93c52c` and `fa6599bdfb5e87df16513f09129c692d1805bf13`.
- Given the check runs, then the ZIP lines in `EV/RepositoryVersion.md` are updated with these results and the date.
- Given the ZIP's `examples/basic/B1` differs from the snapshot's, then the script lists the differing files and exits non-zero.
- Given a path that does not exist, then it exits non-zero with `ZIP not found: <path>`.

### REQ-004: Decision log
Priority: must
Description: Methodological choices must be visible to markers and defensible in the interview.
Acceptance criteria:
- Given the pipeline has run, then `EV/DecisionLog.md` has one dated entry each for: using 11.5.0 instead of 11.4.3/master (with a note that CP3 traceability locations must be re-checked); downloading the tag instead of using the team ZIP; substituting open-source tools for Understand; whether constructors/destructors count in WMC; how Geant4 base classes are treated in DIT and CBO; the LCOM variant used; the cyclomatic-complexity guideline value and that it is literature-based.
- Given an entry, then it states the decision, the alternatives and the reason in at most 5 lines.

### REQ-005: Tool setup and version record
Priority: must
Description: Every tool used must be named with its version, exact command, settings and run date, and missing tools must fail loudly.
Acceptance criteria:
- Given the pipeline has run, then `SA/ToolConfigurations/tools.md` has one row per tool (lizard, cloc, cccc, cppcheck, graphviz dot, libclang, python) with name, version, exact command line, settings/config file and run date.
- Given a required system tool is missing, when the pipeline runs, then it exits non-zero before analysis with a message naming the tool and `sudo apt install cppcheck cccc cloc graphviz`.
- Given the pipeline runs, then lizard and libclang are installed into `SA/.venv/` with versions pinned in `SA/ToolConfigurations/requirements.txt`.
- Given any tool has a config file or option set, then it is saved in `SA/ToolConfigurations/`.

### REQ-006: File inventory
Priority: must
Description: A list of every in-scope file with its size and line counts.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/inventory.txt` lists every file under `examples/basic/B1/` with its byte size, followed by the `cloc --by-file` output for the in-scope files.
- Given the inventory, then the 6 `.cc` files in `src/`, the 6 `.hh` files in `include/`, `exampleB1.cc` and `CMakeLists.txt` all appear.

### REQ-007: Function complexity and size
Priority: must
Description: Cyclomatic complexity, NLOC and parameter count per function, and physical/comment/code lines per file.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/lizard_functions.csv` holds lizard's CSV output for B1 with one row per function, and `SA/RawResults/cloc.csv` holds `cloc --by-file --csv` output.
- Given those files, then `SA/RawResults/complexity_summary.csv` has one row per in-scope `.cc` file and one row per B1 class with columns `scope,name,function_count,mean_cc,max_cc,nloc`, and its values equal those recomputed from `lizard_functions.csv`.
- Given any function with cyclomatic complexity above 10, then it is listed in `SA/RawResults/cc_over_guideline.csv`; given none, the file has only its header and the summary says "0 functions above the literature guideline of 10".

### REQ-008: CCCC metrics
Priority: must
Description: CK-style metrics from CCCC as one of the independent tool sources.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/cccc/` holds CCCC's HTML and XML output for B1 `src/` and `include/`.
- Given the CCCC output, then each of the 6 B1 classes appears in it with WMC, DIT, NOC and CBO values (or the file `SA/RawResults/cccc/NOTES.md` explains which class or metric CCCC did not report).

### REQ-009: RFC and LCOM script with method-by-method working
Priority: must
Description: CCCC does not give the full CK set, so a documented libclang script computes RFC and LCOM and shows its working so each count can be checked by hand.
Acceptance criteria:
- Given the pipeline has run, then `SA/ToolConfigurations/ck_metrics.py` exists, runs with `--help`, and states in its help text the RFC definition and the LCOM variant used.
- Given the script has run, then `SA/CKMetrics/working/<Class>.md` exists for each of the 6 classes, listing every method of the class and, per method, the distinct methods it calls (B1 and Geant4) and the member fields it uses.
- Given a working file, then the RFC and LCOM values in it equal the counts derivable from its own method lists.
- Given the script parses with Geant4 headers, then it uses the snapshot's `source/**/include` paths, and any libclang parse diagnostics are saved to `SA/RawResults/ck_parse_diagnostics.txt`.

### REQ-010: CK metrics table
Priority: must
Description: One table of all CK metrics per class, the main input to EV-07.
Acceptance criteria:
- Given the pipeline has run, then `SA/CKMetrics/ck_metrics.csv` has exactly the header `class,WMC,DIT_B1_only,DIT_incl_Geant4,NOC,CBO_internal,CBO_external,RFC,LCOM,LCOM_variant,tool_method` and exactly one row for each of the 6 B1 classes.
- Given a row, then RFC and LCOM equal the values in that class's working file, and WMC equals the sum of cyclomatic complexity of the class's methods in `lizard_functions.csv` (with constructors/destructors included or excluded as stated in the decision log).
- Given a row, then `tool_method` names the source of each metric (e.g. `WMC:lizard; DIT/NOC/CBO:cccc+manual; RFC/LCOM:ck_metrics.py`).

### REQ-011: Include extraction
Priority: must
Description: Every include line as raw evidence for the dependency graphs.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/includes.txt` lists every `#include` in B1's `.cc` and `.hh` files as `file:line: #include <...>`, and the count matches `grep -rn '#include'` over the snapshot's B1 folder.

### REQ-012: Dependency graphs
Priority: must
Description: File-level and class-level dependency graphs for the report and for Person 2's component diagram.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/dependencies/` holds `file_deps.dot`, `file_deps.png`, `class_deps.dot` and `class_deps.png`.
- Given `class_deps.dot`, then it has a node for each of the 6 B1 classes, B1-internal edges are visually distinct from edges to Geant4 classes, and each edge is labelled with its kind (inherits, includes, uses, creates).
- Given the DOT files, then every edge in `file_deps.dot` corresponds to a line in `includes.txt`.

### REQ-013: Scoring-chain dependency table
Priority: must
Description: The dependencies that matter for IQ-03/IQ-05, with how each is created and where.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/dependencies/scoring_chain.md` has one row each for SteppingAction→EventAction, EventAction→RunAction, SteppingAction→DetectorConstruction, RunAction→DetectorConstruction, and ActionInitialization→each action class, with columns: from, to, purpose, mechanism (e.g. constructor injection, G4RunManager lookup, static_cast), file:line.
- Given a file:line in the table, then that line in the snapshot contains the code the row describes.
- Given ActionInitialization's rows, then they state which actions are registered in `BuildForMaster()` and which in `Build()`.

### REQ-014: Classified static findings
Priority: must
Description: cppcheck findings classified rather than reported as raw counts.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/cppcheck.txt` holds the raw output of `cppcheck --enable=all --std=c++17 --inline-suppr` on B1, run with the snapshot's Geant4 include paths.
- Given that output, then `SA/RawResults/cppcheck_classified.csv` has columns `id,file,line,severity,message,classification,rationale,reviewed_by_person3` with one row per finding, `classification` one of `genuine|style|false-positive`, and `reviewed_by_person3` set to `no`.
- Given a finding caused by unresolved Geant4 headers, then it is classified `false-positive` with that rationale.

### REQ-015: Verification evidence search
Priority: must
Description: With Person 1, find what verification exists for FR-01 to FR-05, without mistaking macros or sample output for tests.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/verification_evidence.md` lists each search command (including `grep -rn "exampleB1" --include=CMakeLists.txt --include=*.cmake .` over the snapshot) with its output, any ctest registration found for B1, and the asserts, `G4Exception` calls and reference-value comparisons found in B1 code, each with file:line.
- Given FR-01 (collect step energy, SteppingAction), FR-02 (accumulate event energy, EventAction), FR-03 (calculate dose, RunAction), FR-04 (define scoring volume, DetectorConstruction) and FR-05 (merge worker results, RunAction), then the file has one row per FR classified as exactly one of: `automated test with assertions`, `regression comparison against reference output`, `example macro only`, `none`.
- Given an FR whose only evidence is `exampleB1.in`, `run1.mac`, `run2.mac` or `exampleB1.out`, then it is not classified as `automated test with assertions`, and its finding reads "Implemented but not verified" or "Indeterminate".

### REQ-016: Re-check EV locations at 11.5.0
Priority: must
Description: The EV line ranges came from an earlier revision and must be confirmed or corrected.
Acceptance criteria:
- Given the pipeline has run, then `SA/RawResults/ev_location_check.md` has one row each for EV-02 (`SteppingAction.cc:48–65`, scoring-volume filtering), EV-03 (`EventAction.cc:42–53`, event accumulation) and EV-04 (`RunAction.cc:82–106`, dose calculation), giving the old range, the 11.5.0 range and `unchanged` or `moved`.
- Given a row, then the 11.5.0 range in the snapshot contains the described code, quoted in the row.
- Given the snapshot, then the file also states which solid/logical volume is the scoring volume at 11.5.0, with file:line.

### REQ-017: One-command reproducibility
Priority: must
Description: Every number must be regenerable by anyone with one command, as required for the reproducibility section.
Acceptance criteria:
- Given the system tools are installed, when `bash SA/ToolConfigurations/run_all.sh` runs in a clean checkout (no `SA/RawResults`, `SA/CKMetrics`, `snapshot/`), then it produces every output named in REQ-001 to REQ-016 and exits 0.
- Given it runs twice, then all CSV, DOT and metric files are identical between runs except for dates and tool timing lines.
- Given the run, then `SA/RawResults/run_log.txt` records every command executed, in order, with its exit code.

### REQ-018: Draft Findings.md
Priority: must
Description: A Findings.md following the plan's 11-section outline, with every table filled from tool outputs and the judgement sections left for Person 3.
Acceptance criteria:
- Given the pipeline has run, then `SA/Findings.md` has headings 1–11 in order: Purpose and linked questions; Source revision and scope; Tools, versions and settings; Metric definitions; Results; Static findings; Verification evidence found; Interpretation; Input to quality relationships; Threats to validity; Reproducibility.
- Given section 5, then it contains the size/complexity table, the CK table and the class dependency graph image, and every number in them equals the value in the cited `RawResults`/`CKMetrics` file, with the source file named under each table.
- Given sections 8 and 9, then they contain only the heading, the list of maintenance scenarios from the plan as prompts, and a line `TODO (Person 3): write interpretation. AI must not draft this section.`
- Given section 10, then it lists the six threats to validity from the plan plus any tool-specific ones found during the run (e.g. parse diagnostics count).
- Given section 11, then it lists the exact commands to regenerate every number.
- Given Findings.md is regenerated, then text Person 3 wrote below a `<!-- person3 -->` marker in sections 8 and 9 is kept.

### REQ-019: EV-07 register stub
Priority: should
Description: Pre-fill the factual fields of EV-07 so Person 3 only adds the judgement.
Acceptance criteria:
- Given the pipeline has run, then `EV/EvidenceRegister_EV07.md` has the fields claim ID, linked requirement/question (IQ-03, R-Q-02, C4), source locator (paths to `ck_metrics.csv` and working files), method, revision/date filled in.
- Given the stub, then evidence level, reasoning and limitations read `TODO (Person 3)` and the E0–E4 scale is shown for reference.

### REQ-020: AI usage declaration stub
Priority: should
Description: AIAS Level 3 needs an honest record of what AI produced.
Acceptance criteria:
- Given the pipeline has run, then `EV/AIUsage.md` lists each artefact the delivery pipeline generated (scripts, cppcheck classifications, scoring-chain table, Findings.md draft) and marks which need Person 3's review, with a line stating AI output is support, not verification evidence.
- Given the file already exists, then the pipeline appends a dated section and keeps the existing text.
