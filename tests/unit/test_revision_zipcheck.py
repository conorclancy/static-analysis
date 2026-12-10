"""Unit tests for sa.revision (REQ-002) and sa.zipcheck (REQ-003)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest
from sa import revision, zipcheck

PINNED = revision.PINNED_COMMIT
LS_ANNOTATED = (
    "e1d274468c9ff524d47dc22cf0b9dd7280be17ae\trefs/tags/v11.5.0\n"
    f"{PINNED}\trefs/tags/v11.5.0^{{}}\n"
)


@pytest.fixture
def fake_root(tmp_path: Path) -> Path:
    snap = tmp_path / revision.SNAPSHOT_REL
    hh = snap / revision.G4VERSION_REL
    hh.parent.mkdir(parents=True)
    hh.write_text("#ifndef G4VERSION_NUMBER\n#  define G4VERSION_NUMBER 1150\n#endif\n")
    b1 = snap / "examples/basic/B1/src"
    b1.mkdir(parents=True)
    (b1 / "RunAction.cc").write_text("int a;\n")
    info = tmp_path / revision.FETCH_INFO_REL
    info.write_text(
        "# provenance\n"
        f"checkout_commit: {PINNED}\n"
        "date: 2026-12-09T20:57:17Z\n"
        "clone_command: git clone x\n"
        "ls_remote_output:\n" + "".join(f"  {ln}\n" for ln in LS_ANNOTATED.splitlines())
    )
    return tmp_path


def test_REQ_002_unit_parse_ls_remote_prefers_peeled():
    assert revision.parse_ls_remote(LS_ANNOTATED) == (
        "e1d274468c9ff524d47dc22cf0b9dd7280be17ae",
        PINNED,
    )
    assert revision.parse_ls_remote(f"{PINNED}\trefs/tags/v11.5.0\n") == (PINNED, PINNED)
    assert revision.parse_ls_remote("") == (None, None)


def test_REQ_002_unit_commit_check():
    assert revision.commit_check(PINNED, PINNED, PINNED) == (True, "Commit check: MATCH")
    ok, line = revision.commit_check("a" * 40, PINNED, PINNED)
    assert not ok and "MISMATCH" in line and "a" * 40 in line and PINNED in line


def test_REQ_002_unit_offline_fallback_and_zip_block_kept(fake_root, monkeypatch):
    monkeypatch.setattr(revision, "run_ls_remote", lambda cmd, timeout=60: None)
    out = fake_root / revision.OUT_REL
    assert revision.main(["--root", str(fake_root)]) == 0
    text = out.read_text()
    assert "recorded at fetch time 2026-12-09T20:57:17Z" in text
    assert f"{PINNED}\trefs/tags/v11.5.0^{{}}" in text
    assert "Commit check: MATCH" in text and "| 1150 |" in text
    assert "ZIP SHA-256 check: NOT DONE (team ZIP not supplied)" in text
    # A previous verify_zip result survives regeneration.
    out.write_text(revision.replace_zip_block(text, "- ZIP SHA-256 check: MATCH\n"))
    assert revision.main(["--root", str(fake_root)]) == 0
    text = out.read_text()
    assert "- ZIP SHA-256 check: MATCH" in text and "NOT DONE" not in text


def test_REQ_002_unit_mismatch_exit_code(fake_root, monkeypatch):
    monkeypatch.setattr(revision, "run_ls_remote", lambda cmd, timeout=60: None)
    assert revision.main(["--root", str(fake_root), "--pinned", "b" * 40]) == 1
    assert "Commit check: MISMATCH" in (fake_root / revision.OUT_REL).read_text()


def test_REQ_003_unit_replace_zip_block_appends_when_missing():
    text = revision.replace_zip_block("# Repository version\n", "- x\n")
    assert revision.extract_zip_block(text) == "- x\n"


def test_REQ_003_unit_all_match_exits_zero(fake_root, tmp_path, monkeypatch):
    z = tmp_path / "g.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr("geant4-11.5.0/examples/basic/B1/src/RunAction.cc", b"int a;\n")
        zf.comment = PINNED.encode()
    monkeypatch.setattr(zipcheck, "PINNED_ZIP_SHA256", zipcheck.sha256_file(z))
    rv = tmp_path / "rv.md"
    assert zipcheck.main([str(z), "--root", str(fake_root), "--repo-version-file", str(rv)]) == 0
    text = rv.read_text()
    assert "ZIP SHA-256 check: MATCH" in text and "IDENTICAL (1 files)" in text


def test_REQ_003_unit_diff_b1():
    diffs = zipcheck.diff_b1({"a": b"1", "b": b"2"}, {"a": b"1", "b": b"3", "c": b""})
    assert diffs == ["differs: examples/basic/B1/b", "only in snapshot: examples/basic/B1/c"]
