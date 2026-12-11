"""Acceptance tests for the static-findings slice (REQ-014)."""

from __future__ import annotations

import csv
import re

from conftest import B1, ROOT, SA

RAW = SA / "RawResults"
B1_REL = B1.relative_to(ROOT).as_posix()
DIAG_RE = re.compile(r"^(.+?):(\d+):(\d+): (\w+): (.*) \[(\w+)\]$")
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


def _raw() -> str:
    return (RAW / "cppcheck.txt").read_text()


def _diagnostics() -> list[tuple[str, ...]]:
    return [m.groups() for m in map(DIAG_RE.match, _raw().splitlines()) if m]


def _rows() -> list[dict[str, str]]:
    with (RAW / "cppcheck_classified.csv").open() as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == HEADER
        return list(reader)


def test_REQ_014_raw_output_with_required_options_and_geant4_includes(pipeline):
    text = _raw()
    command = next(ln for ln in text.splitlines() if ln.startswith("# Command: "))
    for opt in ("--enable=all", "--std=c++17", "--inline-suppr"):
        assert f" {opt} " in command, opt
    assert f"-I {B1_REL}/include" in command
    assert "-I <flat copy of snapshot source/**/include>" in command
    assert "headers copied from snapshot/geant4-v11.5.0/source/**/include" in text
    # Geant4 headers resolved: no unresolved-include diagnostics, no aborted analysis
    ids = {d[5] for d in _diagnostics()}
    assert "missingInclude" not in ids
    assert "preprocessorErrorDirective" not in ids
    assert _diagnostics(), "cppcheck produced no diagnostics at all"


def test_REQ_014_one_row_per_finding(pipeline):
    findings = sorted(
        (f.removeprefix(B1_REL + "/"), int(line), sev, msg, cid)
        for f, line, _col, sev, msg, cid in _diagnostics()
        if f.startswith(B1_REL + "/") and sev != "information"
    )
    rows = _rows()
    got = sorted((r["file"], int(r["line"]), r["severity"], r["message"]) for r in rows)
    assert got == [f[:4] for f in findings]
    assert [r["id"] for r in rows] == [f"CPP-{i:03d}" for i in range(1, len(rows) + 1)]


def test_REQ_014_classification_values_and_review_flag(pipeline):
    rows = _rows()
    assert rows
    for r in rows:
        assert r["classification"] in {"genuine", "style", "false-positive"}, r
        assert r["rationale"].strip(), r
        assert r["reviewed_by_person3"] == "no"
        line = (B1 / r["file"]).read_text().splitlines()[int(r["line"]) - 1]
        assert line.strip(), r


def test_REQ_014_unresolved_header_findings_are_false_positive():
    from sa import cppcheck

    d = cppcheck.Diagnostic(
        f"{B1_REL}/src/RunAction.cc", 34, "information", "Include file not found.", "missingInclude"
    )
    rule = cppcheck.classify(d)
    assert rule.classification == "false-positive"
    assert "Geant4 header" in rule.rationale
