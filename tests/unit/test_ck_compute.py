"""Unit tests for the CK script's metric computation, header map and CCCC parsing.

REQ IDs in the names: REQ-008 (CCCC), REQ-009 (RFC/LCOM script), REQ-010 (CK table).
"""

from __future__ import annotations

import struct

from sa import cccc as cc
from sa import ck_metrics as ck
from sa import ckparse

M = ck.MethodView


def _cls() -> list[ck.MethodView]:
    return [
        M("Foo()", "constructor", True, ["G4Thing::G4Thing(int)"], ["fA", "fB"]),
        M("~Foo()", "destructor", False, [], []),
        M("A()", "method", True, ["B1::Foo::B()", "G4X::Do()"], ["fA"]),
        M("B()", "method", True, ["G4X::Do()"], []),
        M("C() const", "method", True, ["G4Y::Get() const"], ["fB"]),
    ]


def test_REQ_009_rfc_counts_methods_plus_distinct_external_calls():
    methods = _cls()
    assert ck.response_set("Foo", methods) == [
        "G4Thing::G4Thing(int)",
        "G4X::Do()",
        "G4Y::Get() const",
    ]
    assert ck.rfc("Foo", methods) == 5 + 3


def test_REQ_009_lcom4_components_via_fields_and_calls():
    methods = _cls()
    nodes, edges = ck.lcom_graph("Foo", methods)
    assert nodes == ["A()", "B()", "C() const"]  # ctor/dtor excluded
    assert [(a, b) for a, b, _ in edges] == [("A()", "B()")]  # A calls B
    assert ck.lcom4("Foo", methods) == 2  # {A,B}, {C}
    assert ck.lcom1(methods) == 3  # no pair shares a field


def test_REQ_009_lcom_shared_field_joins_methods():
    methods = [
        M("A()", "method", True, [], ["f"]),
        M("B()", "method", True, [], ["f"]),
        M("Get() const", "method", False, [], []),  # declared, no body -> not in LCOM set
    ]
    assert ck.lcom4("X", methods) == 1
    assert ck.lcom1(methods) == 0


def test_REQ_009_own_call_target_requires_exact_method():
    methods = _cls()
    assert ck.own_call_target("B1::Foo::B()", "Foo", methods) == "B()"
    assert ck.own_call_target("B1::Foo::Z()", "Foo", methods) is None
    assert ck.own_call_target("B1::Bar::B()", "Foo", methods) is None


def test_REQ_010_cbo_internal_is_bidirectional():
    uses = {
        "A": {"B1::B", "G4Run", "std::basic_ostream"},
        "B": {"G4Event"},
        "C": {"B1::A"},
    }
    assert ck.cbo_sets("A", uses) == (["B1::B", "B1::C"], ["G4Run", "std::basic_ostream"])
    assert ck.cbo_sets("B", uses) == (["B1::A"], ["G4Event"])


def test_REQ_010_dit_and_noc():
    assert ck.dit([["G4UserRunAction"]]) == (0, 1)
    assert ck.dit([["B1::Base", "G4VUserX", "G4Root"]]) == (1, 3)
    assert ck.dit([]) == (0, 0)
    chains = {"A": [["G4X"]], "B": [["B1::A", "G4X"]], "C": [["B1::A", "G4X"]]}
    assert ck.noc("A", chains) == 2
    assert ck.noc("B", chains) == 0


def test_REQ_010_wmc_sums_lizard_cc_for_class_only():
    text = (
        '1,1,8,0,1,"loc","f.hh","B1::Foo::Get","B1::Foo::Get() const",5,5\n'
        '9,3,48,0,12,"loc","f.cc","B1::Foo::Foo","B1::Foo::Foo()",1,9\n'
        '9,4,48,0,12,"loc","f.cc","B1::FooBar::Run","B1::FooBar::Run()",1,9\n'
        '9,7,48,0,12,"loc","m.cc","main","main()",1,9\n'
    )
    wmc, terms = ck.wmc_from_lizard(text, "Foo")
    assert wmc == 4
    assert len(terms) == 2


def test_REQ_010_tool_method_names_sources():
    same = ck.tool_method(1, 0, {"DIT": 1, "NOC": 0, "CBO": 3})
    assert same.startswith("WMC:lizard; DIT/NOC:ck_metrics.py(libclang)=cccc;")
    assert "(cccc CBO=3)" in same and same.endswith("RFC/LCOM:ck_metrics.py(libclang)")
    diff = ck.tool_method(2, 0, {"DIT": 1, "NOC": 0})
    assert "cccc DIT=1 NOC=0" in diff
    assert "cccc: not reported" in ck.tool_method(1, 0, None)


def test_REQ_010_cccc_values_from_xml():
    xml = (
        "<CCCC_Project><oo_design><module><name>RunAction</name>"
        '<weighted_methods_per_class_unity value="4" level="0"/>'
        '<depth_of_inheritance_tree value="1" level="0"/>'
        '<number_of_children value="0" level="0"/>'
        '<coupling_between_objects value="4" level="0"/>'
        "</module></oo_design></CCCC_Project>"
    )
    assert ck.cccc_values(xml) == {"RunAction": {"WMC": 4, "DIT": 1, "NOC": 0, "CBO": 4}}
    assert cc.parse_cccc_xml(xml) == {"RunAction": {"WMC": 4, "DIT": 1, "NOC": 0, "CBO": 4}}


def test_REQ_008_notes_explain_missing_class_and_metric():
    metrics = {c: {"WMC": 1, "DIT": 1, "NOC": 0, "CBO": 2} for c in cc.B1_CLASSES}
    del metrics["RunAction"]
    del metrics["EventAction"]["CBO"]
    notes = cc.render_notes(["cccc", "x.cc"], metrics, ["x.cc(3): syntax error at token ~"])
    assert "`RunAction`: not reported by CCCC at all" in notes
    assert "`EventAction`: CCCC did not report CBO." in notes
    assert "x.cc(3): syntax error" in notes
    full = cc.render_notes(
        ["cccc"], {c: {"WMC": 1, "DIT": 1, "NOC": 0, "CBO": 2} for c in cc.B1_CLASSES}, []
    )
    assert "None: every B1 class has WMC, DIT, NOC and CBO" in full


def test_REQ_008_parse_errors_extracts_parser_lines():
    log = (
        "Processing a.cc\nB1/include/S.hh(47): syntax error at token ~\n"
        "B1/include/S.hh(36): trying to match namespace_block at 'namespace'\nGenerating HTML\n"
    )
    assert cc.parse_errors(log) == [
        "B1/include/S.hh(47): syntax error at token ~",
        "B1/include/S.hh(36): trying to match namespace_block at 'namespace'",
    ]


def test_REQ_009_configure_header_applies_cmake_defaults():
    tmpl = "#ifndef X\n#cmakedefine G4MULTITHREADED\n#cmakedefine GEANT4_USE_TBB\n#endif\n"
    out = ckparse.configure_header(tmpl)
    assert "#define G4MULTITHREADED" in out
    assert "/* #undef GEANT4_USE_TBB */" in out


def _hmap_lookup(data: bytes, key: str) -> str | None:
    magic, ver, _, soff, _, nb, _ = struct.unpack_from("<4sHHIIII", data, 0)
    assert magic == b"pamh" and ver == 1

    def s(off: int) -> str:
        return data[soff + off : data.index(b"\0", soff + off)].decode()

    b = ckparse._hmap_hash(key) & (nb - 1)
    while True:
        k, p, x = struct.unpack_from("<III", data, 24 + 12 * b)
        if k == 0:
            return None
        if s(k).lower() == key.lower():
            return s(p) + s(x)
        b = (b + 1) & (nb - 1)


def test_REQ_009_header_map_resolves_like_ordered_include_dirs(tmp_path):
    dirs = ["source/a/include", "source/b/include"]
    files = ["source/a/include/G4A.hh", "source/b/include/G4A.hh", "source/b/include/sub/G4B.hh"]
    entries = ckparse.header_map_entries(tmp_path, dirs, files)
    path = tmp_path / "m.hmap"
    ckparse.write_header_map(entries, path)
    data = path.read_bytes()
    root = str(tmp_path.resolve())
    assert _hmap_lookup(data, "G4A.hh") == f"{root}/source/a/include/G4A.hh"  # first dir wins
    assert _hmap_lookup(data, "sub/G4B.hh") == f"{root}/source/b/include/sub/G4B.hh"
    assert _hmap_lookup(data, "missing.hh") is None
