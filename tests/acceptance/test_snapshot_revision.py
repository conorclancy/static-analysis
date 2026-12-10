"""Acceptance tests for the snapshot-revision slice (REQ-001, REQ-002, REQ-003)."""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

from conftest import B1, EV, ROOT, SA, SNAPSHOT

PINNED_COMMIT = "fa6599bdfb5e87df16513f09129c692d1805bf13"
PINNED_SHA = "42b7b1417b914033c4f8d2d0ba7c86066f1855207cb2db6b5a670920aa93c52c"
TC = SA / "ToolConfigurations"
RV = EV / "RepositoryVersion.md"
METRIC_STEPS = ["tools", "inventory", "complexity", "cccc", "ck", "includes", "graphs"]


def _find(*args: str) -> list[str]:
    """Run find(1) over snapshot/ (much faster than Python stat calls on /mnt/c)."""
    out = subprocess.run(
        ["find", str(ROOT / "snapshot"), *args], capture_output=True, text=True, check=True
    ).stdout
    return sorted(out.splitlines())


def _tree_state() -> list[str]:
    """Path, size, mtime and mode of every entry under snapshot/."""
    return _find("-printf", "%P %s %T@ %m\\n")


# --- REQ-001 -------------------------------------------------------------------------------


def test_REQ_001_b1_files_present(pipeline):
    for name in [
        "exampleB1.cc",
        "CMakeLists.txt",
        "exampleB1.in",
        "run1.mac",
        "run2.mac",
        "exampleB1.out",
    ]:
        assert (B1 / name).is_file(), name
    assert len(list((B1 / "src").glob("*.cc"))) == 6
    assert len(list((B1 / "include").glob("*.hh"))) == 6


def test_REQ_001_headers_cmake_and_tests(pipeline):
    headers = list((SNAPSHOT / "source").glob("**/include/*.hh"))
    assert len(headers) > 1000
    assert (SNAPSHOT / "source/global/management/include/G4Version.hh").is_file()
    assert (SNAPSHOT / "source/run/include/G4UserRunAction.hh").is_file()
    cmake = list((SNAPSHOT / "examples").glob("**/CMakeLists.txt"))
    assert len(cmake) > 50
    assert (SNAPSHOT / "examples/CMakeLists.txt").is_file()
    tests_dir = SNAPSHOT / "tests"
    text = RV.read_text()
    if tests_dir.exists():
        assert any(tests_dir.rglob("*"))
        assert "Snapshot top-level tests/ | present" in text
    else:
        assert "Snapshot top-level tests/ | not present" in text


def test_REQ_001_snapshot_read_only(pipeline):
    assert _find("-type", "f", "-perm", "-u+w") == []
    assert len(_find("-type", "f")) > 1000


def test_REQ_001_second_fetch_no_download_no_change(pipeline, tmp_path):
    before = _tree_state()
    # A git that always fails proves the second fetch never touches the network.
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    (fake_bin / "git").write_text("#!/bin/sh\necho 'git must not be called' >&2\nexit 99\n")
    (fake_bin / "git").chmod(0o755)
    env = {**os.environ, "PATH": f"{fake_bin}:{os.environ['PATH']}"}
    proc = subprocess.run(
        ["bash", str(TC / "fetch_snapshot.sh")],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "not re-downloading" in proc.stdout
    assert _tree_state() == before


# --- REQ-002 -------------------------------------------------------------------------------


def test_REQ_002_repository_version_contents(pipeline):
    text = RV.read_text()
    assert "v11.5.0" in text
    assert re.search(rf"Resolved commit[^|]*\| {PINNED_COMMIT} \|", text)
    assert "git ls-remote https://github.com/Geant4/geant4 refs/tags/v11.5.0" in text
    assert f"{PINNED_COMMIT}\trefs/tags/v11.5.0^{{}}" in text
    assert re.search(r"G4VERSION_NUMBER\) \| 1150 \|", text)
    assert re.search(r"\d{4}-\d{2}-\d{2}", text)
    assert "Commit check: MATCH" in text
    assert "ZIP SHA-256 check: NOT DONE (team ZIP not supplied)" in text


def test_REQ_002_g4version_matches_snapshot(pipeline):
    hh = (SNAPSHOT / "source/global/management/include/G4Version.hh").read_text()
    assert re.search(r"#\s*define\s+G4VERSION_NUMBER\s+1150\b", hh)


def _isolated_project(tmp_path: Path) -> Path:
    """Copy the scripts into a scratch project sharing the real venv and snapshot."""
    proj = tmp_path / "proj"
    shutil.copytree(
        TC,
        proj / "05-StaticAnalysis/ToolConfigurations",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    (proj / "05-StaticAnalysis/.venv").symlink_to(SA / ".venv")
    (proj / "snapshot").symlink_to(ROOT / "snapshot")
    return proj


def test_REQ_002_mismatch_stops_before_metrics(pipeline, tmp_path):
    proj = _isolated_project(tmp_path)
    fake = "0" * 40
    env = {**os.environ, "SA_PINNED_COMMIT": fake}
    proc = subprocess.run(
        ["bash", str(proj / "05-StaticAnalysis/ToolConfigurations/run_all.sh")],
        cwd=proj,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=600,
    )
    assert proc.returncode != 0
    assert "[FAIL] revision" in proc.stdout
    for step in METRIC_STEPS:
        assert f"] {step}" not in proc.stdout, proc.stdout
    text = (proj / "07-Evidence/RepositoryVersion.md").read_text()
    line = next(ln for ln in text.splitlines() if ln.startswith("Commit check:"))
    assert "MISMATCH" in line and fake in line and PINNED_COMMIT in line
    raw = proj / "05-StaticAnalysis/RawResults"
    assert sorted(p.name for p in raw.iterdir()) == ["run_log.txt"]


# --- REQ-003 -------------------------------------------------------------------------------


def _make_zip(path: Path, comment: str, modify: str | None = None, extra: str | None = None):
    with zipfile.ZipFile(path, "w") as zf:
        for p in sorted(B1.rglob("*")):
            if p.is_file():
                rel = p.relative_to(B1).as_posix()
                data = p.read_bytes()
                if rel == modify:
                    data += b"// changed\n"
                zf.writestr(f"geant4-11.5.0/examples/basic/B1/{rel}", data)
        zf.writestr("geant4-11.5.0/CMakeLists.txt", b"project(Geant4)\n")
        if extra:
            zf.writestr(f"geant4-11.5.0/examples/basic/B1/{extra}", b"x\n")
        zf.comment = comment.encode()


def _verify(zip_path, rv_copy: Path):
    return subprocess.run(
        ["bash", str(TC / "verify_zip.sh"), str(zip_path), "--repo-version-file", str(rv_copy)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_REQ_003_verify_zip_reports_and_updates(pipeline, tmp_path):
    z = tmp_path / "geant4-v11.5.0.zip"
    _make_zip(z, PINNED_COMMIT)
    rv = tmp_path / "RepositoryVersion.md"
    shutil.copy(RV, rv)
    proc = _verify(z, rv)
    out = proc.stdout
    digest = hashlib.sha256(z.read_bytes()).hexdigest()
    assert f"ZIP SHA-256: {digest}" in out
    assert f"ZIP SHA-256 check: MISMATCH (expected {PINNED_SHA})" in out
    assert f"ZIP comment: {PINNED_COMMIT}" in out
    assert "ZIP comment check: MATCH" in out
    assert "B1 comparison with snapshot: IDENTICAL" in out
    assert proc.returncode != 0  # SHA-256 does not match the pinned value
    text = rv.read_text()
    assert "NOT DONE" not in text
    assert f"ZIP SHA-256: {digest}" in text and "ZIP comment check: MATCH" in text
    assert re.search(r"ZIP checked on \d{4}-\d{2}-\d{2}", text)
    assert "Commit check: MATCH" in text  # rest of the file kept
    assert "ZIP SHA-256 check: NOT DONE" in RV.read_text()  # real file untouched


def test_REQ_003_verify_zip_lists_b1_differences(pipeline, tmp_path):
    z = tmp_path / "team.zip"
    _make_zip(z, "deadbeef", modify="src/RunAction.cc", extra="src/Extra.cc")
    rv = tmp_path / "RepositoryVersion.md"
    shutil.copy(RV, rv)
    proc = _verify(z, rv)
    assert proc.returncode != 0
    assert "ZIP comment check: MISMATCH" in proc.stdout
    assert "differs: examples/basic/B1/src/RunAction.cc" in proc.stdout
    assert "only in ZIP: examples/basic/B1/src/Extra.cc" in proc.stdout
    assert "differs: examples/basic/B1/src/RunAction.cc" in rv.read_text()


def test_REQ_003_verify_zip_missing_path(tmp_path):
    missing = tmp_path / "nope.zip"
    proc = subprocess.run(
        ["bash", str(TC / "verify_zip.sh"), str(missing)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert f"ZIP not found: {missing}" in proc.stdout


def test_REQ_003_verify_zip_usage_without_args():
    proc = subprocess.run(
        ["bash", str(TC / "verify_zip.sh")], cwd=ROOT, capture_output=True, text=True, check=False
    )
    assert proc.returncode != 0 and "Usage" in proc.stderr
