"""Acceptance tests for the CK-metrics slice (REQ-008, REQ-009, REQ-010)."""

from __future__ import annotations

import csv
import re
import subprocess
import xml.etree.ElementTree as ET

import pytest
from conftest import B1, B1_CLASSES, ROOT, SA, SNAPSHOT

RAW = SA / "RawResults"
CCCC = RAW / "cccc"
CK = SA / "CKMetrics"
WORKING = CK / "working"
PY = SA / ".venv" / "bin" / "python"
SCRIPT = SA / "ToolConfigurations" / "ck_metrics.py"
HEADER = (
    "class,WMC,DIT_B1_only,DIT_incl_Geant4,NOC,CBO_internal,CBO_external,RFC,LCOM,"
    "LCOM_variant,tool_method"
)
CCCC_TAGS = {
    "WMC": "weighted_methods_per_class_unity",
    "DIT": "depth_of_inheritance_tree",
    "NOC": "number_of_children",
    "CBO": "coupling_between_objects",
}


# --- helpers: re-derive the metrics from a working file ------------------------------------


def _working(cls: str) -> dict:
    text = (WORKING / f"{cls}.md").read_text()
    methods = []
    for m in re.finditer(
        r"^\| (\d+) \| `([^`]+)` \| (\w+) \| (\S+) \| (.+?) \| (yes|no) \|$", text, re.MULTILINE
    ):
        methods.append({"name": m.group(2), "kind": m.group(3), "body": m.group(5)})
    sections = re.split(r"^### M\d+: ", text, flags=re.MULTILINE)[1:]
    assert len(sections) == len(methods), cls
    for meth, sec in zip(methods, sections, strict=True):
        assert sec.startswith(f"`{meth['name']}`"), (cls, meth["name"])
        calls_block = sec.split("- Fields used")[0]
        meth["calls"] = re.findall(r"^  - `([^`]+)`$", calls_block, re.MULTILINE)
        fields_line = re.search(r"^- Fields used \((\d+)\): (.*)$", sec, re.MULTILINE)
        meth["fields"] = re.findall(r"`([^`]+)`", fields_line.group(2))
        assert int(fields_line.group(1)) == len(meth["fields"])
        n_calls = int(re.search(r"^- Calls \((\d+)\):", sec, re.MULTILINE).group(1))
        assert n_calls == len(meth["calls"])
    result = dict(
        re.findall(r"^- (RFC|LCOM4|LCOM1|CBO_internal|CBO_external): (\d+)$", text, re.MULTILINE)
    )
    return {"text": text, "methods": methods, "result": {k: int(v) for k, v in result.items()}}


def _derive(cls: str, methods: list[dict]) -> tuple[int, int, int]:
    """(RFC, LCOM4, LCOM1) recomputed from the method lists only."""
    prefix = f"B1::{cls}::"
    names = {m["name"] for m in methods}

    def own(call: str) -> str | None:
        rest = call.removeprefix(prefix)
        return rest if call.startswith(prefix) and rest in names else None

    r = {c for m in methods for c in m["calls"] if own(c) is None}
    rfc = len(methods) + len(r)
    nodes = [
        m
        for m in methods
        if m["kind"] == "method" and "no body" not in m["body"] and m["body"] != "(none)"
    ]
    parent = {m["name"]: m["name"] for m in nodes}

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    lcom1 = 0
    for i, a in enumerate(nodes):
        for b in nodes[i + 1 :]:
            shared = set(a["fields"]) & set(b["fields"])
            calls = any(own(c) == b["name"] for c in a["calls"]) or any(
                own(c) == a["name"] for c in b["calls"]
            )
            if not shared:
                lcom1 += 1
            if shared or calls:
                parent[find(a["name"])] = find(b["name"])
    lcom4 = len({find(m["name"]) for m in nodes})
    return rfc, lcom4, lcom1


def _rows() -> list[dict[str, str]]:
    with (CK / "ck_metrics.csv").open(newline="") as fh:
        return list(csv.DictReader(fh))


def _lizard_cc(cls: str) -> int:
    total = 0
    with (RAW / "lizard_functions.csv").open(newline="") as fh:
        for row in csv.reader(fh):
            if row and row[7].startswith(f"B1::{cls}::"):
                total += int(row[1])
    return total


# --- REQ-008 -------------------------------------------------------------------------------


def test_REQ_008_cccc_html_and_xml_present(pipeline):
    assert (CCCC / "cccc.html").stat().st_size > 0
    assert (CCCC / "cccc.xml").stat().st_size > 0
    for cls in B1_CLASSES:
        assert (CCCC / f"{cls}.html").exists(), cls
        assert (CCCC / f"{cls}.xml").exists(), cls


def test_REQ_008_cccc_ran_on_b1_src_and_include(pipeline):
    log = (RAW / "run_log.txt").read_text()
    cmd = next(ln for ln in log.splitlines() if ln.startswith("$ cccc "))
    b1 = B1.relative_to(ROOT).as_posix()
    for cls in B1_CLASSES:
        assert f"{b1}/src/{cls}.cc" in cmd
        assert f"{b1}/include/{cls}.hh" in cmd
    assert "--outdir=05-StaticAnalysis/RawResults/cccc" in cmd


@pytest.mark.parametrize("cls", B1_CLASSES)
def test_REQ_008_each_class_has_ck_values_or_note(pipeline, cls):
    tree = ET.parse(CCCC / "cccc.xml")
    mods = {(m.findtext("name") or "").strip(): m for m in tree.iterfind("./oo_design/module")}
    notes = (CCCC / "NOTES.md").read_text()
    mod = mods.get(cls)
    for metric, tag in CCCC_TAGS.items():
        el = mod.find(tag) if mod is not None else None
        if el is None or not el.get("value", "").isdigit():
            assert re.search(rf"`{cls}`.*{metric}|`{cls}`: not reported", notes), (cls, metric)
        else:
            # NOTES.md table repeats CCCC's value
            row = re.search(rf"^\| {cls} \|(.*)$", notes, re.MULTILINE).group(1)
            cells = [c.strip() for c in row.split("|")[:-1]]
            assert cells[list(CCCC_TAGS).index(metric)] == el.get("value"), (cls, metric)


# --- REQ-009 -------------------------------------------------------------------------------


def test_REQ_009_help_states_rfc_definition_and_lcom_variant(pipeline):
    proc = subprocess.run(
        [str(PY), str(SCRIPT), "--help"], capture_output=True, text=True, check=False, cwd=ROOT
    )
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout
    assert re.search(r"RFC\s+Response For a Class = \|M\| \+ \|R\|", out)
    assert "LCOM4" in out and "connected components" in out
    assert "LCOM1" in out


@pytest.mark.parametrize("cls", B1_CLASSES)
def test_REQ_009_working_file_lists_every_method(pipeline, cls):
    w = _working(cls)
    names = [m["name"] for m in w["methods"]]
    # every function lizard found for the class (bodies in .cc/.hh) is listed
    with (RAW / "lizard_functions.csv").open(newline="") as fh:
        for row in csv.reader(fh):
            if row and row[7].startswith(f"B1::{cls}::"):
                method = row[7].split("::")[-1]
                assert any(n.split("(")[0] == method for n in names), (cls, method)
    # every declaration in the header's class body is listed (incl. "= default" ones)
    header = (B1 / "include" / f"{cls}.hh").read_text()
    decls = re.findall(r"^\s+(?:[\w:<>*& ]+?[\s*&])?(~?\w+)\(", header, re.MULTILINE)
    for d in decls:
        assert any(n.split("(")[0] == d for n in names), (cls, d)
    assert len(names) == len(set(names))
    assert len(names) == len(decls)


@pytest.mark.parametrize("cls", B1_CLASSES)
def test_REQ_009_rfc_lcom_derivable_from_working_lists(pipeline, cls):
    w = _working(cls)
    rfc, lcom4, lcom1 = _derive(cls, w["methods"])
    assert w["result"]["RFC"] == rfc
    assert w["result"]["LCOM4"] == lcom4
    assert w["result"]["LCOM1"] == lcom1
    assert f"RFC = |M| + |R| = {len(w['methods'])} + {rfc - len(w['methods'])} = {rfc}" in w["text"]


def test_REQ_009_working_calls_and_fields_match_source(pipeline):
    """Spot-check the libclang lists against the source text."""
    ev = {m["name"]: m for m in _working("EventAction")["methods"]}
    assert ev["EndOfEventAction(const G4Event *)"]["calls"] == ["B1::RunAction::AddEdep(G4double)"]
    assert set(ev["EndOfEventAction(const G4Event *)"]["fields"]) == {"fRunAction", "fEdep"}
    assert ev["AddEdep(G4double)"]["fields"] == ["fEdep"]
    st = {m["name"]: m for m in _working("SteppingAction")["methods"]}
    calls = st["UserSteppingAction(const G4Step *)"]["calls"]
    assert "B1::EventAction::AddEdep(G4double)" in calls
    assert "B1::DetectorConstruction::GetScoringVolume() const" in calls
    src = (B1 / "src" / "SteppingAction.cc").read_text()
    assert "fEventAction->AddEdep(" in src and "GetScoringVolume()" in src


def test_REQ_009_parse_uses_snapshot_include_paths_and_saves_diagnostics(pipeline):
    text = (RAW / "ck_parse_diagnostics.txt").read_text()
    dirs = subprocess.run(
        ["find", "source", "-type", "d", "-name", "include"],
        cwd=SNAPSHOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    snap = SNAPSHOT.relative_to(ROOT).as_posix()
    listed = re.findall(r"^#   (snapshot/\S+/include)$", text, re.MULTILINE)
    assert sorted(listed) == sorted(f"{snap}/{d}" for d in dirs)
    for cls in B1_CLASSES:
        assert re.search(rf"^src/{cls}\.cc: ", text, re.MULTILINE), cls
    assert "-std=c++17" in text
    # Reproducible output: project-root paths are written relative (standard.md).
    assert str(ROOT.resolve()) not in text


# --- REQ-010 -------------------------------------------------------------------------------


def test_REQ_010_csv_header_and_one_row_per_class(pipeline):
    lines = (CK / "ck_metrics.csv").read_text().splitlines()
    assert lines[0] == HEADER
    rows = _rows()
    assert sorted(r["class"] for r in rows) == sorted(B1_CLASSES)
    assert len(rows) == 6


@pytest.mark.parametrize("cls", B1_CLASSES)
def test_REQ_010_rfc_lcom_equal_working_and_wmc_equals_lizard(pipeline, cls):
    row = next(r for r in _rows() if r["class"] == cls)
    w = _working(cls)
    assert int(row["RFC"]) == w["result"]["RFC"]
    assert int(row["LCOM"]) == w["result"]["LCOM4"]
    assert row["LCOM_variant"] == "LCOM4"
    assert int(row["CBO_internal"]) == w["result"]["CBO_internal"]
    assert int(row["CBO_external"]) == w["result"]["CBO_external"]
    # DecisionLog D4: constructors/destructors included -> all B1::<Class>::* lizard rows
    assert "constructors and destructors" in (ROOT / "07-Evidence" / "DecisionLog.md").read_text()
    assert int(row["WMC"]) == _lizard_cc(cls)
    for col in ("DIT_B1_only", "DIT_incl_Geant4", "NOC"):
        assert row[col].isdigit()


def test_REQ_010_tool_method_names_each_metric_source(pipeline):
    for row in _rows():
        tm = row["tool_method"]
        assert "WMC:lizard" in tm
        assert re.search(r"DIT/NOC:\S*(ck_metrics\.py|cccc)", tm)
        assert re.search(r"CBO:\S*(ck_metrics\.py|cccc)", tm)
        assert "RFC/LCOM:ck_metrics.py" in tm


def test_REQ_010_dit_noc_consistent_with_cccc(pipeline):
    tree = ET.parse(CCCC / "cccc.xml")
    mods = {(m.findtext("name") or "").strip(): m for m in tree.iterfind("./oo_design/module")}
    for row in _rows():
        mod = mods[row["class"]]
        cccc_dit = mod.find("depth_of_inheritance_tree").get("value")
        cccc_noc = mod.find("number_of_children").get("value")
        if row["DIT_incl_Geant4"] == cccc_dit and row["NOC"] == cccc_noc:
            assert "=cccc" in row["tool_method"]
        else:
            assert f"cccc DIT={cccc_dit}" in row["tool_method"]
        assert row["DIT_B1_only"] == "0"  # every B1 base class is a Geant4 class


def test_REQ_010_ck_step_logged(pipeline):
    log = (RAW / "run_log.txt").read_text()
    assert re.search(
        r"^\$ \S*python \S*ToolConfigurations/ck_metrics\.py --root \.$", log, re.MULTILINE
    )
