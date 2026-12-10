"""Acceptance tests for the tooling-decisions slice (REQ-004, REQ-005)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conftest import EV, ROOT, SA

TC = SA / "ToolConfigurations"
TOOLS_MD = TC / "tools.md"
DECISION_LOG = EV / "DecisionLog.md"
APT = "sudo apt install cppcheck cccc cloc graphviz"
TOOL_NAMES = ["lizard", "cloc", "cccc", "cppcheck", "graphviz dot", "libclang", "python"]
ANALYSIS_STEPS = ["inventory", "complexity", "cccc", "ck", "includes", "graphs", "cppcheck"]


# --- REQ-005 -------------------------------------------------------------------------------


def _tools_rows() -> dict[str, list[str]]:
    rows = {}
    for line in TOOLS_MD.read_text().splitlines():
        if line.startswith("| ") and not line.startswith("| Tool ") and "---" not in line:
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
            rows[cells[0]] = cells
    return rows


def test_REQ_005_tools_md_one_row_per_tool(pipeline):
    rows = _tools_rows()
    assert sorted(rows) == sorted(TOOL_NAMES)
    for name, (_, version, command, config, run_date) in rows.items():
        assert re.search(r"\d+\.\d+", version), (name, version)
        assert command.startswith("`") and len(command) > 10, (name, command)
        assert "05-StaticAnalysis/ToolConfigurations/" in config, (name, config)
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", run_date), (name, run_date)


def _out(*cmd: str) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return (proc.stdout or proc.stderr).strip().splitlines()[0]


def test_REQ_005_versions_match_installed_tools(pipeline):
    rows = _tools_rows()
    venv_bin = SA / ".venv" / "bin"
    assert rows["lizard"][1] == _out(str(venv_bin / "lizard"), "--version")
    assert rows["cppcheck"][1] == _out("cppcheck", "--version")
    assert rows["cloc"][1] == _out("cloc", "--version")
    assert _out("dot", "-V") in rows["graphviz dot"][1]
    assert _out(str(venv_bin / "python"), "--version") in rows["python"][1]
    assert rows["libclang"][1].startswith("18.1.1")


def test_REQ_005_config_files_saved_in_toolconfigurations(pipeline):
    for name, (_, _, _, config, _) in _tools_rows().items():
        for path in re.findall(r"05-StaticAnalysis/ToolConfigurations/[\w.]+", config):
            assert (ROOT / path).is_file(), (name, path)
    for opts in ["lizard", "cloc", "cccc", "cppcheck", "dot", "libclang"]:
        f = TC / f"{opts}.options"
        options = [ln for ln in f.read_text().splitlines() if ln and not ln.startswith("#")]
        assert options, f
        command = _tools_rows()["graphviz dot" if opts == "dot" else opts][2]
        assert all(o in command for o in options), (opts, command)


def test_REQ_005_lizard_libclang_pinned_in_venv(pipeline):
    reqs = (TC / "requirements.txt").read_text()
    pins = dict(ln.split("==") for ln in reqs.splitlines() if "==" in ln and not ln.startswith("#"))
    assert "lizard" in pins and "libclang" in pins
    py = SA / ".venv" / "bin" / "python"
    for pkg in ("lizard", "libclang"):
        out = subprocess.run(
            [str(py), "-c", f"import importlib.metadata as m; print(m.version('{pkg}'))"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        assert out == pins[pkg], pkg
    subprocess.run([str(py), "-c", "import clang.cindex, lizard"], check=True)


def test_REQ_005_tools_step_logged(pipeline):
    log = (SA / "RawResults" / "run_log.txt").read_text()
    assert "-m sa.tools --root ." in log
    if pipeline is not None:
        assert "[ok] tools" in pipeline.stdout


def _path_without(tool: str, tmp_path: Path) -> str:
    """A PATH holding links to every system program except `tool`."""
    fake = tmp_path / "bin"
    fake.mkdir()
    for d in ("/usr/local/bin", "/usr/bin", "/bin"):
        if not os.path.isdir(d):
            continue
        for entry in os.scandir(d):
            if entry.name != tool and not os.path.lexists(fake / entry.name):
                (fake / entry.name).symlink_to(entry.path)
    return str(fake)


@pytest.mark.parametrize("tool,package", [("cccc", "cccc"), ("dot", "graphviz")])
def test_REQ_005_missing_tool_fails_before_analysis(pipeline, tmp_path, tool, package):
    proj = tmp_path / "proj"
    shutil.copytree(
        TC,
        proj / "05-StaticAnalysis/ToolConfigurations",
        ignore=shutil.ignore_patterns("__pycache__", "tools.md"),
    )
    (proj / "05-StaticAnalysis/.venv").symlink_to(SA / ".venv")
    (proj / "snapshot").symlink_to(ROOT / "snapshot")
    env = {**os.environ, "PATH": _path_without(tool, tmp_path)}
    proc = subprocess.run(
        ["bash", str(proj / "05-StaticAnalysis/ToolConfigurations/run_all.sh")],
        cwd=proj,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    out = proc.stdout + proc.stderr
    assert proc.returncode != 0, out
    assert "[FAIL] tools" in proc.stdout, out
    assert f"{tool} ({package})" in out
    assert APT in out
    for step in ANALYSIS_STEPS:
        assert f"] {step}" not in proc.stdout, out
    assert not (proj / "05-StaticAnalysis/ToolConfigurations/tools.md").exists()


# --- REQ-004 -------------------------------------------------------------------------------

REQUIRED_DECISIONS = {
    "revision": [r"11\.5\.0", r"11\.4\.3", r"master", r"CP3", r"re-check"],
    "zip": [r"ZIP", r"download|fetch|clone"],
    "tools": [r"Understand", r"open-source"],
    "wmc": [r"WMC", r"[Cc]onstructor", r"[Dd]estructor"],
    "dit_cbo": [r"DIT", r"CBO", r"Geant4 base"],
    "lcom": [r"LCOM\d"],
    "cc": [r"[Cc]yclomatic", r"\b10\b", r"literature"],
}


def _entries() -> list[tuple[str, list[str]]]:
    entries: list[tuple[str, list[str]]] = []
    for line in DECISION_LOG.read_text().splitlines():
        if line.startswith("## "):
            entries.append((line, []))
        elif entries and line.strip():
            entries[-1][1].append(line)
    return entries


def test_REQ_004_decision_log_entries_dated_and_short(pipeline):
    entries = _entries()
    assert len(entries) >= 7
    for heading, body in entries:
        assert re.search(r"\(\d{4}-\d{2}-\d{2}\)", heading), heading
        assert len(body) <= 5, heading
        text = "\n".join(body)
        for label in ("Decision:", "Alternatives:", "Reason:"):
            assert label in text, (heading, label)


@pytest.mark.parametrize("topic", sorted(REQUIRED_DECISIONS))
def test_REQ_004_decision_log_covers_required_decision(pipeline, topic):
    patterns = REQUIRED_DECISIONS[topic]
    matching = [
        h
        for h, body in _entries()
        if all(re.search(p, h + "\n" + "\n".join(body)) for p in patterns)
    ]
    assert len(matching) == 1, (topic, matching)
