"""cppcheck run on B1 and rule-based classification of its findings (REQ-014).

Usage:
  python -m sa.cppcheck --root <project root>

Writes:
  RawResults/cppcheck.txt             provenance header, then cppcheck's raw diagnostics
  RawResults/cppcheck_classified.csv  id,file,line,severity,message,classification,
                                      rationale,reviewed_by_person3 (one row per finding)

The run uses the snapshot's own Geant4 headers. Passing the ~150 `source/**/include`
directories with -I makes cppcheck probe every directory for every header on the slow
/mnt/c filesystem (over 10 minutes, and it then analyses all of Geant4's headers). Instead
the headers are copied into one temporary directory on the local filesystem, first
directory in sorted order winning for duplicate names (the same file the first matching -I
would find; see sa.ckparse.header_map_entries), plus the two CMake-configured headers
generated from their templates. `--config-exclude` and `--suppress=*:<copy>/*` keep the
analysis and the report on B1's own code.

A finding is every diagnostic with a file inside B1 and a severity other than
`information`; information lines (e.g. analysis limits) stay in cppcheck.txt only.
Classifications come from RULES (by cppcheck id, optionally by file) and are a first pass
for Person 3 to review: `reviewed_by_person3` is always `no`.
"""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from sa import ckparse
from sa.revision import PINNED_COMMIT, TAG
from sa.tools import read_options

TC_REL = Path("05-StaticAnalysis") / "ToolConfigurations"
RAW_REL = Path("05-StaticAnalysis") / "RawResults"
SNAP_REL = Path("snapshot") / f"geant4-{TAG}"
B1_REL = SNAP_REL / "examples" / "basic" / "B1"
PROVENANCE = f"Geant4 {TAG} (commit {PINNED_COMMIT})"
HEADER = [
    "id",
    "file",
    "line",
    "severity",
    "message",
    "classification",
    "rationale",
    "reviewed_by_person3",
]
CLASSES = ("genuine", "style", "false-positive")
DIAG_RE = re.compile(
    r"^(?P<file>.+?):(?P<line>\d+):(?P<col>\d+): (?P<severity>\w+): (?P<message>.*) "
    r"\[(?P<id>\w+)\]$"
)
HEADERS_PLACEHOLDER = "<flat copy of snapshot source/**/include>"


@dataclass(frozen=True)
class Rule:
    classification: str
    rationale: str
    file: str = ""  # restrict to files ending with this ("" = any)


# cppcheck id -> rules, tried in order; the first whose `file` matches applies.
RULES: dict[str, list[Rule]] = {
    "missingInclude": [
        Rule(
            "false-positive",
            "Unresolved Geant4 header: cppcheck could not find the include, so findings "
            "depending on it reflect missing declarations, not a defect in B1.",
        )
    ],
    "unusedFunction": [
        Rule(
            "false-positive",
            "Virtual override of a Geant4 user-action base class; it is called by the "
            "Geant4 kernel (run/event/stepping managers), which is outside the analysed "
            "code, so cppcheck sees no caller.",
        )
    ],
    "noCopyConstructor": [
        Rule(
            "genuine",
            "Rule of three: the class owns fParticleGun (new in the constructor, delete in "
            "the destructor) but copying is not disabled, and the base class does not "
            "delete it either, so a copy would double-delete. Latent: B1 never copies it.",
            "PrimaryGeneratorAction.cc",
        )
    ],
    "noOperatorEq": [
        Rule(
            "genuine",
            "Rule of three: as for the copy constructor, a copy-assignment would share and "
            "double-delete fParticleGun. Latent: B1 never assigns it.",
            "PrimaryGeneratorAction.cc",
        )
    ],
    "noExplicitConstructor": [
        Rule(
            "style",
            "Single-pointer-argument constructor could be `explicit` (C++ Core Guidelines "
            "C.46); an implicit conversion from the injected action pointer is never used.",
        )
    ],
    "constVariablePointer": [
        Rule(
            "style",
            "Local pointer could point to const; no behavioural effect.",
        )
    ],
    "duplicateAssignExpression": [
        Rule(
            "style",
            "Intentional: shape2DxA and shape2DxB are both 12 cm, the two x half-lengths "
            "of the G4Trd trapezoid; equal values are a geometry choice, not a copy error.",
            "DetectorConstruction.cc",
        )
    ],
}
DEFAULT_RULE = Rule(
    "genuine",
    "No classification rule for this check id; treated as genuine until Person 3 reviews it.",
)


@dataclass(frozen=True)
class Diagnostic:
    file: str
    line: int
    severity: str
    message: str
    id: str


def parse(text: str) -> list[Diagnostic]:
    out = []
    for ln in text.splitlines():
        m = DIAG_RE.match(ln)
        if m:
            out.append(Diagnostic(m["file"], int(m["line"]), m["severity"], m["message"], m["id"]))
    return out


def findings(diags: list[Diagnostic], b1_rel: str) -> list[Diagnostic]:
    keep = [d for d in diags if d.file.startswith(b1_rel + "/") and d.severity != "information"]
    return sorted(keep, key=lambda d: (d.file, d.line, d.id, d.message))


def classify(d: Diagnostic) -> Rule:
    for rule in RULES.get(d.id, []):
        if not rule.file or d.file.endswith(rule.file):
            return rule
    return DEFAULT_RULE


def build_header_copy(root: Path, dest: Path) -> int:
    snap = root / SNAP_REL
    dirs, files = ckparse.snapshot_include_dirs(snap)
    entries = ckparse.header_map_entries(snap, dirs, files)
    for name, (prefix, rel) in entries.items():
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(prefix + rel, target)
    for template in ckparse.CONFIG_TEMPLATES:
        name = Path(template).name.removesuffix(".in")
        (dest / name).write_text(ckparse.configure_header((snap / template).read_text()))
    return len(entries)


def run(root: Path) -> list[Diagnostic]:
    raw = root / RAW_REL
    raw.mkdir(parents=True, exist_ok=True)
    opts = read_options("cppcheck.options", root / TC_REL)
    b1 = B1_REL.as_posix()
    with tempfile.TemporaryDirectory(prefix="sa-g4inc-") as tmp:
        n = build_header_copy(root, Path(tmp))
        cmd = [
            "cppcheck",
            *opts,
            "-I",
            f"{b1}/include",
            "-I",
            tmp,
            f"--config-exclude={tmp}",
            f"--suppress=*:{tmp}/*",
            b1,
        ]
        shown = " ".join(cmd).replace(tmp, HEADERS_PLACEHOLDER)
        print(f"$ {shown}", flush=True)
        print(f"({HEADERS_PLACEHOLDER}: {n} headers from {SNAP_REL.as_posix()}/source)")
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=False)
        print(f"# exit {proc.returncode}", flush=True)
    if proc.returncode != 0:
        sys.stdout.write(proc.stdout + proc.stderr)
        raise SystemExit(f"cppcheck failed with exit {proc.returncode}")
    out = proc.stderr.replace(tmp, HEADERS_PLACEHOLDER)
    (raw / "cppcheck.txt").write_text(
        f"# cppcheck on Geant4 example B1, {PROVENANCE}\n"
        f"# Command: {shown}\n"
        f"# {HEADERS_PLACEHOLDER}: {n} headers copied from {SNAP_REL.as_posix()}/source/**/include"
        " (first sorted directory wins), plus G4GlobalConfig.hh and G4GeomConfig.hh generated"
        " from their .in templates\n"
        "# Raw diagnostics (stderr) follow, in cppcheck's order.\n" + out
    )
    diags = parse(out)
    found = findings(diags, b1)
    with (raw / "cppcheck_classified.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(HEADER)
        for i, d in enumerate(found, 1):
            rule = classify(d)
            rel = d.file.removeprefix(b1 + "/")
            w.writerow(
                [f"CPP-{i:03d}", rel, d.line, d.severity, d.message, rule.classification]
                + [rule.rationale, "no"]
            )
    counts = {c: sum(classify(d).classification == c for d in found) for c in CLASSES}
    print(
        f"cppcheck: {len(diags)} diagnostics, {len(found)} findings in B1 "
        + ", ".join(f"{k}={v}" for k, v in counts.items())
    )
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="project root")
    args = ap.parse_args(argv)
    run(args.root.resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
