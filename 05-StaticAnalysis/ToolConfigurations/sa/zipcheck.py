"""Verify the team's geant4-v11.5.0.zip against the pinned values (REQ-003).

Prints the ZIP's SHA-256 and comment with MATCH/MISMATCH against the pinned values, compares
the ZIP's examples/basic/B1/ with the snapshot's file by file, and rewrites the ZIP block of
07-Evidence/RepositoryVersion.md with the results and the date.

Exit status: 0 all match; 1 any mismatch or B1 difference; 2 ZIP not found or unreadable.
Usage: python -m sa.zipcheck <zip> [--root DIR] [--snapshot DIR] [--repo-version-file FILE]
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import re
import sys
import zipfile
from pathlib import Path

from sa.revision import (
    OUT_REL,
    PINNED_COMMIT,
    PINNED_ZIP_SHA256,
    SNAPSHOT_REL,
    replace_zip_block,
)

B1_REL = "examples/basic/B1/"
B1_RE = re.compile(r"^(?:[^/]+/)?examples/basic/B1/(.+)$")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def zip_b1_files(zf: zipfile.ZipFile) -> dict[str, bytes]:
    """Map B1-relative path -> bytes for files under (optional top dir/)examples/basic/B1/."""
    out: dict[str, bytes] = {}
    for info in zf.infolist():
        if info.is_dir():
            continue
        m = B1_RE.match(info.filename)
        if m:
            out[m.group(1)] = zf.read(info)
    return out


def snapshot_b1_files(b1: Path) -> dict[str, bytes]:
    return {p.relative_to(b1).as_posix(): p.read_bytes() for p in b1.rglob("*") if p.is_file()}


def diff_b1(zip_files: dict[str, bytes], snap_files: dict[str, bytes]) -> list[str]:
    lines = []
    for name in sorted(set(zip_files) | set(snap_files)):
        if name not in snap_files:
            lines.append(f"only in ZIP: {B1_REL}{name}")
        elif name not in zip_files:
            lines.append(f"only in snapshot: {B1_REL}{name}")
        elif zip_files[name] != snap_files[name]:
            lines.append(f"differs: {B1_REL}{name}")
    return lines


def verdict(actual: str, expected: str) -> str:
    return (
        f"MATCH (expected {expected})" if actual == expected else f"MISMATCH (expected {expected})"
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("zip", help="path to geant4-v11.5.0.zip")
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="project root")
    ap.add_argument("--snapshot", type=Path, help="snapshot folder (default snapshot/...)")
    ap.add_argument("--repo-version-file", type=Path, help="RepositoryVersion.md to update")
    args = ap.parse_args(argv)

    zpath = Path(args.zip)
    if not zpath.is_file():
        print(f"ZIP not found: {args.zip}")
        return 2
    snapshot = args.snapshot or args.root / SNAPSHOT_REL
    rv_file = args.repo_version_file or args.root / OUT_REL

    digest = sha256_file(zpath)
    try:
        with zipfile.ZipFile(zpath) as zf:
            comment = zf.comment.decode("utf-8", errors="replace").strip()
            zip_b1 = zip_b1_files(zf)
    except zipfile.BadZipFile as exc:
        print(f"ZIP unreadable: {args.zip} ({exc})")
        return 2

    sha_line = f"ZIP SHA-256 check: {verdict(digest, PINNED_ZIP_SHA256)}"
    comment_line = f"ZIP comment check: {verdict(comment, PINNED_COMMIT)}"
    b1 = snapshot / B1_REL
    if not zip_b1:
        diffs = [f"no {B1_REL} found in ZIP"]
    elif not b1.is_dir():
        diffs = [f"snapshot B1 folder missing: {b1}"]
    else:
        diffs = diff_b1(zip_b1, snapshot_b1_files(b1))
    b1_line = (
        f"B1 comparison with snapshot: IDENTICAL ({len(zip_b1)} files)"
        if not diffs
        else f"B1 comparison with snapshot: DIFFERENT ({len(diffs)} files)"
    )

    report = [
        f"ZIP file: {zpath}",
        f"ZIP SHA-256: {digest}",
        sha_line,
        f"ZIP comment: {comment or '(empty)'}",
        comment_line,
        b1_line,
        *[f"  {d}" for d in diffs],
    ]
    print("\n".join(report))

    today = dt.date.today().isoformat()
    body = [f"- ZIP checked on {today} with `verify_zip.sh {zpath.name}`"]
    body += [f"- {line}" for line in report if not line.startswith("  ")]
    body += [f"  - {d}" for d in diffs]
    text = rv_file.read_text() if rv_file.is_file() else "# Repository version\n"
    rv_file.parent.mkdir(parents=True, exist_ok=True)
    rv_file.write_text(replace_zip_block(text, "\n".join(body) + "\n"))
    print(f"updated {rv_file}")

    ok = digest == PINNED_ZIP_SHA256 and comment == PINNED_COMMIT and not diffs
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
