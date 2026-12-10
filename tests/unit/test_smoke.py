"""Setup smoke test: the harness and pinned tools are importable."""

import shutil


def test_smoke_venv_tools_importable():
    import clang.cindex  # noqa: F401
    import lizard  # noqa: F401


def test_smoke_system_tools_present():
    for tool in ("cppcheck", "cccc", "cloc", "dot", "git"):
        assert shutil.which(tool), f"missing system tool: {tool}"
