"""Acceptance tests for the findings-report slice (REQ-018, REQ-019, REQ-020)."""

from __future__ import annotations

import csv
import re
import shutil

from conftest import EV, ROOT, SA

FINDINGS = SA / "Findings.md"
HEADINGS = [
    "Purpose and linked questions",
    "Source revision and scope",
    "Tools, versions and settings",
    "Metric definitions",
    "Results",
    "Static findings",
    "Verification evidence found",
    "Interpretation",
    "Input to quality relationships",
    "Threats to validity",
    "Reproducibility",
]
TODO_LINE = "TODO (Person 3): write interpretation. AI must not draft this section."


def _sections(text: str) -> dict[int, str]:
    parts = re.split(r"^## (\d+)\. .*$", text, flags=re.MULTILINE)
    return {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}


def _md_table_after(text: str, header_start: str) -> list[list[str]]:
    lines = text.splitlines()
    i = next(n for n, ln in enumerate(lines) if ln.startswith(header_start))
    rows = []
    for ln in lines[i + 2 :]:
        if not ln.startswith("|"):
            break
        rows.append([c.strip() for c in ln.strip().strip("|").split(" | ")])
    return rows


def _csv(path):
    with path.open() as fh:
        return list(csv.reader(fh))


def _copy_project(tmp_path):
    """Minimal copy of the inputs findings.py reads, so regeneration tests don't touch EV/."""
    proj = tmp_path / "proj"
    for rel in [
        "05-StaticAnalysis/RawResults",
        "05-StaticAnalysis/CKMetrics",
    ]:
        shutil.copytree(ROOT / rel, proj / rel, ignore=shutil.ignore_patterns("*.png", "cccc.db"))
    (proj / "05-StaticAnalysis/ToolConfigurations").mkdir(parents=True)
    shutil.copy(SA / "ToolConfigurations/tools.md", proj / "05-StaticAnalysis/ToolConfigurations")
    (proj / "07-Evidence").mkdir()
    shutil.copy(EV / "RepositoryVersion.md", proj / "07-Evidence")
    return proj


# --- REQ-018 -------------------------------------------------------------------------------


def test_REQ_018_headings_in_order(pipeline):
    found = re.findall(r"^## (\d+)\. (.*)$", FINDINGS.read_text(), re.MULTILINE)
    assert [(int(n), t) for n, t in found] == list(enumerate(HEADINGS, 1))


def test_REQ_018_section5_tables_match_sources(pipeline):
    s5 = _sections(FINDINGS.read_text())[5]
    comp = _csv(SA / "RawResults/complexity_summary.csv")
    assert _md_table_after(s5, "| scope | name |") == comp[1:]
    assert "Source: `05-StaticAnalysis/RawResults/complexity_summary.csv`" in s5
    ck = _csv(SA / "CKMetrics/ck_metrics.csv")
    cols = [c for c in ck[0] if c != "tool_method"]
    expect = [[r[ck[0].index(c)] for c in cols] for r in ck[1:]]
    assert _md_table_after(s5, "| class | WMC |") == expect
    assert "Source: `05-StaticAnalysis/CKMetrics/ck_metrics.csv`" in s5
    img = re.search(r"!\[[^\]]*\]\(([^)]+class_deps\.png)\)", s5)
    assert img and (SA / img.group(1)).is_file()


def test_REQ_018_sections_8_9_are_prompts_only(pipeline):
    secs = _sections(FINDINGS.read_text())
    for n in (8, 9):
        body = secs[n].split("<!-- person3 -->")[0]
        lines = [ln for ln in body.splitlines() if ln.strip()]
        assert TODO_LINE in lines
        assert "Changing the scoring volume" in body
        assert "Adding a second scored quantity" in body
        assert "Changing how worker-thread results are merged" in body
        others = [
            ln
            for ln in lines
            if not ln.startswith("- ") and ln != TODO_LINE and not ln.startswith("Maintenance")
        ]
        assert others == [], others
        assert "<!-- person3 -->" in secs[n]


def test_REQ_018_threats_and_reproducibility(pipeline):
    secs = _sections(FINDINGS.read_text())
    threats = [ln for ln in secs[10].splitlines() if ln.startswith("- ")]
    assert len(threats) >= 7
    for key in (
        "Small sample",
        "Tool differences",
        "Missing Geant4 headers",
        "DIT and CBO",
        "teaching example",
        "Static analysis cannot",
    ):
        assert any(key in t for t in threats), key
    assert any("parse diagnostics" in t for t in threats)
    assert "bash 05-StaticAnalysis/ToolConfigurations/run_all.sh" in secs[11]
    for mod in ("sa.complexity", "ck_metrics.py", "sa.deps", "sa.cppcheck", "sa.verification"):
        assert mod in secs[11], mod


def test_REQ_018_person3_text_survives_regeneration(tmp_path):
    from sa import findings

    proj = _copy_project(tmp_path)
    findings.write_findings(proj)
    path = proj / "05-StaticAnalysis/Findings.md"
    text = path.read_text()
    text = text.replace(
        "<!-- person3 -->\n\n## 9.", "<!-- person3 -->\nMy own interpretation.\n\n## 9."
    )
    text = text.replace(
        "<!-- person3 -->\n\n## 10.", "<!-- person3 -->\nQuality links text.\n\n## 10."
    )
    path.write_text(text)
    findings.write_findings(proj)
    secs = _sections(path.read_text())
    assert "My own interpretation." in secs[8].split("<!-- person3 -->")[1]
    assert "Quality links text." in secs[9].split("<!-- person3 -->")[1]


# --- REQ-019 -------------------------------------------------------------------------------


def test_REQ_019_ev07_stub_fields(pipeline):
    text = (EV / "EvidenceRegister_EV07.md").read_text()
    for field in (
        "Claim ID",
        "Linked requirement / question",
        "Source locator",
        "Method",
        "Revision / date",
    ):
        m = re.search(rf"^\| {re.escape(field)} \| (.+) \|$", text, re.MULTILINE)
        assert m and "TODO" not in m.group(1), field
    assert "IQ-03" in text and "R-Q-02" in text and "C4" in text
    assert "05-StaticAnalysis/CKMetrics/ck_metrics.csv" in text
    assert "CKMetrics/working/" in text
    for field in ("Evidence level", "Reasoning", "Limitations"):
        assert re.search(rf"^\| {field} \| .+ \|$", text, re.MULTILINE), field
    for level in ("E0", "E1", "E2", "E3", "E4"):
        assert f"| {level} |" in text


def test_REQ_019_person3_fields_todo_and_kept(tmp_path):
    from sa import findings

    proj = _copy_project(tmp_path)
    findings.write_ev07(proj)
    path = proj / "07-Evidence/EvidenceRegister_EV07.md"
    text = path.read_text()
    assert text.count("| TODO (Person 3) |") == 3
    path.write_text(text.replace("| Evidence level | TODO (Person 3) |", "| Evidence level | E2 |"))
    findings.write_ev07(proj)
    assert "| Evidence level | E2 |" in path.read_text()


# --- REQ-020 -------------------------------------------------------------------------------


def test_REQ_020_ai_usage_lists_artefacts(pipeline):
    text = (EV / "AIUsage.md").read_text()
    assert "AI output is support, not verification evidence." in text
    for item in ("run_all.sh", "cppcheck_classified.csv", "scoring_chain.md", "Findings.md"):
        assert item in text, item
    assert "Needs Person 3 review" in text


def test_REQ_020_existing_text_kept_and_dated_section_appended(tmp_path):
    from datetime import date

    from sa import findings

    proj = _copy_project(tmp_path)
    path = proj / "07-Evidence/AIUsage.md"
    path.write_text("# AI usage declaration\n\nOlder text written by Person 3.\n")
    findings.write_ai_usage(proj)
    findings.write_ai_usage(proj)  # same day: one section, not two
    text = path.read_text()
    assert "Older text written by Person 3." in text
    assert text.count(f"## {date.today().isoformat()}: delivery pipeline run") == 1
