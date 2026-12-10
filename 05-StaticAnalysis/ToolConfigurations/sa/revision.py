"""Record and check the Geant4 repository revision (REQ-002).

Writes 07-Evidence/RepositoryVersion.md from:
  * `git ls-remote <url> refs/tags/<tag> refs/tags/<tag>^{}` (live; falls back to the output
    recorded by fetch_snapshot.sh when the network is unavailable),
  * snapshot/geant4-<tag>.fetch_info (checked-out commit, fetch date),
  * G4VERSION_NUMBER from the snapshot's G4Version.hh.

The resolved commit is the peeled tag (`<tag>^{}`), because v11.5.0 is an annotated tag.
Exit status 1 (after writing the file) when the resolved or checked-out commit differs from
the pinned commit, so run_all.sh stops before any metric step.

Usage: python -m sa.revision [--root DIR] [--out FILE] [--pinned SHA]
Environment: SA_PINNED_COMMIT overrides the pinned commit (used by tests to force a mismatch).
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
from pathlib import Path

URL = "https://github.com/Geant4/geant4"
TAG = "v11.5.0"
PINNED_COMMIT = "fa6599bdfb5e87df16513f09129c692d1805bf13"
PINNED_ZIP_SHA256 = "42b7b1417b914033c4f8d2d0ba7c86066f1855207cb2db6b5a670920aa93c52c"
EXPECTED_G4VERSION = 1150

SNAPSHOT_REL = Path("snapshot") / f"geant4-{TAG}"
FETCH_INFO_REL = Path("snapshot") / f"geant4-{TAG}.fetch_info"
G4VERSION_REL = Path("source/global/management/include/G4Version.hh")
OUT_REL = Path("07-Evidence") / "RepositoryVersion.md"

ZIP_BEGIN = "<!-- zip-check:begin -->"
ZIP_END = "<!-- zip-check:end -->"
ZIP_NOT_DONE = (
    "- ZIP SHA-256 check: NOT DONE (team ZIP not supplied)\n"
    "- ZIP comment check: NOT DONE (team ZIP not supplied)\n"
    "- To check later: `bash 05-StaticAnalysis/ToolConfigurations/verify_zip.sh "
    "<path/to/geant4-v11.5.0.zip>`\n"
)


def ls_remote_command(url: str = URL, tag: str = TAG) -> list[str]:
    return ["git", "ls-remote", url, f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"]


def parse_ls_remote(text: str, tag: str = TAG) -> tuple[str | None, str | None]:
    """Return (tag_ref_sha, resolved_commit). resolved = peeled `^{}` sha if present."""
    direct = peeled = None
    for line in text.splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        sha, ref = parts
        if ref == f"refs/tags/{tag}":
            direct = sha
        elif ref == f"refs/tags/{tag}^{{}}":
            peeled = sha
    return direct, peeled or direct


def read_g4version(snapshot: Path) -> int | None:
    path = snapshot / G4VERSION_REL
    if not path.is_file():
        return None
    m = re.search(r"#\s*define\s+G4VERSION_NUMBER\s+(\d+)", path.read_text(errors="replace"))
    return int(m.group(1)) if m else None


def read_fetch_info(path: Path) -> dict[str, str]:
    """Parse `key: value` lines; the indented ls_remote_output block is joined by newlines."""
    info: dict[str, str] = {}
    if not path.is_file():
        return info
    key = None
    for line in path.read_text().splitlines():
        if line.startswith("#"):
            continue
        if line.startswith("  ") and key:
            info[key] = (info.get(key, "") + "\n" + line.strip()).strip()
            continue
        k, sep, v = line.partition(":")
        if sep:
            key = k.strip()
            info[key] = v.strip()
    return info


def run_ls_remote(cmd: list[str], timeout: int = 60) -> str | None:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0 or not proc.stdout.strip():
        return None
    return proc.stdout.strip()


def extract_zip_block(text: str) -> str | None:
    """Return the body between the zip-check markers, or None if absent."""
    i, j = text.find(ZIP_BEGIN), text.find(ZIP_END)
    if i == -1 or j == -1 or j < i:
        return None
    return text[i + len(ZIP_BEGIN) : j].strip("\n") + "\n"


def replace_zip_block(text: str, body: str) -> str:
    """Replace (or append) the zip-check block in a RepositoryVersion.md text."""
    block = f"{ZIP_BEGIN}\n{body.rstrip()}\n{ZIP_END}"
    i, j = text.find(ZIP_BEGIN), text.find(ZIP_END)
    if i != -1 and j > i:
        return text[:i] + block + text[j + len(ZIP_END) :]
    sep = "" if text.endswith("\n") or not text else "\n"
    return f"{text}{sep}\n## Team ZIP check\n\n{block}\n"


def commit_check(resolved: str | None, checkout: str | None, pinned: str) -> tuple[bool, str]:
    problems = []
    if resolved != pinned:
        problems.append(f"tag {TAG} resolves to {resolved or 'UNKNOWN'}")
    if checkout and checkout != pinned:
        problems.append(f"snapshot checkout is {checkout}")
    if not problems:
        return True, "Commit check: MATCH"
    return False, f"Commit check: MISMATCH ({'; '.join(problems)}; pinned commit is {pinned})"


def render(
    *,
    cmd: list[str],
    ls_output: str,
    ls_source: str,
    tag_sha: str | None,
    resolved: str | None,
    pinned: str,
    info: dict[str, str],
    g4version: int | None,
    check_line: str,
    zip_body: str,
    tests_present: bool,
    today: str,
) -> str:
    g4v = str(g4version) if g4version is not None else "NOT FOUND"
    if g4version is not None and g4version != EXPECTED_G4VERSION:
        g4v += f" (expected {EXPECTED_G4VERSION})"
    tests = "present" if tests_present else "not present at this tag (sparse pattern /tests/)"
    rows = [
        ("Repository", URL),
        ("Tag", TAG),
        ("Tag object (refs/tags/" + TAG + ")", tag_sha or "UNKNOWN"),
        ("Resolved commit (" + TAG + "^{})", resolved or "UNKNOWN"),
        ("Pinned commit (action plan)", pinned),
        ("Snapshot checkout commit", info.get("checkout_commit", "UNKNOWN")),
        ("Geant4 version number (G4VERSION_NUMBER)", g4v),
        ("Snapshot folder", f"`{SNAPSHOT_REL.as_posix()}/` (read-only, sparse)"),
        ("Snapshot top-level tests/", tests),
        ("Snapshot fetched (UTC)", info.get("date", "UNKNOWN")),
        ("Date of this check", today),
    ]
    table = "\n".join(f"| {k} | {v} |" for k, v in rows)
    fence = "```"
    return f"""# Repository version

Generated by `05-StaticAnalysis/ToolConfigurations/run_all.sh` (step `revision`,
`python -m sa.revision`) at revision {resolved or "UNKNOWN"} on {today}.

| Property | Value |
|---|---|
{table}

Source: `{FETCH_INFO_REL.as_posix()}`, `{(SNAPSHOT_REL / G4VERSION_REL).as_posix()}`

## Snapshot fetch

Clone command (sparse patterns: `{info.get("sparse_patterns", "UNKNOWN")}`):

{fence}
{info.get("clone_command", "UNKNOWN")}
{fence}

## Upstream check

Command:

{fence}
{" ".join(cmd)}
{fence}

Output ({ls_source}):

{fence}
{ls_output}
{fence}

{check_line}

## Team ZIP check

{ZIP_BEGIN}
{zip_body.rstrip()}
{ZIP_END}
"""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="project root")
    ap.add_argument("--out", type=Path, help="output file (default 07-Evidence/...)")
    ap.add_argument(
        "--pinned",
        default=os.environ.get("SA_PINNED_COMMIT") or PINNED_COMMIT,
        help="pinned commit to compare against",
    )
    args = ap.parse_args(argv)

    root: Path = args.root
    out: Path = args.out or root / OUT_REL
    snapshot = root / SNAPSHOT_REL
    info = read_fetch_info(root / FETCH_INFO_REL)
    if not snapshot.is_dir() or not info:
        print(
            f"revision: snapshot or fetch_info missing under {root / 'snapshot'}", file=sys.stderr
        )
        return 1

    cmd = ls_remote_command()
    live = run_ls_remote(cmd)
    if live is not None:
        ls_output, ls_source = live, "live, " + dt.date.today().isoformat()
    else:
        ls_output = info.get("ls_remote_output", "")
        ls_source = f"network unavailable; recorded at fetch time {info.get('date', '?')}"
    tag_sha, resolved = parse_ls_remote(ls_output)
    g4version = read_g4version(snapshot)
    ok, check_line = commit_check(resolved, info.get("checkout_commit"), args.pinned)

    zip_body = ZIP_NOT_DONE
    if out.is_file():
        zip_body = extract_zip_block(out.read_text()) or ZIP_NOT_DONE

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        render(
            cmd=cmd,
            ls_output=ls_output or "(no output)",
            ls_source=ls_source,
            tag_sha=tag_sha,
            resolved=resolved,
            pinned=args.pinned,
            info=info,
            g4version=g4version,
            check_line=check_line,
            zip_body=zip_body,
            tests_present=(snapshot / "tests").is_dir(),
            today=dt.date.today().isoformat(),
        )
    )
    print(check_line)
    print(f"G4VERSION_NUMBER: {g4version}")
    print(f"wrote {out}")
    if not ok:
        print("revision: commit mismatch; stopping before any metric step", file=sys.stderr)
        return 1
    if g4version != EXPECTED_G4VERSION:
        print(f"revision: G4VERSION_NUMBER {g4version} != {EXPECTED_G4VERSION}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
