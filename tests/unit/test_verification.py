"""Unit tests for sa.verification (REQ-015, REQ-016)."""

from __future__ import annotations

from sa import verification as v


def test_REQ_015_classify_macro_only_is_not_a_test():
    assert v.classify([], [], [], macro_ok=True) == (
        "example macro only",
        "Implemented but not verified",
    )
    assert v.classify([], ["a.cc:1: assert(x)"], [], macro_ok=True)[0] == "example macro only"
    assert v.classify([], [], [], macro_ok=False) == ("none", "Indeterminate")


def test_REQ_015_classify_registered_tests():
    reg = ["CMakeLists.txt:9: add_test(exampleB1 ...)"]
    assert v.classify(reg, ["x.cc:2: assert(y)"], [], True)[0] == "automated test with assertions"
    assert (
        v.classify(reg, [], ["x.cc:3: compare(ref)"], True)[0]
        == "regression comparison against reference output"
    )


def test_REQ_016_ev_range_by_closing_brace(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "A.cc").write_text("x\nvoid A::f()\n{\n  y;\n}\n\nvoid A::g()\n{\n}\n")
    ev = v.EV("EV-X", "t", "src/A.cc", (2, 9), r"^void A::f\(", "", r"^void A::g\(", ())
    assert v.ev_range(tmp_path, ev) == (2, 9)
    ev2 = v.EV("EV-Y", "t", "src/A.cc", (2, 4), r"^void A::f\(", r"y;", "", ())
    assert v.ev_range(tmp_path, ev2) == (2, 4)
