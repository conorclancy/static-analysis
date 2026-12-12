"""Draft Findings.md, the EV-07 register stub and the AI usage declaration (REQ-018..REQ-020).

Usage:
  python -m sa.findings --root <project root>

Writes:
  05-StaticAnalysis/Findings.md      11 sections (plan outline). Every table is copied from a
                                     RawResults/CKMetrics/07-Evidence file named under it.
                                     Sections 8 and 9 hold only the heading, the plan's
                                     maintenance scenarios as prompts and a TODO line; text
                                     Person 3 writes below `<!-- person3 -->` in them is kept
                                     when the file is regenerated.
  07-Evidence/EvidenceRegister_EV07.md  factual fields of EV-07; evidence level, reasoning and
                                     limitations stay `TODO (Person 3)` until Person 3 fills
                                     them, and filled values are kept on regeneration.
  07-Evidence/AIUsage.md             what the delivery pipeline generated and what needs
                                     Person 3's review; an existing file keeps its text and
                                     gets a dated section (re-runs on the same day replace
                                     that day's section).
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path

from sa.revision import PINNED_COMMIT, TAG

SA_REL = Path("05-StaticAnalysis")
RAW_REL = SA_REL / "RawResults"
CK_REL = SA_REL / "CKMetrics"
TC_REL = SA_REL / "ToolConfigurations"
EV_REL = Path("07-Evidence")
B1_REL = Path("snapshot") / f"geant4-{TAG}" / "examples" / "basic" / "B1"
PROVENANCE = f"Geant4 {TAG} (commit {PINNED_COMMIT})"
MARKER = "<!-- person3 -->"
TODO_LINE = "TODO (Person 3): write interpretation. AI must not draft this section."
TODO = "TODO (Person 3)"
B1_CLASSES = [
    "ActionInitialization",
    "DetectorConstruction",
    "EventAction",
    "PrimaryGeneratorAction",
    "RunAction",
    "SteppingAction",
]
HEADINGS = [
    "Purpose and linked questions",
    "Source revision and scope",
    "Tools, versions and settings",
    "Metric definitions",
    "Results",
    "Static findings",
    "Verification evidence found",
    "Interpretation",
    "Input to quality relationships",
    "Threats to validity",
    "Reproducibility",
]
SCENARIOS = [
    "Changing the scoring volume (touches `DetectorConstruction`, `SteppingAction`, `RunAction`?)",
    "Adding a second scored quantity (e.g. dose in another volume)",
    "Changing how worker-thread results are merged",
]
PLAN_THREATS = [
    "Small sample: six classes, so comparisons are indicative only.",
    "Tool differences: CC and CK definitions vary between Understand, CCCC and lizard.",
    "Missing Geant4 headers can reduce parse accuracy.",
    "DIT and CBO depend on whether Geant4 base/API classes are counted.",
    "B1 is a teaching example, so results may not generalise to Geant4 itself.",
    "Static analysis cannot establish runtime performance or physical/numerical correctness.",
]
E_SCALE = [
    ("E0", "Unsupported"),
    ("E1", "Indicative"),
    ("E2", "Supported"),
    ("E3", "Strongly supported"),
    ("E4", "Substantially verified"),
]


# --- helpers -------------------------------------------------------------------------------


def read_csv(path: Path) -> tuple[list[str], list[list[str]]]:
    with path.open() as fh:
        rows = list(csv.reader(fh))
    return rows[0], rows[1:]


def md_table(header: list[str], rows: list[list[str]]) -> list[str]:
    def cell(s: str) -> str:
        return str(s).replace("|", "\\|")

    return [
        "| " + " | ".join(cell(h) for h in header) + " |",
        "|" + "|".join("---" for _ in header) + "|",
        *("| " + " | ".join(cell(c) for c in r) + " |" for r in rows),
    ]


def table_rows(text: str, first_cell: str) -> list[str]:
    return [ln for ln in text.splitlines() if ln.startswith(f"| {first_cell}")]


def kv_table(text: str) -> dict[str, str]:
    out = {}
    for ln in text.splitlines():
        m = re.match(r"^\| ([^|]+?) \| (.*) \|$", ln)
        if m and not set(m.group(1)) <= set("-"):
            out[m.group(1).strip()] = m.group(2).strip()
    return out


def preserved_person3(old: str) -> dict[int, str]:
    """Text below the person3 marker in sections 8 and 9 of an existing Findings.md."""
    keep: dict[int, str] = {}
    for n in (8, 9):
        m = re.search(rf"^## {n}\. .*?$(.*?)(?=^## \d+\. |\Z)", old, re.MULTILINE | re.DOTALL)
        if m and MARKER in m.group(1):
            text = m.group(1).split(MARKER, 1)[1].strip("\n")
            if text.strip():
                keep[n] = text
    return keep


# --- Findings.md (REQ-018) -----------------------------------------------------------------


def section_1() -> list[str]:
    return [
        (
            "Static-analysis evidence about the maintainability of Geant4 Basic Example B1. "
            "Nothing was built or run; every number below comes from a tool output saved in "
            "`05-StaticAnalysis/RawResults/` or `05-StaticAnalysis/CKMetrics/`."
        ),
        "",
        (
            "- **IQ-03 (main):** How does B1's modular structure influence maintainability, "
            "considering complexity, coupling and dependencies?"
        ),
        (
            "- **IQ-02 (support):** What verification evidence supports energy accumulation and "
            "dose calculation?"
        ),
        (
            "- **IQ-05 (with Person 4):** Maintainability vs performance efficiency of splitting "
            "scoring into step, event and run classes."
        ),
        "",
        (
            "Checkpoint items addressed: R-Q-02 (CP2, analysable component impact of a scoring "
            "change), Claim C4 (CP3, class structure separates user responsibilities), EV-07 "
            "(evidence register, CK metrics)."
        ),
    ]


def section_2(root: Path) -> list[str]:
    rv = kv_table((root / EV_REL / "RepositoryVersion.md").read_text())
    keys = [
        "Repository",
        "Tag",
        "Resolved commit (v11.5.0^{})",
        "Pinned commit (action plan)",
        "Geant4 version number (G4VERSION_NUMBER)",
        "Snapshot folder",
    ]
    rows = [[k, rv.get(k, "(missing)")] for k in keys]
    check = re.search(r"Commit check: (\w+)", (root / EV_REL / "RepositoryVersion.md").read_text())
    rows.append(["Commit check", check.group(1) if check else "(missing)"])
    return [
        *md_table(["Property", "Value"], rows),
        "",
        "Source: `07-Evidence/RepositoryVersion.md`",
        "",
        f"Scope: `{B1_REL.as_posix()}/` — `src/` (6 `.cc`), `include/` (6 `.hh`), "
        "`exampleB1.cc` and `CMakeLists.txt`; classes " + ", ".join(B1_CLASSES) + ". "
        "Geant4's own sources are used only as headers to resolve B1's includes.",
        "",
        "Source: `05-StaticAnalysis/RawResults/inventory.txt`",
    ]


def section_3(root: Path) -> list[str]:
    tools = (root / TC_REL / "tools.md").read_text()
    lines = [ln for ln in tools.splitlines() if ln.startswith("|")]
    return [
        (
            "Understand (licensed) was replaced by open-source tools: lizard (cyclomatic "
            "complexity, NLOC), cloc (line counts), CCCC (CK-style metrics), a libclang script "
            "(RFC, LCOM, CBO, DIT, NOC with method-by-method working), cppcheck (static findings) "
            "and graphviz (dependency graphs). See DecisionLog D3."
        ),
        "",
        *lines,
        "",
        ("Source: `05-StaticAnalysis/ToolConfigurations/tools.md`, `07-Evidence/DecisionLog.md`"),
    ]


def section_4() -> list[str]:
    rows = [
        [
            "WMC",
            (
                "Sum of lizard cyclomatic complexity of the class's methods, constructors and "
                "destructors included (D4)"
            ),
            "count",
            "lizard",
        ],
        [
            "DIT",
            (
                "Longest inheritance path to the root, reported B1-only and including Geant4 bases "
                "(D5)"
            ),
            "levels",
            "ck_metrics.py (libclang), checked against CCCC",
        ],
        ["NOC", "Number of direct subclasses", "count", "ck_metrics.py, checked against CCCC"],
        [
            "CBO",
            (
                "Distinct other classes coupled (named or member used); B1-internal in either "
                "direction, external = classes used (D5, D9)"
            ),
            "count",
            "ck_metrics.py (libclang)",
        ],
        [
            "RFC",
            "Declared methods + distinct functions called in their bodies (D9)",
            "count",
            "ck_metrics.py (libclang)",
        ],
        [
            "LCOM",
            (
                "LCOM4: connected components of methods linked by a shared field or a call; LCOM1 "
                "in the working files (D6)"
            ),
            "count",
            "ck_metrics.py (libclang)",
        ],
        [
            "Cyclomatic complexity",
            (
                "Per function; guideline 10 (McCabe), literature-based, not a Geant4 requirement "
                "(D7)"
            ),
            "count",
            "lizard",
        ],
        [
            "NLOC / LOC",
            "Non-comment lines per function / physical lines per file",
            "lines",
            "lizard / cloc",
        ],
    ]
    return [
        *md_table(["Metric", "Definition used", "Unit", "Tool"], rows),
        "",
        (
            "Comparison basis: B1 classes against each other; the cyclomatic-complexity guideline "
            "is literature-based. Small classes make LCOM unstable."
        ),
        "",
        (
            "Source: `07-Evidence/DecisionLog.md`, "
            "`05-StaticAnalysis/ToolConfigurations/sa/ck_metrics.py --help`"
        ),
    ]


def section_5(root: Path) -> list[str]:
    h, rows = read_csv(root / RAW_REL / "complexity_summary.csv")
    guideline = re.search(
        r"\d+ functions? above the literature guideline of 10",
        (root / RAW_REL / "complexity_summary.md").read_text(),
    )
    ck_h, ck_rows = read_csv(root / CK_REL / "ck_metrics.csv")
    ck_cols = [c for c in ck_h if c != "tool_method"]
    ck_table = [[r[ck_h.index(c)] for c in ck_cols] for r in ck_rows]
    return [
        "### 5.1 Size and complexity",
        "",
        *md_table(h, rows),
        "",
        f"{guideline.group(0) if guideline else ''}.",
        "",
        (
            "Source: `05-StaticAnalysis/RawResults/complexity_summary.csv` "
            "(from `lizard_functions.csv`)"
        ),
        "",
        "### 5.2 CK metrics",
        "",
        *md_table(ck_cols, ck_table),
        "",
        (
            "Source: `05-StaticAnalysis/CKMetrics/ck_metrics.csv` (tool per metric in its "
            "`tool_method` column; working in `05-StaticAnalysis/CKMetrics/working/<Class>.md`)"
        ),
        "",
        "### 5.3 Class dependency graph",
        "",
        "![Class-level dependency graph of B1](RawResults/dependencies/class_deps.png)",
        "",
        (
            "B1 classes are filled boxes, Geant4 classes ellipses; solid edges are B1-internal, "
            "dashed grey edges go to Geant4; labels give the kind (inherits, includes, uses, "
            "creates). The scoring-chain dependencies with their mechanism and file:line are in "
            "`RawResults/dependencies/scoring_chain.md`."
        ),
        "",
        (
            "Source: `05-StaticAnalysis/RawResults/dependencies/class_deps.dot` "
            "(edges in `class_deps.csv`)"
        ),
    ]


def section_6(root: Path) -> list[str]:
    h, rows = read_csv(root / RAW_REL / "cppcheck_classified.csv")
    idx = {c: h.index(c) for c in h}
    counts = {
        c: sum(r[idx["classification"]] == c for r in rows)
        for c in ("genuine", "style", "false-positive")
    }
    table = [
        [
            r[idx["id"]],
            f"{r[idx['file']]}:{r[idx['line']]}",
            r[idx["severity"]],
            r[idx["message"]],
            r[idx["classification"]],
            r[idx["reviewed_by_person3"]],
        ]
        for r in rows
    ]
    return [
        f"cppcheck reported {len(rows)} findings in B1: "
        + ", ".join(f"{v} {k}" for k, v in counts.items())
        + ". Classifications are a first pass with a rationale per row in the CSV; none has "
        "been reviewed by Person 3 yet.",
        "",
        *md_table(["id", "file:line", "severity", "message", "classification", "reviewed"], table),
        "",
        (
            "Source: `05-StaticAnalysis/RawResults/cppcheck_classified.csv` "
            "(raw output `cppcheck.txt`)"
        ),
    ]


def section_7(root: Path) -> list[str]:
    text = (root / RAW_REL / "verification_evidence.md").read_text()
    rows = []
    for ln in table_rows(text, "FR-"):
        c = [x.strip() for x in ln.strip().strip("|").split(" | ")]
        rows.append([c[0], c[1], c[4], c[5]])
    summary = [ln for ln in text.splitlines() if ln.startswith("- ")][:6]
    return [
        *summary,
        "",
        *md_table(["FR", "requirement", "classification", "finding"], rows),
        "",
        (
            "Macros (`exampleB1.in`, `run1.mac`, `run2.mac`) and the sample output "
            "`exampleB1.out` are not counted as tests."
        ),
        "",
        (
            "Source: `05-StaticAnalysis/RawResults/verification_evidence.md`; EV locations "
            "re-checked in `05-StaticAnalysis/RawResults/ev_location_check.md`"
        ),
    ]


def section_person3(n: int, keep: dict[int, str]) -> list[str]:
    lines = [
        "Maintenance scenarios to address (prompts from the plan):",
        "",
        *(f"- {s}" for s in SCENARIOS),
        "",
        TODO_LINE,
        "",
        MARKER,
    ]
    if n in keep:
        lines += ["", keep[n]]
    return lines


def tool_threats(root: Path) -> list[str]:
    diag = (root / RAW_REL / "ck_parse_diagnostics.txt").read_text().splitlines()
    files = [ln for ln in diag if ln and not ln.startswith("#")]
    n_diag = sum(not ln.endswith(": no diagnostics") for ln in files)
    notes = (root / RAW_REL / "cccc" / "NOTES.md").read_text()
    n_cccc = len(re.findall(r"^- `.*syntax error", notes, re.MULTILINE))
    cpp = (root / RAW_REL / "cppcheck.txt").read_text()
    n_limit = cpp.count("[normalCheckLevelMaxBranches]")
    return [
        (
            f"libclang parse diagnostics for the CK script: {n_diag} across {len(files)} files "
            "(`RawResults/ck_parse_diagnostics.txt`)."
        ),
        (
            f"CCCC's pre-C++11 parser reported {n_cccc} syntax errors in B1 files, so its "
            "values may undercount; CCCC is used only as a cross-check "
            "(`RawResults/cccc/NOTES.md`)."
        ),
        (
            f"cppcheck limited branch analysis in {n_limit} files (normal check level); "
            "`--check-level=exhaustive` was not used (`RawResults/cppcheck.txt`)."
        ),
        (
            "The class dependency graph is derived from B1 source text by pattern rules, not a "
            "full C++ parse; every edge has a file:line in `RawResults/dependencies/class_deps.csv`."
        ),
        (
            "Verification evidence covers the analysed snapshot only; Geant4's external system "
            "testing was not examined (`RawResults/verification_evidence.md`)."
        ),
    ]


def section_10(root: Path) -> list[str]:
    return [
        "From the plan:",
        "",
        *(f"- {t}" for t in PLAN_THREATS),
        "",
        "Found during this run:",
        "",
        *(f"- {t}" for t in tool_threats(root)),
    ]


def section_11() -> list[str]:
    steps = [
        ("snapshot", "bash 05-StaticAnalysis/ToolConfigurations/fetch_snapshot.sh"),
        ("revision", "python -m sa.revision --root ."),
        ("tools", "python -m sa.tools --root ."),
        ("inventory", "python -m sa.complexity inventory --root ."),
        ("complexity", "python -m sa.complexity complexity --root ."),
        ("cccc", "python -m sa.cccc --root ."),
        ("ck", "python 05-StaticAnalysis/ToolConfigurations/ck_metrics.py --root ."),
        ("includes", "python -m sa.deps includes --root ."),
        ("graphs", "python -m sa.deps graphs --root ."),
        ("scoring", "python -m sa.deps scoring --root ."),
        ("cppcheck", "python -m sa.cppcheck --root ."),
        ("verification", "python -m sa.verification search --root ."),
        ("evlocations", "python -m sa.verification evlocations --root ."),
        ("findings", "python -m sa.findings --root ."),
    ]
    return [
        (
            "Install the system tools once: `sudo apt install cppcheck cccc cloc graphviz`. Then, "
            "from the project root, one command regenerates every number:"
        ),
        "",
        "```",
        "bash 05-StaticAnalysis/ToolConfigurations/run_all.sh",
        "```",
        "",
        (
            "It creates the venv (`ensure_venv.sh`, pinned `requirements.txt`) and runs these "
            "steps in order (python = `05-StaticAnalysis/.venv/bin/python` with "
            "`PYTHONPATH=05-StaticAnalysis/ToolConfigurations`); `--until <step>` stops early:"
        ),
        "",
        *md_table(["step", "command"], [[s, f"`{c}`"] for s, c in steps]),
        "",
        (
            "Every command and its exit code is logged in "
            "`05-StaticAnalysis/RawResults/run_log.txt`. Check the team ZIP with "
            "`bash 05-StaticAnalysis/ToolConfigurations/verify_zip.sh <zip>`. Tests: "
            "`05-StaticAnalysis/.venv/bin/pytest`."
        ),
    ]


def render_findings(root: Path, keep: dict[int, str]) -> str:
    bodies = {
        1: section_1(),
        2: section_2(root),
        3: section_3(root),
        4: section_4(),
        5: section_5(root),
        6: section_6(root),
        7: section_7(root),
        8: section_person3(8, keep),
        9: section_person3(9, keep),
        10: section_10(root),
        11: section_11(),
    }
    out = [
        "# Findings: static analysis and maintainability of Geant4 example B1",
        "",
        (
            f"Draft generated by `run_all.sh` step `findings` (`python -m sa.findings --root .`) "
            f"for {PROVENANCE} on {date.today().isoformat()}. Tables are regenerated from the "
            f"cited files on every run; in sections 8 and 9, text below `{MARKER}` is kept."
        ),
        "",
    ]
    for n, title in enumerate(HEADINGS, 1):
        out += [f"## {n}. {title}", "", *bodies[n], ""]
    return "\n".join(out)


def write_findings(root: Path) -> Path:
    path = root / SA_REL / "Findings.md"
    keep = preserved_person3(path.read_text()) if path.is_file() else {}
    path.write_text(render_findings(root, keep))
    print(
        f"wrote {path.relative_to(root).as_posix()} (kept Person 3 text in sections "
        f"{sorted(keep) or 'none'})"
    )
    return path


# --- EV-07 stub (REQ-019) ------------------------------------------------------------------


def write_ev07(root: Path) -> Path:
    path = root / EV_REL / "EvidenceRegister_EV07.md"
    old = kv_table(path.read_text()) if path.is_file() else {}
    person3 = {k: old.get(k, TODO) for k in ("Evidence level", "Reasoning", "Limitations")}
    rows = [
        ["Claim ID", "EV-07"],
        ["Claim", "CK metrics characterise the maintainability of B1's class structure"],
        ["Linked requirement / question", "IQ-03, R-Q-02, C4"],
        [
            "Source locator",
            "`05-StaticAnalysis/CKMetrics/ck_metrics.csv`; "
            + ", ".join(f"`05-StaticAnalysis/CKMetrics/working/{c}.md`" for c in B1_CLASSES),
        ],
        [
            "Method",
            (
                "Static analysis: WMC from lizard cyclomatic complexity; DIT, NOC, CBO, RFC and "
                "LCOM4 from a libclang script with method-by-method working; CCCC as cross-check "
                "(see Findings.md sections 3-5, DecisionLog D3-D9)"
            ),
        ],
        ["Revision / date", f"{PROVENANCE}; generated {date.today().isoformat()}"],
        ["Evidence level", person3["Evidence level"]],
        ["Reasoning", person3["Reasoning"]],
        ["Limitations", person3["Limitations"]],
    ]
    text = "\n".join(
        [
            "# Evidence register: EV-07",
            "",
            (
                "Factual fields generated by `python -m sa.findings --root .`; evidence level, "
                "reasoning and limitations are for Person 3 and are kept when this file is "
                "regenerated."
            ),
            "",
            *md_table(["Field", "Value"], rows),
            "",
            "## Evidence scale (reference)",
            "",
            *md_table(["Level", "Meaning"], [list(x) for x in E_SCALE]),
            "",
            "A justified E2 is better than an unsupported E4.",
            "",
        ]
    )
    path.write_text(text)
    print(f"wrote {path.relative_to(root).as_posix()}")
    return path


# --- AI usage (REQ-020) --------------------------------------------------------------------

AI_ARTEFACTS = [
    (
        (
            "Pipeline scripts: `run_all.sh`, `fetch_snapshot.sh`, `verify_zip.sh`, `ensure_venv.sh`, "
            "`sa/*.py`, `ck_metrics.py`"
        ),
        "yes (spot-check the methods and options)",
    ),
    ("Automated tests in `tests/`", "no (they check the outputs; read to understand)"),
    (
        "cppcheck classifications and rationales (`RawResults/cppcheck_classified.csv`)",
        "yes (set `reviewed_by_person3` per row)",
    ),
    (
        "Scoring-chain table (`RawResults/dependencies/scoring_chain.md`)",
        "yes (purpose and mechanism wording)",
    ),
    (
        "Class dependency graph rules (`RawResults/dependencies/class_deps.*`)",
        "yes (edge kinds are rule-based)",
    ),
    (
        "FR verification classification (`RawResults/verification_evidence.md`)",
        "yes (with Person 1)",
    ),
    ("EV location check (`RawResults/ev_location_check.md`)", "yes (quick check)"),
    (
        "Decision log entries (`07-Evidence/DecisionLog.md`)",
        "yes (you must be able to defend them)",
    ),
    (
        "Findings.md draft (sections 1-7, 10, 11; tables copied from tool outputs)",
        "yes; sections 8-9 are Person 3's own",
    ),
    ("EV-07 register stub (factual fields only)", "yes; evidence level is Person 3's"),
]


def ai_section(today: str) -> str:
    return "\n".join(
        [
            f"## {today}: delivery pipeline run",
            "",
            (
                "An AI coding assistant wrote the analysis scripts and generated the artefacts "
                "below. All numbers come from the open-source tools listed in "
                "`05-StaticAnalysis/ToolConfigurations/tools.md`, run by those scripts."
            ),
            "",
            "AI output is support, not verification evidence.",
            "",
            *md_table(["Artefact", "Needs Person 3 review"], [list(a) for a in AI_ARTEFACTS]),
            "",
            (
                "Not written by AI: Findings.md sections 8 (Interpretation) and 9 (Input to quality "
                "relationships), and the EV-07 evidence level, reasoning and limitations."
            ),
            "",
        ]
    )


def write_ai_usage(root: Path) -> Path:
    path = root / EV_REL / "AIUsage.md"
    today = date.today().isoformat()
    section = ai_section(today)
    if not path.is_file():
        text = (
            "# AI usage declaration\n\nAIAS Level 3: AI assisted with the work; Person 3 is "
            "responsible for reviewing it. Each run of the pipeline adds a dated section.\n\n"
            + section
        )
    else:
        old = path.read_text()
        heading = f"## {today}: delivery pipeline run"
        if heading in old:  # replace today's section, keep everything else
            before, rest = old.split(heading, 1)
            nxt = re.search(r"^## ", rest, re.MULTILINE)
            after = rest[nxt.start() :] if nxt else ""
            text = before + section + ("\n" + after if after else "")
        else:
            text = old.rstrip("\n") + "\n\n" + section
    path.write_text(text)
    print(f"wrote {path.relative_to(root).as_posix()}")
    return path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="project root")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    write_findings(root)
    write_ev07(root)
    write_ai_usage(root)
    return 0


if __name__ == "__main__":
    sys.exit(main())
