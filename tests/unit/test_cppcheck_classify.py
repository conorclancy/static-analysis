"""Unit tests for sa.cppcheck (REQ-014)."""

from __future__ import annotations

from sa import cppcheck

B1 = "snapshot/geant4-v11.5.0/examples/basic/B1"
SAMPLE = f"""\
{B1}/exampleB1.cc:0:0: information: Limiting analysis of branches. [normalCheckLevelMaxBranches]
{B1}/src/RunAction.cc:82:17: style: The function 'EndOfRunAction' is never used. [unusedFunction]
<flat copy>/G4Types.hh:1:1: warning: something in Geant4 [uninitMemberVar]
{B1}/src/X.cc:5:3: error: Null pointer dereference: p [nullPointer]
nofile:0:0: information: Active checkers: 183/975 [checkersReport]
"""


def test_REQ_014_parse_and_filter_findings():
    diags = cppcheck.parse(SAMPLE)
    assert len(diags) == 5
    found = cppcheck.findings(diags, B1)
    assert [(d.file.rsplit("/", 1)[1], d.id) for d in found] == [
        ("RunAction.cc", "unusedFunction"),
        ("X.cc", "nullPointer"),
    ]


def test_REQ_014_rules_by_id_and_file():
    def cls(path: str, cid: str) -> str:
        return cppcheck.classify(cppcheck.Diagnostic(path, 1, "warning", "m", cid)).classification

    assert cls(f"{B1}/src/RunAction.cc", "unusedFunction") == "false-positive"
    assert cls(f"{B1}/src/RunAction.cc", "missingInclude") == "false-positive"
    assert cls(f"{B1}/src/PrimaryGeneratorAction.cc", "noCopyConstructor") == "genuine"
    assert cls(f"{B1}/src/Other.cc", "noCopyConstructor") == "genuine"  # default rule
    assert cls(f"{B1}/src/X.cc", "constVariablePointer") == "style"
    assert cls(f"{B1}/src/X.cc", "someNewCheck") == "genuine"
