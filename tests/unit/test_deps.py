"""Unit tests for sa.deps (REQ-011, REQ-012, REQ-013)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sa import deps


def _b1(tmp_path: Path) -> Path:
    (tmp_path / "include").mkdir()
    (tmp_path / "src").mkdir()
    for cls in deps.B1_CLASSES:
        (tmp_path / "include" / f"{cls}.hh").write_text("")
        (tmp_path / "src" / f"{cls}.cc").write_text("")
    return tmp_path


def test_REQ_011_extract_includes_keeps_commented_lines(tmp_path):
    b1 = _b1(tmp_path)
    (b1 / "src" / "RunAction.cc").write_text(
        '#include "RunAction.hh"\n// #include "Randomize.hh"\nint x;\n'
    )
    incs = [i for i in deps.extract_includes(b1) if i.file == "src/RunAction.cc"]
    assert [(i.line, i.target, i.active) for i in incs] == [
        (1, "RunAction.hh", True),
        (2, "Randomize.hh", False),
    ]


def test_REQ_012_class_edges_kinds(tmp_path):
    b1 = _b1(tmp_path)
    (b1 / "include" / "SteppingAction.hh").write_text(
        '#include "G4UserSteppingAction.hh"\n'
        "class SteppingAction : public G4UserSteppingAction\n"
        "{ EventAction* fEventAction; G4double x; };\n"
    )
    (b1 / "src" / "SteppingAction.cc").write_text(
        '#include "EventAction.hh"\n'
        "// G4Box in a comment is ignored\n"
        'void f() { auto s = "G4Cons"; new G4Trd; }\n'
    )
    got = {(e.dst, e.kind) for e in deps.class_edges(b1) if e.src == "SteppingAction"}
    assert got == {
        ("G4UserSteppingAction", "inherits"),
        ("G4UserSteppingAction", "includes"),
        ("EventAction", "uses"),
        ("EventAction", "includes"),
        ("G4Trd", "creates"),
    }


def test_REQ_013_locate_nth_match_and_missing(tmp_path):
    (tmp_path / "a.cc").write_text("x = new A;\ny = 1;\nx = new A;\n")
    assert deps.locate(tmp_path, "a.cc", r"new A#2") == (3, "x = new A;")
    with pytest.raises(SystemExit):
        deps.locate(tmp_path, "a.cc", r"new B")
