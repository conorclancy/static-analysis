"""Verification-evidence search and EV location re-check at v11.5.0 (REQ-015, REQ-016).

Usage:
  python -m sa.verification search      --root <project root>
  python -m sa.verification evlocations --root <project root>

`search` writes RawResults/verification_evidence.md: every search command run over the
snapshot with its exit code and output, the ctest registrations found for B1, the asserts,
G4Exception calls and reference-value comparisons in B1 code (file:line), and one row per
functional requirement FR-01..FR-05 classified as exactly one of CATEGORIES. Macros
(exampleB1.in, run1.mac, run2.mac) and the sample output exampleB1.out are not tests: an FR
whose only evidence is one of them is `example macro only`, never `automated test with
assertions`.

`evlocations` writes RawResults/ev_location_check.md: for EV-02..EV-04 the line range given
in the earlier evidence, the range at v11.5.0 (located by searching for the code, not by
line number), `unchanged` or `moved`, and the quoted code; plus the scoring volume at
v11.5.0 with file:line.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sa.deps import locate
from sa.revision import PINNED_COMMIT, TAG

RAW_REL = Path("05-StaticAnalysis") / "RawResults"
SNAP_REL = Path("snapshot") / f"geant4-{TAG}"
B1_IN_SNAP = "examples/basic/B1"
PROVENANCE = f"Geant4 {TAG} (commit {PINNED_COMMIT})"
CATEGORIES = (
    "automated test with assertions",
    "regression comparison against reference output",
    "example macro only",
    "none",
)
MACROS = ("exampleB1.in", "run1.mac", "run2.mac", "exampleB1.out")


# --- searches (REQ-015) --------------------------------------------------------------------


@dataclass(frozen=True)
class Search:
    key: str
    purpose: str
    cmd: tuple[str, ...]  # run with cwd = snapshot root


SEARCHES = [
    Search(
        "cmake_b1",
        "Every mention of exampleB1 in CMake files (test registration would appear here)",
        ("grep", "-rn", "exampleB1", "--include=CMakeLists.txt", "--include=*.cmake", "."),
    ),
    Search(
        "ctest",
        "CTest registrations anywhere in the snapshot's CMake files",
        (
            "grep",
            "-rn",
            "-E",
            r"add_test|geant4_add_test|enable_testing|include\(CTest\)",
            "--include=CMakeLists.txt",
            "--include=*.cmake",
            ".",
        ),
    ),
    Search(
        "tests_dir",
        "Top-level tests/ directory of the tag (Geant4 system tests)",
        ("find", ".", "-maxdepth", "1", "-name", "tests"),
    ),
    Search(
        "asserts",
        "Asserts and G4Exception calls in B1 code",
        (
            "grep",
            "-rn",
            "-E",
            r"\bassert\b|static_assert|G4Exception\(",
            "--include=*.cc",
            "--include=*.hh",
            B1_IN_SNAP,
        ),
    ),
    Search(
        "reference",
        "Reference-value comparisons in B1 code",
        (
            "grep",
            "-rn",
            "-i",
            "-E",
            r"compare|reference|tolerance|expected|abs\(.*-",
            "--include=*.cc",
            "--include=*.hh",
            B1_IN_SNAP,
        ),
    ),
    Search(
        "macros",
        "Runs defined by B1's macros",
        (
            "grep",
            "-n",
            "-E",
            r"^/run/beamOn|^/gun/",
            f"{B1_IN_SNAP}/exampleB1.in",
            f"{B1_IN_SNAP}/run1.mac",
            f"{B1_IN_SNAP}/run2.mac",
        ),
    ),
    Search(
        "sample_output",
        "Result lines in the sample output exampleB1.out",
        (
            "grep",
            "-n",
            "-E",
            r"End of Global Run|cumulated edep|mass of scoring volume|Absorbed dose",
            f"{B1_IN_SNAP}/exampleB1.out",
        ),
    ),
]


def run_search(snapshot: Path, s: Search) -> tuple[int, list[str]]:
    print("$ (cd " + SNAP_REL.as_posix() + " && " + " ".join(_shell(a) for a in s.cmd) + ")")
    proc = subprocess.run(s.cmd, cwd=snapshot, capture_output=True, text=True, check=False)
    print(f"# exit {proc.returncode}", flush=True)
    if proc.returncode > 1:  # grep: 1 = no match
        sys.stdout.write(proc.stderr)
        raise SystemExit(f"search {s.key} failed with exit {proc.returncode}")
    return proc.returncode, sorted(proc.stdout.splitlines())


def _shell(arg: str) -> str:
    return arg if re.fullmatch(r"[\w./=*:-]+", arg) else "'" + arg.replace("'", "'\\''") + "'"


@dataclass(frozen=True)
class FR:
    id: str
    title: str
    owner: str
    code: tuple[tuple[str, str], ...]  # (file in B1, regex) implementing it
    output: str  # regex for the exampleB1.out line that shows its result


FRS = [
    FR(
        "FR-01",
        "Collect step energy in the scoring volume",
        "SteppingAction",
        (
            ("src/SteppingAction.cc", r"if \(volume != scoringVolume\) return;"),
            ("src/SteppingAction.cc", r"G4double edepStep = step->GetTotalEnergyDeposit\(\);"),
        ),
        r"cumulated edep per run in scoring volume",
    ),
    FR(
        "FR-02",
        "Accumulate event energy",
        "EventAction",
        (
            ("include/EventAction.hh", r"void AddEdep\(G4double edep\) \{ fEdep \+= edep; \}"),
            ("src/EventAction.cc", r"fRunAction->AddEdep\(fEdep\);"),
        ),
        r"cumulated edep per run in scoring volume",
    ),
    FR(
        "FR-03",
        "Calculate dose",
        "RunAction",
        (("src/RunAction.cc", r"G4double dose = edep / mass;"),),
        r"Absorbed dose per run in scoring volume",
    ),
    FR(
        "FR-04",
        "Define scoring volume",
        "DetectorConstruction",
        (("src/DetectorConstruction.cc", r"fScoringVolume = logicShape2;"),),
        r"mass of scoring volume",
    ),
    FR(
        "FR-05",
        "Merge worker results",
        "RunAction",
        (("src/RunAction.cc", r"accumulableManager->Merge\(\);"),),
        r"End of Global Run",
    ),
]


def classify(b1_tests: list[str], asserts: list[str], comparisons: list[str], macro_ok: bool):
    """(category, finding) for an FR from the search results (same for every FR in B1)."""
    if b1_tests and asserts:
        return CATEGORIES[0], "Verified by an automated test"
    if b1_tests and comparisons:
        return CATEGORIES[1], "Verified by regression comparison"
    if macro_ok:
        return CATEGORIES[2], "Implemented but not verified"
    return CATEGORIES[3], "Indeterminate"


def search(root: Path) -> Path:
    snap = root / SNAP_REL
    b1 = snap / B1_IN_SNAP
    results = {s.key: run_search(snap, s) for s in SEARCHES}
    ctest_b1 = [ln for ln in results["ctest"][1] if re.search(r"\bB1\b|exampleB1", ln)]
    b1_cmake_tests = [
        ln for ln in results["cmake_b1"][1] if re.search(r"add_test|geant4_add_test", ln)
    ]
    b1_tests = ctest_b1 + b1_cmake_tests
    asserts = [ln for ln in results["asserts"][1] if re.search(r"\bassert\b|static_assert", ln)]
    exceptions = [ln for ln in results["asserts"][1] if "G4Exception(" in ln]
    comparisons = results["reference"][1]
    macro_ok = bool(results["macros"][1])

    L = [
        "# Verification evidence for FR-01..FR-05 (example B1)",
        "",
        (
            f"Revision: {PROVENANCE}. Generated by `python -m sa.verification search --root .` on "
            f"{date.today().isoformat()}. Every command runs from `{SNAP_REL.as_posix()}/`."
        ),
        "",
        "## Summary of what was found",
        "",
        f"- CTest registration for B1: {len(b1_tests)} "
        + ("(" + "; ".join(b1_tests) + ")" if b1_tests else "(none)"),
        f"- Asserts in B1 code: {len(asserts)}",
        f"- G4Exception calls in B1 code: {len(exceptions)}"
        + "".join(f"; `{_loc(x)}`" for x in exceptions),
        f"- Reference-value comparisons in B1 code: {len(comparisons)}",
        "- Top-level `tests/` directory at this tag: "
        + ("present" if results["tests_dir"][1] else "not present"),
        "- Macros and sample output (not tests): " + ", ".join(f"`{m}`" for m in MACROS),
        "",
        (
            "The G4Exception call in PrimaryGeneratorAction is a runtime warning (`JustWarning`) "
            "when the envelope volume cannot be found; it checks geometry set-up at run time and "
            "does not verify any FR."
        ),
        "",
        "## FR classification",
        "",
        (
            "| FR | requirement | implemented in (file:line) | evidence found | "
            "classification | finding |"
        ),
        (
            "|----|-------------|-----------------------------|----------------|"
            "----------------|---------|"
        ),
    ]
    category, finding = classify(b1_tests, asserts, comparisons, macro_ok)
    out_lines = (b1 / "exampleB1.out").read_text().splitlines()
    for fr in FRS:
        locs = []
        for rel, pat in fr.code:
            no, _ = locate(b1, rel, pat)
            locs.append(f"`{rel}:{no}`")
        out_no = next(i for i, ln in enumerate(out_lines, 1) if re.search(fr.output, ln))
        evidence = (
            f"`exampleB1.in` runs (gamma 6 MeV, proton 210 MeV); sample output "
            f"`exampleB1.out:{out_no}` shows the result. No test compares it."
        )
        L.append(
            f"| {fr.id} | {fr.title} ({fr.owner}) | {'<br>'.join(locs)} | {evidence} | "
            f"{category} | {finding} |"
        )
    L += [
        "",
        (
            "Source: the search outputs below; paths relative to "
            f"`{SNAP_REL.as_posix()}/{B1_IN_SNAP}/`."
        ),
        "",
        (
            "Limitation: Geant4's own system testing (CDash nightly runs, the separate test "
            "repositories) is not part of this snapshot and was not examined; this table states "
            "what exists in the analysed revision only."
        ),
        "",
        "## Search commands and outputs",
        "",
    ]
    for s in SEARCHES:
        rc, lines = results[s.key]
        L += [
            f"### {s.purpose}",
            "",
            "```",
            f"$ {' '.join(_shell(a) for a in s.cmd)}",
            *(lines or ["(no matches)"]),
            f"# exit {rc}",
            "```",
            "",
        ]
    out = root / RAW_REL / "verification_evidence.md"
    out.write_text("\n".join(L))
    print(f"wrote {out.relative_to(root).as_posix()}: {len(FRS)} FRs -> {category}")
    return out


def _loc(grep_line: str) -> str:
    return ":".join(grep_line.split(":")[:2]).removeprefix(B1_IN_SNAP + "/")


# --- EV locations (REQ-016) ----------------------------------------------------------------


@dataclass(frozen=True)
class EV:
    id: str
    topic: str
    file: str  # in B1
    old: tuple[int, int]
    start: str  # regex of the first line
    end: str  # regex of the last line ("}" = closing brace of the last function)
    end_fn: str  # regex of the function whose closing brace ends the range ("" = use end)
    quotes: tuple[str, ...]  # regexes of the lines quoted as the described code


EVS = [
    EV(
        "EV-02",
        "scoring-volume filtering",
        "src/SteppingAction.cc",
        (48, 65),
        r"^void SteppingAction::UserSteppingAction\(",
        "",
        r"^void SteppingAction::UserSteppingAction\(",
        (
            r"^void SteppingAction::UserSteppingAction\(",
            r"if \(volume != scoringVolume\) return;",
            r"fEventAction->AddEdep\(edepStep\);",
        ),
    ),
    EV(
        "EV-03",
        "event accumulation",
        "src/EventAction.cc",
        (42, 53),
        r"^void EventAction::BeginOfEventAction\(",
        "",
        r"^void EventAction::EndOfEventAction\(",
        (
            r"^void EventAction::BeginOfEventAction\(",
            r"fEdep = 0\.;",
            r"fRunAction->AddEdep\(fEdep\);",
        ),
    ),
    EV(
        "EV-04",
        "dose calculation",
        "src/RunAction.cc",
        (82, 106),
        r"^void RunAction::EndOfRunAction\(",
        r"G4double rmsDose = rms / mass;",
        "",
        (
            r"^void RunAction::EndOfRunAction\(",
            r"accumulableManager->Merge\(\);",
            r"G4double dose = edep / mass;",
            r"G4double rmsDose = rms / mass;",
        ),
    ),
]


def ev_range(b1: Path, ev: EV) -> tuple[int, int]:
    lines = (b1 / ev.file).read_text().splitlines()
    start, _ = locate(b1, ev.file, ev.start)
    if ev.end_fn:
        fn, _ = locate(b1, ev.file, ev.end_fn)
        end = next(i for i in range(fn, len(lines) + 1) if lines[i - 1] == "}")
    else:
        end, _ = locate(b1, ev.file, ev.end)
    return start, end


def evlocations(root: Path) -> Path:
    b1 = root / SNAP_REL / B1_IN_SNAP
    L = [
        "# EV location re-check at v11.5.0 (EV-02, EV-03, EV-04)",
        "",
        (
            f"Revision: {PROVENANCE}. Generated by `python -m sa.verification evlocations "
            "--root .`. The 11.5.0 range is found by searching for the code (function signature "
            "to end of the described code), not by reusing line numbers."
        ),
        "",
        "| EV | topic | file | old range | 11.5.0 range | status | quoted code (file line: code) |",
        "|----|-------|------|-----------|--------------|--------|-------------------------------|",
    ]
    for ev in EVS:
        start, end = ev_range(b1, ev)
        status = "unchanged" if (start, end) == ev.old else "moved"
        quotes = []
        for pat in ev.quotes:
            no, text = locate(b1, ev.file, pat)
            if not start <= no <= end:
                raise SystemExit(f"{ev.id}: quoted line {no} outside {start}-{end}")
            quotes.append(f"{no}: `{text}`")
        L.append(
            f"| {ev.id} | {ev.topic} | `{ev.file}` | {ev.old[0]}–{ev.old[1]} | "
            f"{start}–{end} | {status} | {'<br>'.join(quotes)} |"
        )
    sv_no, sv_text = locate(b1, "src/DetectorConstruction.cc", r"fScoringVolume = ")
    target = re.search(r"fScoringVolume = (\w+);", sv_text).group(1)
    lv_no, lv_text = locate(
        b1, "src/DetectorConstruction.cc", rf"auto {target} = new G4LogicalVolume"
    )
    solid_no, solid_text = locate(
        b1, "src/DetectorConstruction.cc", r"auto solidShape2 = new G4Trd"
    )
    L += [
        "",
        f"Source: `{SNAP_REL.as_posix()}/{B1_IN_SNAP}/src/` (paths above relative to B1)",
        "",
        "## Scoring volume at v11.5.0",
        "",
        (
            f'The scoring volume is the logical volume `{target}` ("Shape2", a G4Trd trapezoid '
            "of compact bone, G4_BONE_COMPACT_ICRU):"
        ),
        "",
        f"- `src/DetectorConstruction.cc:{sv_no}`: `{sv_text}`",
        f"- `src/DetectorConstruction.cc:{lv_no}`: `{lv_text}`",
        f"- `src/DetectorConstruction.cc:{solid_no}`: `{solid_text}`",
        "",
        (
            "SteppingAction (EV-02) and RunAction (EV-04) read it back through "
            "`DetectorConstruction::GetScoringVolume()`."
        ),
    ]
    out = root / RAW_REL / "ev_location_check.md"
    out.write_text("\n".join(L) + "\n")
    print(f"wrote {out.relative_to(root).as_posix()}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=["search", "evlocations"])
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="project root")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    {"search": search, "evlocations": evlocations}[args.command](root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
