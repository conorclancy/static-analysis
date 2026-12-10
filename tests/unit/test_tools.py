"""Unit tests for sa.tools (REQ-005)."""

from pathlib import Path

from sa import tools


def test_REQ_005_read_options_skips_comments(tmp_path: Path):
    (tmp_path / "x.options").write_text("# comment\n\n--a\n  --b=1  \n#--c\n")
    assert tools.read_options("x.options", tmp_path) == ["--a", "--b=1"]


def test_REQ_005_missing_tools_names_tool_and_apt_hint():
    missing = tools.missing_tools(which=lambda exe: None if exe in ("cccc", "dot") else "/x")
    assert [t.executable for t in missing] == ["cccc", "dot"]
    msg = tools.missing_message(missing)
    assert "cccc (cccc)" in msg and "dot (graphviz)" in msg
    assert "sudo apt install cppcheck cccc cloc graphviz" in msg


def test_REQ_005_no_missing_tools_when_all_found():
    assert tools.missing_tools(which=lambda exe: "/usr/bin/" + exe) == []


def test_REQ_005_system_tools_cover_apt_packages():
    pkgs = {t.apt_package for t in tools.SYSTEM_TOOLS}
    assert pkgs == {"cppcheck", "cccc", "cloc", "graphviz"}
    assert all(p in tools.APT_HINT for p in pkgs)


def test_REQ_005_command_line_uses_options_file(tmp_path: Path):
    (tmp_path / "cloc.options").write_text("--by-file\n--csv\n")
    cloc = next(t for t in tools.TOOLS if t.name == "cloc")
    cmd = tools.command_line(cloc, tmp_path)
    assert cmd.startswith("cloc --by-file --csv snapshot/")
    assert "{opts}" not in cmd


def test_REQ_005_render_escapes_pipes_and_has_header():
    md = tools.render([("t", "1.0", "a | b", "cfg", "2026-01-01")], "2026-01-01")
    assert "| Tool | Version | Exact command line | Settings / config file | Run date |" in md
    assert "`a \\| b`" in md
    assert "Source: " in md
