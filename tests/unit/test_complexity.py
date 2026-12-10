"""Unit tests for sa.complexity (REQ-006, REQ-007)."""

from pathlib import Path

from sa import complexity as cx

P = "snap/B1"


def _line(nloc, ccn, params, file, name, start, end):
    return (
        f'{nloc},{ccn},10,{params},{end - start + 1},"{name}@{start}-{end}@{file}",'
        f'"{file}","{name}","{name}()",{start},{end}\n'
    )


LIZ = (
    _line(1, 1, 0, f"{P}/include/RunAction.hh", "B1::RunAction::Get", 5, 5)
    + _line(40, 12, 1, f"{P}/src/RunAction.cc", "B1::RunAction::EndOfRunAction", 10, 60)
    + _line(5, 3, 0, f"{P}/src/RunAction.cc", "B1::RunAction::RunAction", 70, 75)
    + _line(30, 4, 2, f"{P}/exampleB1.cc", "main", 1, 40)
)


def test_REQ_007_parse_lizard_csv():
    funcs = cx.parse_lizard_csv(LIZ + "\n")
    assert len(funcs) == 4
    f = funcs[1]
    assert (f.file, f.name, f.nloc, f.ccn, f.params, f.start, f.end) == (
        f"{P}/src/RunAction.cc",
        "B1::RunAction::EndOfRunAction",
        40,
        12,
        1,
        10,
        60,
    )


def test_REQ_007_class_of():
    funcs = cx.parse_lizard_csv(LIZ)
    assert [cx.class_of(f) for f in funcs] == ["RunAction", "RunAction", "RunAction", None]


def test_REQ_007_summarise_rows_and_over_guideline():
    funcs = cx.parse_lizard_csv(LIZ)
    files = [f"{P}/src/RunAction.cc", f"{P}/src/EventAction.cc", f"{P}/exampleB1.cc"]
    rows, over = cx.summarise(funcs, files, P)
    by = {(r[0], r[1]): r[2:] for r in rows}
    assert by[("file", "src/RunAction.cc")] == ["2", "7.50", "12", "45"]
    assert by[("file", "src/EventAction.cc")] == ["0", "0.00", "0", "0"]
    assert by[("file", "exampleB1.cc")] == ["1", "4.00", "4", "30"]
    assert by[("class", "RunAction")] == ["3", "5.33", "12", "46"]
    assert by[("class", "SteppingAction")] == ["0", "0.00", "0", "0"]
    assert len(rows) == 3 + len(cx.B1_CLASSES)
    assert [f.name for f in over] == ["B1::RunAction::EndOfRunAction"]


def test_REQ_007_guideline_sentence():
    assert cx.guideline_sentence(0) == "0 functions above the literature guideline of 10"
    assert cx.guideline_sentence(1) == "1 function above the literature guideline of 10"


def test_REQ_007_render_md_lists_over_guideline():
    funcs = cx.parse_lizard_csv(LIZ)
    rows, over = cx.summarise(funcs, [f"{P}/src/RunAction.cc"], P)
    md = cx.render_md(rows, over, len(funcs))
    assert "1 function above the literature guideline of 10" in md
    assert "B1::RunAction::EndOfRunAction" in md
    assert "Source: `05-StaticAnalysis/RawResults/cc_over_guideline.csv`" in md


def test_REQ_006_in_scope_files(tmp_path: Path):
    for rel in ["src/A.cc", "src/B.cc", "include/A.hh", "exampleB1.cc", "CMakeLists.txt", "x.mac"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("")
    names = [p.relative_to(tmp_path).as_posix() for p in cx.in_scope_files(tmp_path)]
    assert names == ["src/A.cc", "src/B.cc", "include/A.hh", "exampleB1.cc", "CMakeLists.txt"]
    cc = [p.relative_to(tmp_path).as_posix() for p in cx.in_scope_cc(tmp_path)]
    assert cc == ["src/A.cc", "src/B.cc", "exampleB1.cc"]
