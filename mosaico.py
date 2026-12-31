#!/usr/bin/env python3
"""Launch the product CLI pinned by this workspace."""
from pathlib import Path
import sys

if sys.version_info < (3, 10):
    print("mosaico: this workspace requires Python 3.10 or newer", file=sys.stderr)
    raise SystemExit(3)

TOOLS_ROOT = Path(__file__).resolve().parent / "submodule/esp-mosaico-utils/mosaico-tools"
if not (TOOLS_ROOT / "tools/mosaico_cli/cli.py").is_file():
    root = Path(__file__).resolve().parent
    if not (root / ".git").exists():
        hint = ("Source folder has no Git metadata. Open a Git clone or a complete workspace "
                "archive in a separate directory. Preserve existing projects. See README.md.")
    elif (root / "submodule/esp-mosaico-utils/.git").exists():
        hint = ("Utils checkout is incomplete. Check git submodule status and local edits "
                "before restoring the pinned revision. See docs/project-init.md.")
    else:
        hint = "initialize tools with 'git submodule update --init submodule/esp-mosaico-utils'"
    print(f"mosaico: {hint}", file=sys.stderr)
    raise SystemExit(3)
sys.path.insert(0, str(TOOLS_ROOT / "tools"))
from mosaico_cli.cli import main

if __name__ == "__main__":
    release_tool = Path(__file__).resolve().parent / ".agents/skills/mosaico-ideas-release/scripts/ideas_release_tool.py"
    raise SystemExit(main(tool_root=TOOLS_ROOT, release_tool=release_tool))
