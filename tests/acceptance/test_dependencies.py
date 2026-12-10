"""Acceptance tests for the dependencies slice (REQ-011, REQ-012, REQ-013)."""

from __future__ import annotations

import csv
import re
import subprocess

from conftest import B1, B1_CLASSES, SA

RAW = SA / "RawResults"
DEP = RAW / "dependencies"
LINE_RE = re.compile(r"^(?P<file>[^:]+):(?P<line>\d+): (?P<text>.*)$")


def _include_lines() -> list[re.Match]:
    text = (RAW / "includes.txt").read_text()
    return [LINE_RE.match(ln) for ln in text.splitlines() if not ln.startswith("#")]


def _snapshot_line(rel: str, no: int) -> str:
    return (B1 / rel).read_text().splitlines()[no - 1]


# --- REQ-011 -------------------------------------------------------------------------------


def test_REQ_011_includes_count_matches_grep(pipeline):
    grep = subprocess.run(
        ["grep", "-rn", "#include", "."], cwd=B1, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    lines = _include_lines()
    assert all(lines), "every non-comment line must be file:line: text"
    assert len(lines) == len(grep)
    expected = {(g.split(":")[0].removeprefix("./"), int(g.split(":")[1])) for g in grep}
    assert {(m["file"], int(m["line"])) for m in lines} == expected


def test_REQ_011_includes_quote_snapshot_lines(pipeline):
    for m in _include_lines():
        assert m["file"].endswith((".cc", ".hh"))
        assert "#include" in m["text"]
        assert _snapshot_line(m["file"], int(m["line"])).strip() == m["text"]


# --- REQ-012 -------------------------------------------------------------------------------


def test_REQ_012_graph_files_exist(pipeline):
    for name in ("file_deps.dot", "file_deps.png", "class_deps.dot", "class_deps.png"):
        path = DEP / name
        assert path.is_file() and path.stat().st_size > 0, name
    for png in ("file_deps.png", "class_deps.png"):
        assert (DEP / png).read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_REQ_012_class_graph_nodes_and_edge_styles(pipeline):
    dot = (DEP / "class_deps.dot").read_text()
    for cls in B1_CLASSES:
        assert re.search(rf'^\s*"{cls}" \[shape=box', dot, re.MULTILINE), cls
    edges = re.findall(r'^\s*"(\w+)" -> "(\w+)" \[label="([^"]+)", ([^\]]*)\];', dot, re.MULTILINE)
    assert edges
    for src, dst, label, style in edges:
        assert src in B1_CLASSES
        assert set(label.split(", ")) <= {"inherits", "includes", "uses", "creates"}
        if dst in B1_CLASSES:
            assert "style=solid" in style
        else:
            assert "style=dashed" in style
    internal = {(s, d) for s, d, _, _ in edges if d in B1_CLASSES}
    assert internal and len(internal) < len(edges)


def test_REQ_012_class_edges_match_csv_and_source(pipeline):
    with (DEP / "class_deps.csv").open() as fh:
        rows = list(csv.DictReader(fh))
    assert rows
    for r in rows:
        file, no = r["location"].rsplit(":", 1)
        assert r["to"] in _snapshot_line(file, int(no)) or r["kind"] == "includes", r
    kinds = {(r["from"], r["to"], r["kind"]) for r in rows}
    assert ("ActionInitialization", "SteppingAction", "creates") in kinds
    assert ("SteppingAction", "EventAction", "uses") in kinds
    assert ("RunAction", "G4UserRunAction", "inherits") in kinds


def test_REQ_012_every_file_edge_is_an_include_line(pipeline):
    dot = (DEP / "file_deps.dot").read_text()
    edges = re.findall(r'^\s*"([^"]+)" -> "([^"]+)" \[.*source_line="([^"]+)"', dot, re.MULTILINE)
    includes = {f"{m['file']}:{m['line']}": m for m in _include_lines()}
    assert edges
    for src, dst, where in edges:
        assert where in includes, where
        m = includes[where]
        assert m["file"] == src
        target = re.search(r'#include\s*["<]([^">]+)', m["text"]).group(1)
        assert dst in (target, f"include/{target}")
    active = [m for m in includes.values() if m["text"].startswith("#")]
    assert len(edges) == len(active)


# --- REQ-013 -------------------------------------------------------------------------------


def _chain_rows() -> list[list[str]]:
    text = (DEP / "scoring_chain.md").read_text()
    table = text.split("| from |", 1)[1].split("\n\n", 1)[0].splitlines()[2:]
    return [[c.strip() for c in ln.strip("|").split(" | ")] for ln in table]


def test_REQ_013_required_rows_and_columns(pipeline):
    text = (DEP / "scoring_chain.md").read_text()
    assert "| from | to | purpose | mechanism | file:line |" in text
    pairs = {(r[0], r[1]) for r in _chain_rows()}
    required = {
        ("SteppingAction", "EventAction"),
        ("EventAction", "RunAction"),
        ("SteppingAction", "DetectorConstruction"),
        ("RunAction", "DetectorConstruction"),
    } | {
        ("ActionInitialization", c)
        for c in ("PrimaryGeneratorAction", "RunAction", "EventAction", "SteppingAction")
    }
    assert required <= pairs
    for r in _chain_rows():
        assert all(r[:5]), r


def test_REQ_013_file_lines_contain_described_code(pipeline):
    for r in _chain_rows():
        locs = r[4].split("<br>")
        codes = [c.strip("`") for c in r[5].split("<br>")]
        assert len(locs) == len(codes)
        for loc, code in zip(locs, codes, strict=True):
            file, no = loc.rsplit(":", 1)
            assert _snapshot_line(file, int(no)).strip() == code, loc
        # the row's target class is named in the code it cites (or is created there)
        assert any(r[1] in c or "AddEdep" in c or "Build" in c for c in codes), r


def test_REQ_013_build_vs_buildformaster(pipeline):
    text = (DEP / "scoring_chain.md").read_text()
    assert "| BuildForMaster() | RunAction |" in text
    assert "| Build() | PrimaryGeneratorAction, RunAction, EventAction, SteppingAction |" in text
    for r in _chain_rows():
        if r[0] == "ActionInitialization":
            assert "Build()" in r[3], r
            if r[1] == "RunAction":
                assert "BuildForMaster()" in r[3]
            else:
                assert "Build() only" in r[3]
