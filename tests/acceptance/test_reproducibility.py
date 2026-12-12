"""Acceptance tests for the reproducibility slice (REQ-017).

The clean-checkout run happens in a temporary copy of the project that has no
05-StaticAnalysis/RawResults, 05-StaticAnalysis/CKMetrics or generated Findings.md. Its
`snapshot/` is a link to the existing snapshot (standard.md: tests reuse an existing
snapshot; the network is needed only once), so the fetch step takes its "already fetched"
path. Its outputs are compared with those of the session `pipeline` run: two runs.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import ROOT, SA

STEPS = [
    "snapshot",
    "revision",
    "tools",
    "inventory",
    "complexity",
    "cccc",
    "ck",
    "includes",
    "graphs",
    "scoring",
    "cppcheck",
    "verification",
    "evlocations",
    "findings",
]
# Outputs named in REQ-001..REQ-016 (and REQ-018..020), relative to the project root.
OUTPUTS = [
    "07-Evidence/RepositoryVersion.md",
    "07-Evidence/DecisionLog.md",
    "05-StaticAnalysis/ToolConfigurations/tools.md",
    "05-StaticAnalysis/ToolConfigurations/ck_metrics.py",
    "05-StaticAnalysis/RawResults/inventory.txt",
    "05-StaticAnalysis/RawResults/lizard_functions.csv",
    "05-StaticAnalysis/RawResults/cloc.csv",
    "05-StaticAnalysis/RawResults/complexity_summary.csv",
    "05-StaticAnalysis/RawResults/cc_over_guideline.csv",
    "05-StaticAnalysis/RawResults/cccc/cccc.xml",
    "05-StaticAnalysis/RawResults/cccc/cccc.html",
    "05-StaticAnalysis/RawResults/cccc/NOTES.md",
    "05-StaticAnalysis/RawResults/ck_parse_diagnostics.txt",
    "05-StaticAnalysis/CKMetrics/ck_metrics.csv",
    *[
        f"05-StaticAnalysis/CKMetrics/working/{c}.md"
        for c in (
            "ActionInitialization",
            "DetectorConstruction",
            "EventAction",
            "PrimaryGeneratorAction",
            "RunAction",
            "SteppingAction",
        )
    ],
    "05-StaticAnalysis/RawResults/includes.txt",
    "05-StaticAnalysis/RawResults/dependencies/file_deps.dot",
    "05-StaticAnalysis/RawResults/dependencies/file_deps.png",
    "05-StaticAnalysis/RawResults/dependencies/class_deps.dot",
    "05-StaticAnalysis/RawResults/dependencies/class_deps.png",
    "05-StaticAnalysis/RawResults/dependencies/scoring_chain.md",
    "05-StaticAnalysis/RawResults/cppcheck.txt",
    "05-StaticAnalysis/RawResults/cppcheck_classified.csv",
    "05-StaticAnalysis/RawResults/verification_evidence.md",
    "05-StaticAnalysis/RawResults/ev_location_check.md",
    "05-StaticAnalysis/RawResults/run_log.txt",
    "05-StaticAnalysis/Findings.md",
    "07-Evidence/EvidenceRegister_EV07.md",
    "07-Evidence/AIUsage.md",
]
# Files whose content must be identical between runs (dates and timings removed).
COMPARED_GLOBS = [
    "05-StaticAnalysis/RawResults/**/*.csv",
    "05-StaticAnalysis/RawResults/**/*.dot",
    "05-StaticAnalysis/CKMetrics/**/*.csv",
    "05-StaticAnalysis/CKMetrics/working/*.md",
    "05-StaticAnalysis/RawResults/includes.txt",
    "05-StaticAnalysis/RawResults/inventory.txt",
    "05-StaticAnalysis/RawResults/complexity_summary.md",
    "05-StaticAnalysis/RawResults/cppcheck.txt",
    "05-StaticAnalysis/RawResults/dependencies/scoring_chain.md",
    "05-StaticAnalysis/RawResults/verification_evidence.md",
    "05-StaticAnalysis/RawResults/ev_location_check.md",
    "05-StaticAnalysis/RawResults/cccc/NOTES.md",
]
VOLATILE = [
    re.compile(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}Z)?"),  # dates
    re.compile(r"\b(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \w{3} +\d+ \d\d:\d\d:\d\d \d{4}"),  # cccc
    re.compile(r"\(\d+\.\d+s\)"),  # step timings
]


def _normalise(text: str, root: Path) -> str:
    text = text.replace(str(root), "<root>")
    for pat in VOLATILE:
        text = pat.sub("<volatile>", text)
    return text


@pytest.fixture(scope="module")
def clean_run(pipeline, tmp_path_factory):
    proj = tmp_path_factory.mktemp("clean") / "proj"
    shutil.copytree(
        SA / "ToolConfigurations",
        proj / "05-StaticAnalysis/ToolConfigurations",
        ignore=shutil.ignore_patterns("__pycache__", "tools.md"),
    )
    shutil.copytree(
        ROOT / "07-Evidence",
        proj / "07-Evidence",
        ignore=shutil.ignore_patterns(
            "RepositoryVersion.md", "EvidenceRegister_EV07.md", "AIUsage.md"
        ),
    )
    shutil.copy(ROOT / "pyproject.toml", proj)
    os.symlink(SA / ".venv", proj / "05-StaticAnalysis/.venv")
    os.symlink(ROOT / "snapshot", proj / "snapshot")
    for gone in (
        "05-StaticAnalysis/RawResults",
        "05-StaticAnalysis/CKMetrics",
        "05-StaticAnalysis/Findings.md",
    ):
        assert not (proj / gone).exists()
    proc = subprocess.run(
        ["bash", "05-StaticAnalysis/ToolConfigurations/run_all.sh"],
        cwd=proj,
        capture_output=True,
        text=True,
        timeout=1500,
        check=False,
    )
    return proj, proc


def test_REQ_017_clean_checkout_produces_every_output(clean_run):
    proj, proc = clean_run
    assert proc.returncode == 0, proc.stdout + proc.stderr
    for step in STEPS:
        assert re.search(rf"^\[ok\] {step} \(", proc.stdout, re.MULTILINE), step
    missing = [p for p in OUTPUTS if not (proj / p).is_file()]
    assert missing == []
    assert "Files written" in proc.stdout


def test_REQ_017_two_runs_identical_apart_from_dates(clean_run):
    proj, proc = clean_run
    assert proc.returncode == 0
    compared = 0
    for pattern in COMPARED_GLOBS:
        for a in sorted(ROOT.glob(pattern)):
            rel = a.relative_to(ROOT)
            b = proj / rel
            assert b.is_file(), rel
            assert _normalise(a.read_text(), ROOT) == _normalise(b.read_text(), proj), rel
            compared += 1
    assert compared >= 20


def test_REQ_017_run_log_every_command_with_exit_code(pipeline):
    log = (SA / "RawResults/run_log.txt").read_text().splitlines()
    assert log[0].startswith("# run_all.sh started")
    stack: list[str] = []
    top_level = []
    for ln in log:
        if ln.startswith("$ "):
            if not stack:
                top_level.append(ln)
            stack.append(ln)
        elif re.fullmatch(r"# exit \d+", ln):
            assert stack, "exit code without a command"
            cmd = stack.pop()
            # grep exits 1 when it finds nothing (a valid "no evidence" result)
            allowed = {"# exit 0", "# exit 1"} if "grep " in cmd else {"# exit 0"}
            assert ln in allowed, (cmd, ln)
    depth = len(stack)
    assert depth == 0, "a command has no exit code"
    # one top-level command per step, in step order
    keys = [
        "fetch_snapshot.sh",
        "sa.revision",
        "sa.tools",
        "sa.complexity inventory",
        "sa.complexity complexity",
        "sa.cccc",
        "ck_metrics.py",
        "sa.deps includes",
        "sa.deps graphs",
        "sa.deps scoring",
        "sa.cppcheck",
        "sa.verification search",
        "sa.verification evlocations",
        "sa.findings",
    ]
    assert len(top_level) == len(keys)
    for ln, key in zip(top_level, keys, strict=True):
        assert key in ln, (key, ln)
    # tool commands run inside the steps are logged too
    text = "\n".join(log)
    for tool in ("$ cloc ", "lizard --csv", "$ cccc ", "$ dot ", "$ cppcheck ", "grep -rn"):
        assert tool in text, tool
