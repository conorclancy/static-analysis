"""Acceptance tests for the size-complexity slice (REQ-006, REQ-007)."""

from __future__ import annotations

import csv
import re
import subprocess

from conftest import B1, B1_CLASSES, ROOT, SA

RAW = SA / "RawResults"
B1_REL = B1.relative_to(ROOT).as_posix()
IN_SCOPE = (
    [f"src/{c}.cc" for c in B1_CLASSES]
    + [f"include/{c}.hh" for c in B1_CLASSES]
    + ["exampleB1.cc", "CMakeLists.txt"]
)
IN_SCOPE_CC = [f"src/{c}.cc" for c in B1_CLASSES] + ["exampleB1.cc"]


def _b1_files() -> dict[str, int]:
    out = subprocess.run(
        ["find", ".", "-type", "f", "-printf", "%P\t%s\n"],
        cwd=B1,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return {p: int(s) for p, s in (ln.split("\t") for ln in out.splitlines())}


# --- REQ-006 -------------------------------------------------------------------------------


def test_REQ_006_inventory_lists_every_b1_file_with_size(pipeline):
    text = (RAW / "inventory.txt").read_text()
    listed = {
        m.group(1): int(m.group(2))
        for m in re.finditer(r"^(\S+)\s+(\d+)$", text.split("## cloc")[0], re.MULTILINE)
    }
    assert listed == _b1_files()


def test_REQ_006_inventory_has_cloc_by_file_for_in_scope_files(pipeline):
    text = (RAW / "inventory.txt").read_text()
    files_part, cloc_part = text.split("## cloc --by-file", 1)
    assert "$ cloc --by-file" in cloc_part
    assert "github.com/AlDanial/cloc" in cloc_part and "SUM:" in cloc_part
    assert len(IN_SCOPE) == 14
    for rel in IN_SCOPE:
        assert re.search(rf"^{re.escape(rel)}\s+\d+$", files_part, re.MULTILINE), rel
        row = re.search(
            rf"^{re.escape(B1_REL + '/' + rel)}\s+(\d+)\s+(\d+)\s+(\d+)$", cloc_part, re.MULTILINE
        )
        assert row, rel
    # cloc counts in the inventory agree with cloc.csv
    with (RAW / "cloc.csv").open() as fh:
        csv_rows = {r["filename"]: r for r in csv.DictReader(fh)}
    for rel in IN_SCOPE:
        path = f"{B1_REL}/{rel}"
        m = re.search(rf"^{re.escape(path)}\s+(\d+)\s+(\d+)\s+(\d+)$", cloc_part, re.MULTILINE)
        assert m.groups() == tuple(csv_rows[path][k] for k in ("blank", "comment", "code")), rel


def test_REQ_006_inventory_step_logged(pipeline):
    log = (RAW / "run_log.txt").read_text()
    assert "-m sa.complexity inventory --root ." in log
    if pipeline is not None:
        assert "[ok] inventory" in pipeline.stdout


# --- REQ-007 -------------------------------------------------------------------------------


def _lizard_rows() -> list[list[str]]:
    with (RAW / "lizard_functions.csv").open() as fh:
        return [r for r in csv.reader(fh) if r]


def test_REQ_007_lizard_csv_is_raw_output_one_row_per_function(pipeline):
    rows = _lizard_rows()
    assert rows, "lizard_functions.csv empty"
    for r in rows:
        assert len(r) == 11, r
        nloc, ccn, _tok, params = (int(x) for x in r[:4])
        assert nloc >= 1 and ccn >= 1 and params >= 0
        assert r[6].startswith(B1_REL + "/")
    # one row per function: no duplicate (file, start line)
    keys = [(r[6], r[9]) for r in rows]
    assert len(keys) == len(set(keys))
    # it equals a fresh lizard run with the configured options
    opts = [
        ln.strip()
        for ln in (SA / "ToolConfigurations/lizard.options").read_text().splitlines()
        if ln.strip() and not ln.startswith("#")
    ]
    fresh = subprocess.run(
        [str(SA / ".venv/bin/lizard"), *opts, B1_REL],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert fresh == (RAW / "lizard_functions.csv").read_text()
    names = {r[7] for r in rows}
    assert "main" in names and "B1::DetectorConstruction::Construct" in names


def test_REQ_007_cloc_csv_is_by_file_csv(pipeline):
    with (RAW / "cloc.csv").open() as fh:
        reader = csv.reader(fh)
        header = next(reader)
        rows = list(reader)
    assert header[:5] == ["language", "filename", "blank", "comment", "code"]
    files = {r[1] for r in rows}
    for rel in IN_SCOPE:
        assert f"{B1_REL}/{rel}" in files, rel
    assert rows[-1][0] == "SUM"


def _summary() -> list[dict[str, str]]:
    with (RAW / "complexity_summary.csv").open() as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == ["scope", "name", "function_count", "mean_cc", "max_cc", "nloc"]
        return list(reader)


def _expected(rows: list[list[str]]) -> tuple[int, float, int, int]:
    ccs = [int(r[1]) for r in rows]
    mean = sum(ccs) / len(ccs) if ccs else 0.0
    return len(rows), mean, max(ccs, default=0), sum(int(r[0]) for r in rows)


def _check(row: dict[str, str], lizard: list[list[str]]) -> None:
    count, mean, mx, nloc = _expected(lizard)
    assert int(row["function_count"]) == count, row
    assert abs(float(row["mean_cc"]) - mean) < 0.005, row
    assert int(row["max_cc"]) == mx, row
    assert int(row["nloc"]) == nloc, row


def test_REQ_007_summary_one_row_per_cc_file_and_class(pipeline):
    rows = _summary()
    files = [r["name"] for r in rows if r["scope"] == "file"]
    classes = [r["name"] for r in rows if r["scope"] == "class"]
    assert sorted(files) == sorted(IN_SCOPE_CC)
    assert sorted(classes) == sorted(B1_CLASSES)
    assert len(rows) == len(IN_SCOPE_CC) + len(B1_CLASSES)


def test_REQ_007_summary_values_recomputed_from_lizard(pipeline):
    lizard = _lizard_rows()
    for row in _summary():
        if row["scope"] == "file":
            sel = [r for r in lizard if r[6] == f"{B1_REL}/{row['name']}"]
            assert sel, row
        else:
            sel = [r for r in lizard if r[7].startswith(f"B1::{row['name']}::")]
        _check(row, sel)


def test_REQ_007_cc_over_guideline_matches_lizard(pipeline):
    with (RAW / "cc_over_guideline.csv").open() as fh:
        reader = csv.reader(fh)
        header = next(reader)
        listed = [r for r in reader if r]
    assert header[:2] == ["file", "function"] and "cc" in header
    over = [r for r in _lizard_rows() if int(r[1]) > 10]
    assert sorted((r[0], r[1]) for r in listed) == sorted((r[6], r[7]) for r in over)
    md = (RAW / "complexity_summary.md").read_text()
    noun = "function" if len(over) == 1 else "functions"
    assert f"{len(over)} {noun} above the literature guideline of 10" in md
    if not over:
        assert listed == []
        assert "0 functions above the literature guideline of 10" in md


def test_REQ_007_complexity_step_logged(pipeline):
    log = (RAW / "run_log.txt").read_text()
    assert "-m sa.complexity complexity --root ." in log
    assert "lizard --csv" in log and "cloc --by-file --csv" in log
    if pipeline is not None:
        assert "[ok] complexity" in pipeline.stdout
