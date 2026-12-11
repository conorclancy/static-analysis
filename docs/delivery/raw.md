# Raw notes

Paste anything here: ideas, rough notes, chat transcripts, emails, screenshots described in words, links.
Nothing here needs to be tidy. The other docs are distilled from this one, and the builder reads it for intent.

---

## Source brief (verbatim copy of Person3_Static_Analysis_Plan.md, 2026-12-09)

# Person 3 – Static Analysis and Maintainability: Working Brief

Geant4 Requirements Engineering project, University of Limerick (Block 3.2, 2026–27).
Owner: Person 3. Prepared 8 December 2026 from the Team Action Plan (8 Dec), the CP1–CP3 working draft (16 Nov) and the Week 1 assessment slides.

This file describes the static-analysis workstream so it can be carried out step by step, for example with an AI coding assistant. Nothing below has been run yet. Every number in the final findings must come from a tool output saved in `RawResults/`.

---

## 1. Goal

Produce reproducible evidence about the maintainability of Geant4 Basic Example B1, using static analysis only. Building or running Geant4 is **not** required (Week 1 brief, Static Code Analysis slide).

Questions this work feeds:
- **IQ-03 (main):** How does B1's modular structure influence maintainability, considering complexity, coupling and dependencies?
- **IQ-02 (support):** What verification evidence supports energy accumulation and dose calculation? (Person 3 inspects tests with Person 1.)
- **IQ-05 (with Person 4):** Maintainability vs performance efficiency, i.e. does splitting scoring into step, event and run classes help maintainability and possibly add overhead?

Earlier checkpoint items this closes:
- **R-Q-02** (CP2): "A future change to source/scoring configuration should have analysable component impact." Currently *not verified*.
- **Claim C4** (CP3): "Class structure separates major user responsibilities." Numeric maintainability assessment is still open.
- **EV-07** (evidence register): CK metrics, currently *To investigate*.

---

## 2. Scope

Only these files, relative to `examples/basic/B1/`:

| File | Responsibility |
|---|---|
| `exampleB1.cc` | Application entry point |
| `src/DetectorConstruction.cc` | Geometry and materials |
| `src/PrimaryGeneratorAction.cc` | Primary particle generation |
| `src/ActionInitialization.cc` | User-action registration |
| `src/SteppingAction.cc` | Step-level energy collection |
| `src/EventAction.cc` | Event-level accumulation |
| `src/RunAction.cc` | Run-level accumulation and dose |
| `include/*.hh` | Class definitions and interfaces |
| `CMakeLists.txt` | Build and dependency configuration |

Out of scope: the Geant4 kernel, other examples, whole-repository metrics. Geant4 base classes (e.g. `G4UserSteppingAction`) are treated as **external dependencies**, not analysed themselves.

---

## 3. Source revision (do this first)

The action plan pins the snapshot as:

| Property | Value |
|---|---|
| Archive | `geant4-v11.5.0.zip` |
| Geant4 version number | 1150 |
| ZIP comment / commit | `fa6599bdfb5e87df16513f09129c692d1805bf13` |
| SHA-256 of ZIP | `42b7b1417b914033c4f8d2d0ba7c86066f1855207cb2db6b5a670920aa93c52c` |

Steps:
1. Use the team's provided ZIP. Recompute its SHA-256 (`sha256sum geant4-v11.5.0.zip`) and confirm it matches.
2. Read the ZIP comment (`unzip -z geant4-v11.5.0.zip`).
3. Check the commit ID against upstream: `git ls-remote https://github.com/Geant4/geant4 refs/tags/v11.5.0*` and compare.
4. Record results in `07-Evidence/RepositoryVersion.md`.

**Version conflict to flag:** the CP1–CP3 draft refers to release 11.4.3 and partly to GitHub master / LXR snapshots. The final report must use 11.5.0 throughout, and the CP3 traceability locations (e.g. which solid is the scoring volume) must be re-checked against 11.5.0. Note this in `07-Evidence/DecisionLog.md`.

---

## 4. Tools

The action plan names **Understand** as the primary tool. If no licence is available, use the open-source route below and record the substitution as a decision.

| Tool | Use | Priority |
|---|---|---|
| Understand (SciTools) | Complexity, dependencies, architecture | Primary if licensed |
| `lizard` (`pip install lizard`) | Cyclomatic complexity, NLOC, parameters per function | Open-source substitute |
| CCCC (`apt install cccc`) | CK-style metrics (WMC, DIT, NOC, CBO) for C++ | Open-source substitute |
| Custom script (libclang / manual) | RFC and LCOM, which CCCC does not give fully | Needed for complete CK set |
| `cppcheck` | C++ static findings | Secondary |
| SonarQube Cloud | Static findings, duplication | Secondary, optional |
| `cloc` | Physical LOC per file | Supporting |
| Include-graph script or Graphviz | File and class dependency graph | Required |
| CodeScene / DV8 | History, hotspots, architecture | Optional, skip if time is short |

For every tool, record: name, version, exact command, settings and date run. Save configurations in `ToolConfigurations/`.

**Include paths:** B1 headers include Geant4 headers (`G4*.hh`). Without them, some tools parse less accurately. Either point tools at the Geant4 `source/**/include` directories from the same snapshot, or note the reduced parse accuracy as a threat to validity.

---

## 5. Metrics

Select meaningful metrics and state definitions. Recommended set:

| Metric | Definition used | Unit | Notes for B1 |
|---|---|---|---|
| **WMC** | Sum of cyclomatic complexity of a class's methods | count | State whether constructors/destructors are included |
| **DIT** | Longest inheritance path from the class to the root | levels | Decide whether to count Geant4 bases (they are the only bases here). Report both if unsure |
| **NOC** | Number of direct subclasses | count | Likely 0 for all B1 classes; report it, don't over-interpret |
| **CBO** | Number of other classes a class is coupled to (uses or is used by) | count | Report two figures: B1-internal coupling and coupling to Geant4 classes |
| **RFC** | Methods of the class + distinct methods it calls | count | Include calls into Geant4 API |
| **LCOM** | State the variant (LCOM1 per CK, or LCOM4 / Henderson-Sellers) | count or 0–1 | Small classes give unstable LCOM; note this |
| **Cyclomatic complexity** | Per function, from lizard / Understand | count | Highlight max and mean per file |
| **LOC / NLOC** | Physical and non-comment lines | lines | Per file and per class |

Rules from the brief:
- The CK suite is expected **where applicable**. If a metric doesn't suit C++ or B1's structure, explain why and choose an alternative.
- Record definition, scope, unit, tool/version, settings, comparison basis and threats to validity for each metric.

**Comparison basis:** there are no stakeholder thresholds. Compare B1 classes **against each other**, and optionally against commonly cited guideline values (e.g. cyclomatic complexity above 10 per function). Label any guideline as literature-based, not a Geant4 requirement.

---

## 6. Steps

### Step 1 – Setup and inventory
- Extract `examples/basic/B1/` from the verified ZIP into a read-only snapshot folder. Do not modify it.
- List all files with sizes and `cloc` output → `RawResults/inventory.txt`.

### Step 2 – Complexity and size
- `lizard examples/basic/B1 -l cpp --csv > RawResults/lizard_functions.csv`
- `cloc examples/basic/B1 --by-file --csv > RawResults/cloc.csv`
- Summarise per file and per class: function count, mean CC, max CC, NLOC.

### Step 3 – CK metrics
- Run CCCC (or Understand) on `src/` and `include/` → save HTML/XML output in `RawResults/cccc/`.
- Compute RFC and LCOM with a documented script (`ToolConfigurations/ck_metrics.py` or similar), or by hand from the source for this small class set. Hand counts are acceptable if each count is listed method by method in an appendix.
- Produce `CKMetrics/ck_metrics.csv` with one row per class: class, WMC, DIT, NOC, CBO (internal), CBO (external), RFC, LCOM, tool/method.
- Expected B1 classes (verify against 11.5.0): `DetectorConstruction`, `PrimaryGeneratorAction`, `ActionInitialization`, `SteppingAction`, `EventAction`, `RunAction`.

### Step 4 – Dependencies
- Extract all `#include` lines → `RawResults/includes.txt`.
- Build a file-level and a class-level dependency graph (DOT + PNG) → `RawResults/dependencies/`.
- Identify the scoring chain dependencies, which matter most for the questions:
  - `SteppingAction` → `EventAction` (adds step energy)
  - `EventAction` → `RunAction` (adds event energy)
  - `SteppingAction` / `RunAction` → `DetectorConstruction` (scoring volume, mass)
  - `ActionInitialization` → all action classes (registration; master vs worker)
- For each dependency, record how it is created (constructor injection, `G4RunManager` lookup, static cast, etc.) and the file and line.
- Share the component/dependency evidence with Person 2 for the UML component diagram.

### Step 5 – Static findings
- `cppcheck --enable=all --std=c++17 --inline-suppr examples/basic/B1 2> RawResults/cppcheck.txt`
- Classify each finding: genuine issue, style, or false positive (often missing Geant4 headers). Don't report raw counts without classification.
- Optional: SonarQube Cloud duplication and code smells.

### Step 6 – Verification and test evidence (with Person 1)
Check what verification exists for FR-01 to FR-05:
- Search the snapshot for anything that runs or checks B1: `grep -rn "exampleB1" --include=CMakeLists.txt --include=*.cmake .` and look in the `tests/` directory and examples CMake files for ctest registration.
- Inspect `exampleB1.in`, `run1.mac`, `run2.mac` and `exampleB1.out`.
- Look for assertions (`assert`, `G4Exception`, comparisons against reference values) in B1 code and any test harness.
- Classify each item: automated test with assertions, regression comparison against reference output, example macro only, or none.

Important: **example macros and sample output are not automated tests with assertions.** If no assertion-based test exists for a requirement, the finding is "Implemented but not verified" or "Indeterminate", not "verified".

Known code locations to re-check at 11.5.0 (from the action plan):

| ID | Evidence | Location |
|---|---|---|
| EV-02 | Scoring volume filtering | `SteppingAction.cc:48–65` |
| EV-03 | Event accumulation | `EventAction.cc:42–53` |
| EV-04 | Dose calculation | `RunAction.cc:82–106` |

### Step 7 – Interpretation
For each class, write 2–4 sentences linking the numbers to a concrete maintenance scenario, not a generic quality score. Example scenarios:
- Changing the scoring volume (touches `DetectorConstruction`, `SteppingAction`, `RunAction`?)
- Adding a second scored quantity (e.g. dose in another volume)
- Changing how worker-thread results are merged

Relate findings to ISO/IEC 25010 maintainability sub-characteristics: **modularity, analysability, modifiability, testability** (reusability optional). Coordinate with Person 4 on which ISO/IEC 25023 measures map to your metrics.

Feed Person 4 the evidence for the **maintainability vs performance efficiency** relationship. Static evidence can show the structure; it **cannot** show runtime overhead. Label any overhead claim as a hypothesis unless Person 4 measures it.

### Step 8 – Evidence register and confidence
Complete EV-07 (and add new EV rows as needed) with: claim ID, linked requirement/question, source locator, method, revision/date, evidence level (E0–E4), reasoning, limitations.

| Level | Meaning |
|---|---|
| E0 | Unsupported |
| E1 | Indicative |
| E2 | Supported |
| E3 | Strongly supported |
| E4 | Substantially verified |

A justified E2 is better than an unsupported E4.

---

## 7. Output folder

```
05-StaticAnalysis/
├── ToolConfigurations/   # tool versions, commands, config files, scripts
├── CKMetrics/            # ck_metrics.csv + method-by-method working
├── RawResults/           # lizard, cloc, cccc, cppcheck, includes, dependency graphs
└── Findings.md           # interpretation, limitations, reproducibility
```

### Findings.md outline
1. Purpose and linked questions (IQ-03, IQ-02, IQ-05)
2. Source revision and scope
3. Tools, versions and settings (including any substitutions for Understand)
4. Metric definitions
5. Results: size and complexity table; CK table; dependency graph
6. Static findings (classified)
7. Verification evidence found (per FR)
8. Interpretation against maintainability scenarios and ISO/IEC 25010
9. Input to quality relationships (with Person 4)
10. Threats to validity
11. Reproducibility: exact commands to regenerate every number

### Threats to validity to discuss
- Small sample: six classes, so comparisons are indicative only.
- Tool differences: CC and CK definitions vary between Understand, CCCC and lizard.
- Missing Geant4 headers can reduce parse accuracy.
- DIT and CBO depend on whether Geant4 base/API classes are counted.
- B1 is a teaching example, so results may not generalise to Geant4 itself.
- Static analysis cannot establish runtime performance or physical/numerical correctness.

---

## 8. Report and presentation share

| Item | Size | With |
|---|---|---|
| Static analysis and maintainability | ~3 pages | Person 3 alone |
| Traceability and verification | ~3 pages | Person 1 |
| Quality relationships | ~2 pages | Person 4 |
| Appendix | full metrics, commands, configs | — |
| Slides 6–7 | ~2.5 minutes | Implementation, verification and static-analysis findings |

---

## 9. Timeline

| Date | Task |
|---|---|
| Tue 8 Dec | Record tool setup and evidence gaps for the CP6 draft (due 16:30) |
| Wed 9 Dec | Steps 1–2, 5: verify revision, run size/complexity and cppcheck |
| Thu 10 Dec | Steps 3, 4, 6: CK metrics, dependencies, test inspection with Person 1 |
| Fri 11 Dec | Step 7: interpret metrics, corroborate claims |
| Sat 12 Dec | Step 8: finalise findings (freeze) |
| Sun 13 Dec | Review evidence; slides |
| Mon 14 Dec | Rehearsal |
| Tue 15 Dec | Presentation and individual interview |

**Deadline conflict:** the Week 1 slides give the report deadline as Tue 15 Dec at 16:00; the action plan says Fri 18 Dec at 15:00, citing an updated brief. Confirm with the team.

---

## 10. Checklist

- [ ] Record repository revision (hash, ZIP comment, upstream check)
- [ ] Configure C++ analysis tools and record versions
- [ ] Collect applicable CK metrics
- [ ] Investigate code dependencies
- [ ] Inspect verification and test evidence (with Person 1)
- [ ] Interpret maintainability findings
- [ ] Document reproducibility and limitations
- [ ] Complete EV-07 and related evidence register rows
- [ ] Hand dependency evidence to Person 2 and relationship evidence to Person 4
- [ ] Declare AI use in `07-Evidence/AIUsage.md` (AIAS Level 3: AI is support, not verification evidence)

---

## 11. Defence questions to prepare

- What do your CK metrics actually measure, and which variant of LCOM did you use?
- Why did you count (or not count) Geant4 base classes in DIT and CBO?
- Can static analysis prove runtime performance or scientific correctness? (No: explain why.)
- Can you show a complete requirement → code → test chain, e.g. FR-01 → `SteppingAction.cc` → ?
- Why did you assign this evidence level to EV-07?
- What did AI contribute, and how did you check its output?

---

## Environment observed at init (2026-12-09)

- Project folder contains `Person3_Static_Analysis_Plan.md` and `geant4-11.3.2-win64/` (a Windows binary install: bin, include, lib, share). It does not contain the B1 example sources, and it is version 11.3.2, not the pinned 11.5.0.
- `geant4-v11.5.0.zip` was not found on disk. Team PDFs are in `C:\Users\conor\Downloads` (Geant4_CP1-CP3_working_draft.pdf, Geant4_Team_Action_Plan_8_December.pdf).
- WSL Ubuntu. Installed: python3, pip3. Missing: lizard, cloc, cccc, cppcheck, graphviz (dot), clang/libclang.

## Functional requirements and evidence register (from Geant4_Team_Action_Plan_8_December.pdf)

| FR | Title | Use case | Code | Verification note in plan |
|---|---|---|---|---|
| FR-01 | Collect step energy | UC-01 | SteppingAction.cc | Investigate tests |
| FR-02 | Accumulate event energy | UC-01 | EventAction.cc | Investigate tests |
| FR-03 | Calculate dose | UC-02 | RunAction.cc | Example output; inspect assertions |
| FR-04 | Define scoring volume | UC-03 | DetectorConstruction.cc | Inspect geometry checks |
| FR-05 | Merge worker results | UC-04 | RunAction.cc | Proposed MT experiment |

Evidence register: EV-01 energy accumulation doc (B1/README.md), EV-02 SteppingAction.cc:48–65, EV-03 EventAction.cc:42–53, EV-04 RunAction.cc:82–106, EV-05 exampleB1.in, EV-06 exampleB1.out, EV-07 CK metrics (to investigate), EV-08 performance measurements (Person 4).
CP1–CP3 draft: R-Q-02 "Quality: maintainability", current evidence "Class role/dependency analysis, no computed structural metrics".

## Decisions from the init interview (2026-12-09)

- Source: download `examples/basic/B1` (and the Geant4 public include dirs needed for parsing) from GitHub tag v11.5.0. Record the resolved commit and compare with the pinned `fa6599bdfb5e87df16513f09129c692d1805bf13`. The team ZIP's SHA-256 can't be checked yet; provide a command to verify the ZIP later when it is available.
- Scope: "evidence + draft". Automate steps 1–6 (scripts + raw outputs). Findings.md gets auto-filled tables; the interpretation (step 7), quality relationships and evidence levels (step 8) stay as clearly marked stubs for Person 3 to write. AI output is support, not verification evidence (AIAS Level 3).
- Tools: the user runs `sudo apt install cppcheck cccc cloc graphviz` once. The pipeline pip-installs lizard and libclang into a project venv. No Understand licence: the open-source route, recorded as a substitution.
