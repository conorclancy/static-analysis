# Decision log: static analysis of Geant4 Basic Example B1

One dated entry per methodological decision. Each entry states the decision, the
alternatives considered and the reason (at most 5 lines). Tools and versions:
`05-StaticAnalysis/ToolConfigurations/tools.md`. Revision: `07-Evidence/RepositoryVersion.md`.

## D1 (2026-12-09): Geant4 revision v11.5.0
- Decision: analyse tag v11.5.0 (commit fa6599bdfb5e87df16513f09129c692d1805bf13, G4VERSION_NUMBER 1150).
- Alternatives: v11.4.3 (previous release); master (moving target).
- Reason: v11.5.0 is the team's pinned revision; a tag is fixed, so every number can be regenerated.
- Note: CP3 traceability locations (file:line) were taken from another revision and must be re-checked against v11.5.0.

## D2 (2026-12-09): Download the tag instead of using the team ZIP
- Decision: fetch v11.5.0 with a blobless sparse git clone into a read-only `snapshot/`.
- Alternatives: wait for the team ZIP; use the local geant4-11.3.2-win64 install.
- Reason: the team ZIP is not on disk and 11.3.2 is the wrong revision; `verify_zip.sh` compares the ZIP (SHA-256, comment, B1 files) once it arrives.

## D3 (2026-12-09): Open-source tools instead of Understand
- Decision: use lizard, cloc, CCCC, cppcheck, graphviz dot and a libclang (Python) CK script.
- Alternatives: SciTools Understand (all-in-one CK and dependency metrics).
- Reason: no Understand licence is available; the open-source tools are free, scriptable and versioned in tools.md so a marker can re-run them.

## D4 (2026-12-09): Constructors and destructors count in WMC
- Decision: WMC sums the cyclomatic complexity of all methods, including constructors and destructors.
- Alternatives: exclude constructors/destructors; unweighted method count.
- Reason: Chidamber and Kemerer define WMC over all methods of the class; B1 classes are small, so excluding them would hide real code.

## D5 (2026-12-09): Geant4 base classes in DIT and CBO
- Decision: report DIT and CBO twice: B1-only, and including Geant4 base/API classes.
- Alternatives: B1-only (every DIT would be 0); Geant4-inclusive only (inflated by the framework).
- Reason: every B1 base class is a Geant4 class, so neither view alone is fair; both are shown and the difference is explained.

## D6 (2026-12-09): LCOM variant
- Decision: LCOM4 (connected components of methods linked by shared fields or calls) is the reported value; LCOM1 is kept in the working files.
- Alternatives: LCOM1 (original CK pair count); LCOM2/LCOM3; LCOM-HS.
- Reason: LCOM4 is easy to explain for very small classes (1 = cohesive) and is not inflated by method count as LCOM1 is.

## D7 (2026-12-09): Cyclomatic complexity guideline of 10
- Decision: flag functions with cyclomatic complexity above 10.
- Alternatives: 15 or 20 (more lenient tool defaults); no threshold.
- Reason: 10 is McCabe's original guideline; it is literature-based, not a Geant4 or team rule, and is labelled as such.

## D8 (2026-12-09): libclang parse setup for the CK script
- Decision: parse each B1 class with the snapshot's source/**/include headers through a generated clang header map, G4GlobalConfig.hh/G4GeomConfig.hh configured with Geant4's default CMake options, and GCC's builtin headers.
- Alternatives: ~150 plain -I options (about 160 s per file on /mnt/c); B1 headers only (Geant4 calls unresolved).
- Reason: same files as the -I order would find, a clean parse (no diagnostics) in seconds; every argument and generated header is listed in RawResults/ck_parse_diagnostics.txt.

## D9 (2026-12-09): RFC and coupling definitions in ck_metrics.py
- Decision: RFC = all declared methods + distinct functions called in their bodies (only calls written in the source); coupling counts every class named or whose member is used, B1 classes in both directions.
- Alternatives: count only B1/Geant4 methods (drop std/CLHEP); include compiler-inserted conversions; take coupling from CCCC (its parser rejects C++11 syntax in B1).
- Reason: every counted item is a line in CKMetrics/working/<Class>.md, so each value can be checked by hand.

## D10 (2026-12-10): cppcheck configuration and scope
- Decision: run cppcheck on B1 with a flat local copy of the snapshot's source/**/include headers, Geant4's default CMake defines and Linux GCC macros (-D__linux__ -D__GNUC__=13); report and classify only findings in B1 files.
- Alternatives: ~150 plain -I options (over 10 min on /mnt/c, and Geant4's tls.hh hits #error without compiler macros, ending the analysis early); no Geant4 headers (every G4 include unresolved, many false positives).
- Reason: headers resolve (no missingInclude), all 183 checkers run in about 90 s, and Geant4's own header findings are out of scope; classifications are a first pass for Person 3 (reviewed_by_person3 = no).
