"""Check required analysis tools and record their versions in tools.md (REQ-005).

Usage: python -m sa.tools --root <project root> [--out FILE]

System tools (cppcheck, cccc, cloc, graphviz dot) are installed once by the user with apt;
this module only checks they are on PATH and never calls sudo. lizard and libclang come from
the pinned venv (requirements.txt). If anything is missing it prints which tool and the
install command, and exits 1 before any analysis step runs.

Each tool's option set lives in `ToolConfigurations/<tool>.options` (one option per line,
`#` comments); later steps read it with `read_options()` so the command recorded here is the
command that runs.
"""

from __future__ import annotations

import argparse
import importlib.metadata
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from sa.revision import PINNED_COMMIT, TAG

APT_HINT = "sudo apt install cppcheck cccc cloc graphviz"
TC_REL = Path("05-StaticAnalysis") / "ToolConfigurations"
OUT_REL = TC_REL / "tools.md"
VENV_BIN = "05-StaticAnalysis/.venv/bin"
B1_REL = f"snapshot/geant4-{TAG}/examples/basic/B1"
RAW = "05-StaticAnalysis/RawResults"
REQS = f"{TC_REL.as_posix()}/requirements.txt"


@dataclass(frozen=True)
class Tool:
    name: str  # name shown in tools.md
    executable: str  # program looked up on PATH ("" for python libraries)
    apt_package: str  # "" if it comes from the venv
    options_file: str  # file in ToolConfigurations/ holding the option set ("" if none)
    command: str  # command template; {opts} is replaced by the joined options
    extra_config: tuple[str, ...] = ()  # other config files (paths from the project root)


TOOLS: list[Tool] = [
    Tool(
        "lizard",
        "lizard",
        "",
        "lizard.options",
        f"{VENV_BIN}/lizard {{opts}} {B1_REL} > {RAW}/lizard_functions.csv",
        (REQS,),
    ),
    Tool(
        "cloc",
        "cloc",
        "cloc",
        "cloc.options",
        f"cloc {{opts}} {B1_REL} > {RAW}/cloc.csv; inventory.txt uses the same options "
        f"without --csv on the 14 in-scope files",
    ),
    Tool(
        "cccc",
        "cccc",
        "cccc",
        "cccc.options",
        f"cccc {{opts}} --outdir={RAW}/cccc {B1_REL}/exampleB1.cc {B1_REL}/src/*.cc "
        f"{B1_REL}/include/*.hh",
    ),
    Tool(
        "cppcheck",
        "cppcheck",
        "cppcheck",
        "cppcheck.options",
        f"cppcheck {{opts}} -I {B1_REL}/include -I <flat copy of snapshot source/**/include> "
        f"--config-exclude=<copy> --suppress=*:<copy>/* {B1_REL} 2> {RAW}/cppcheck.txt "
        f"(run by python -m sa.cppcheck; classified in {RAW}/cppcheck_classified.csv)",
    ),
    Tool(
        "graphviz dot",
        "dot",
        "graphviz",
        "dot.options",
        f"dot {{opts}} {RAW}/dependencies/<graph>.dot -o {RAW}/dependencies/<graph>.png "
        f"(<graph> = file_deps, class_deps; run by python -m sa.deps graphs)",
    ),
    Tool(
        "libclang",
        "",
        "",
        "libclang.options",
        f"{VENV_BIN}/python {TC_REL.as_posix()}/ck_metrics.py --root . "
        f"(clang.cindex.Index.parse with args: {{opts}} -I {B1_REL}/include "
        f"-I <header map of snapshot/geant4-{TAG}/source/**/include> -I <generated config> "
        f"-isystem <gcc builtin include>; see {RAW}/ck_parse_diagnostics.txt)",
        (REQS,),
    ),
    Tool(
        "python",
        "",
        "",
        "",
        f"{VENV_BIN}/python -m sa.<module> --root . (PYTHONPATH={TC_REL.as_posix()})",
        (REQS, "pyproject.toml"),
    ),
]

SYSTEM_TOOLS = [t for t in TOOLS if t.apt_package]


def read_options(name: str, tc_dir: Path) -> list[str]:
    """Options from `<tc_dir>/<name>`: one per line, blank lines and `#` comments ignored."""
    opts = []
    for line in (tc_dir / name).read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            opts.append(line)
    return opts


def missing_tools(which=shutil.which) -> list[Tool]:
    """System tools not found on PATH."""
    return [t for t in SYSTEM_TOOLS if which(t.executable) is None]


def missing_message(missing: list[Tool]) -> str:
    names = ", ".join(f"{t.executable} ({t.apt_package})" for t in missing)
    return (
        f"ERROR: required tool(s) not found on PATH: {names}\n"
        f"Install the system tools once with: {APT_HINT}"
    )


def _first_line(cmd: list[str]) -> str:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"unknown ({exc})"
    out = (proc.stdout or proc.stderr).strip().splitlines()
    return out[0].strip() if out else "unknown"


def _dpkg_version(package: str) -> str | None:
    if shutil.which("dpkg-query") is None:
        return None
    proc = subprocess.run(
        ["dpkg-query", "-W", "-f=${Version}", package], capture_output=True, text=True, check=False
    )
    return proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else None


def libclang_version() -> str:
    """Wheel version plus the version string reported by the loaded libclang library."""
    wheel = importlib.metadata.version("libclang")
    try:
        from clang import cindex

        fn = cindex.conf.lib.clang_getClangVersion
        fn.restype = cindex._CXString
        lib = cindex._CXString.from_result(fn())
        return f"{wheel} (pip wheel; library reports: {lib})"
    except Exception as exc:  # noqa: BLE001 - the version string is informative only
        return f"{wheel} (pip wheel; library version not readable: {exc})"


def tool_version(tool: Tool, venv_bin: Path) -> str:
    if tool.name == "lizard":
        return _first_line([str(venv_bin / "lizard"), "--version"])
    if tool.name == "cloc":
        return _first_line(["cloc", "--version"])
    if tool.name == "cccc":
        # cccc has no --version option; use the Debian package version.
        v = _dpkg_version("cccc")
        return f"{v} (Debian package; cccc has no --version)" if v else "unknown"
    if tool.name == "cppcheck":
        return _first_line(["cppcheck", "--version"])
    if tool.name == "graphviz dot":
        return _first_line(["dot", "-V"])
    if tool.name == "libclang":
        return libclang_version()
    if tool.name == "python":
        return f"Python {platform.python_version()} (venv {VENV_BIN}/python)"
    raise ValueError(tool.name)


def command_line(tool: Tool, tc_dir: Path) -> str:
    opts = " ".join(read_options(tool.options_file, tc_dir)) if tool.options_file else ""
    return " ".join(tool.command.replace("{opts}", opts).split())


def settings(tool: Tool) -> str:
    files = [f"{TC_REL.as_posix()}/{tool.options_file}"] if tool.options_file else []
    return ", ".join(files + list(tool.extra_config))


def render(rows: list[tuple[str, str, str, str, str]], today: str) -> str:
    def cell(s: str) -> str:
        return s.replace("|", "\\|")

    lines = [
        "# Tool versions and commands",
        "",
        (
            f"Generated by `run_all.sh` step `tools` (`{VENV_BIN}/python -m sa.tools --root .`) "
            f"on {today} for Geant4 {TAG} (commit {PINNED_COMMIT})."
        ),
        "",
        (
            f"System tools are installed once with `{APT_HINT}`; lizard and libclang are pinned "
            f"in `{REQS}` and installed into `05-StaticAnalysis/.venv/` by `ensure_venv.sh`. "
            "Paths are relative to the project root."
        ),
        "",
        "| Tool | Version | Exact command line | Settings / config file | Run date |",
        "|------|---------|--------------------|------------------------|----------|",
    ]
    for r in rows:
        lines.append(
            "| " + " | ".join(f"`{cell(c)}`" if i == 2 else cell(c) for i, c in enumerate(r)) + " |"
        )
    lines += ["", "Source: `05-StaticAnalysis/RawResults/run_log.txt` (step `tools`)", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="project root")
    ap.add_argument("--out", type=Path, help="output file (default ToolConfigurations/tools.md)")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    tc_dir = root / TC_REL
    venv_bin = root / VENV_BIN

    missing = missing_tools()
    if missing:
        print(missing_message(missing))
        return 1
    try:
        import clang.cindex  # noqa: F401
    except ImportError:
        print(
            "ERROR: python package libclang not importable from the venv; "
            f"run bash {TC_REL.as_posix()}/ensure_venv.sh"
        )
        return 1
    if not (venv_bin / "lizard").exists():
        print(f"ERROR: lizard not found in {VENV_BIN}; run bash {TC_REL.as_posix()}/ensure_venv.sh")
        return 1

    today = date.today().isoformat()
    rows = []
    for tool in TOOLS:
        row = (
            tool.name,
            tool_version(tool, venv_bin),
            command_line(tool, tc_dir),
            settings(tool),
            today,
        )
        print(f"{tool.name}: {row[1]}")
        rows.append(row)
    out = args.out or root / OUT_REL
    out.write_text(render(rows, today))
    print(f"wrote {out.relative_to(root) if out.is_relative_to(root) else out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
