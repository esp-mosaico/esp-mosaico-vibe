"""Check technical links against the engine selected by game prepare in CI."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]


def check(prepared):
    pin = json.loads((ROOT / "submodule/esp-mosaico-utils/mosaico-tools/raylib-toolchain.json").read_bytes())
    if prepared["revision"] != pin["revision"]:
        raise ValueError("Prepared engine revision differs from the Utils pin")
    engine = Path(prepared["toolchain"]).resolve()
    for guide in ("game-development.md", "game-development_CN.md"):
        text = (ROOT / "docs" / guide).read_text()
        paths = re.findall(r"^\|[^|]+\| `([^`]+\.md)`", text, re.M)
        if not paths:
            raise ValueError(f"{guide}: missing engine reading list")
        for name in paths:
            target = (engine / name).resolve()
            if not target.is_relative_to(engine) or not target.is_file():
                raise ValueError(f"{guide}: missing engine reference {name}")


if __name__ == "__main__":
    check(json.loads(Path(sys.argv[1]).read_bytes()))
