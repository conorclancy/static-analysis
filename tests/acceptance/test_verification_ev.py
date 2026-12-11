"""Acceptance tests for the verification-ev slice (REQ-015, REQ-016)."""

from __future__ import annotations

import re
import subprocess

from conftest import B1, SA, SNAPSHOT

RAW = SA / "RawResults"
CATEGORIES = {
    "automated test with assertions",
    "regression comparison against reference output",
    "example macro only",
    "none",
}
FR_OWNERS = {
    "FR-01": "SteppingAction",
    "FR-02": "EventAction",
    "FR-03": "RunAction",
    "FR-04": "DetectorConstruction",
    "FR-05": "RunAction",
}


def _evidence() -> str:
    return (RAW / "verification_evidence.md").read_text()


def _table(text: str, first_col: str) -> list[list[str]]:
    rows = []
    for ln in text.splitlines():
        if ln.startswith(f"| {first_col}"):
            rows.append([c.strip() for c in ln.strip().strip("|").split(" | ")])
    return rows


def _b1_line(rel: str, no: int) -> str:
    return (B1 / rel).read_text().splitlines()[no - 1].strip()


# --- REQ-015 -------------------------------------------------------------------------------


def test_REQ_015_search_commands_with_outputs(pipeline):
    text = _evidence()
    assert (
        "$ grep -rn exampleB1 --include=CMakeLists.txt --include=*.cmake ." in text
        or "$ grep -rn 'exampleB1' --include=CMakeLists.txt --include=*.cmake ." in text
    )
    blocks = re.findall(r"```\n\$ (.*?)\n(.*?)# exit (\d)\n```", text, re.DOTALL)
    assert len(blocks) >= 5
    # the CMake grep block reproduces the real grep output
    real = subprocess.run(
        ["grep", "-rn", "exampleB1", "--include=CMakeLists.txt", "--include=*.cmake", "."],
        cwd=SNAPSHOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.splitlines()
    cmake_block = next(out for cmd, out, _ in blocks if cmd.startswith("grep -rn exampleB1"))
    assert sorted(cmake_block.splitlines()) == sorted(real)


def test_REQ_015_ctest_asserts_and_exceptions_reported(pipeline):
    text = _evidence()
    assert re.search(r"- CTest registration for B1: \d+", text)
    assert re.search(r"- Asserts in B1 code: \d+", text)
    assert re.search(r"- Reference-value comparisons in B1 code: \d+", text)
    m = re.search(r"- G4Exception calls in B1 code: (\d+)(.*)", text)
    real = subprocess.run(
        ["grep", "-rn", "G4Exception(", "--include=*.cc", "--include=*.hh", "."],
        cwd=B1,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.splitlines()
    assert int(m.group(1)) == len(real)
    for loc in re.findall(r"`([\w/.]+):(\d+)`", m.group(2)):
        assert "G4Exception(" in _b1_line(loc[0], int(loc[1]))


def test_REQ_015_one_row_per_fr_with_one_category(pipeline):
    rows = _table(_evidence(), "FR-")
    assert [r[0] for r in rows] == list(FR_OWNERS)
    for r in rows:
        assert FR_OWNERS[r[0]] in r[1]
        assert r[4] in CATEGORIES, r
        for rel, no in re.findall(r"`([\w/.]+):(\d+)`", r[2]):
            assert _b1_line(rel, int(no)), (r[0], rel, no)


def test_REQ_015_macros_are_never_tests(pipeline):
    text = _evidence()
    registered = int(re.search(r"- CTest registration for B1: (\d+)", text).group(1))
    for r in _table(text, "FR-"):
        if registered == 0:
            assert r[4] != "automated test with assertions", r
            assert r[5] in ("Implemented but not verified", "Indeterminate"), r


# --- REQ-016 -------------------------------------------------------------------------------


def test_REQ_016_ev_rows_and_ranges(pipeline):
    text = (RAW / "ev_location_check.md").read_text()
    rows = _table(text, "EV-")
    expected = {
        "EV-02": ("src/SteppingAction.cc", "48–65"),
        "EV-03": ("src/EventAction.cc", "42–53"),
        "EV-04": ("src/RunAction.cc", "82–106"),
    }
    assert [r[0] for r in rows] == list(expected)
    for r in rows:
        file, old = expected[r[0]]
        assert r[2] == f"`{file}`" and r[3] == old
        start, end = map(int, r[4].split("–"))
        assert r[5] == ("unchanged" if r[4] == old else "moved")
        quotes = re.findall(r"(\d+): `(.*?)`(?:<br>|$)", r[6])
        assert quotes, r
        for no, code in quotes:
            assert start <= int(no) <= end
            assert _b1_line(file, int(no)) == code


def test_REQ_016_scoring_volume_named_with_file_line(pipeline):
    text = (RAW / "ev_location_check.md").read_text()
    section = text.split("## Scoring volume at v11.5.0", 1)[1]
    m = re.search(r"`src/DetectorConstruction.cc:(\d+)`: `(fScoringVolume = (\w+);)`", section)
    assert m
    assert _b1_line("src/DetectorConstruction.cc", int(m.group(1))) == m.group(2)
    assert f"`{m.group(3)}`" in section
