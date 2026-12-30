"""Record pinned local inputs without fetching, changing checkouts or editing the skill."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys


def workspace_root(explicit=None):
    selected = explicit or os.environ.get("ESP_MOSAICO_VIBE")
    if selected:
        candidates = [Path(selected).expanduser().resolve()]
    else:
        here = Path.cwd().resolve()
        candidates = [here, *here.parents, *Path(__file__).resolve().parents]
        marker = Path(__file__).resolve().parents[1] / ".mosaico-source-root"
        if marker.is_file():
            candidates.append(Path(marker.read_text(encoding="utf-8").strip()).resolve())
    for root in candidates:
        if (root / ".mosaico.json").is_file() and (root / "mosaico.py").is_file():
            return root
    raise ValueError("Supply --workspace or ESP_MOSAICO_VIBE with the Vibe checkout")


def git(root, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-C", str(root), *args], encoding="utf-8",
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL=""), timeout=60
    ).strip()


def snapshot(root):
    if git(root, "status", "--porcelain", "--untracked-files=no", "--ignore-submodules=untracked"):
        raise ValueError("Commit or preserve tracked workspace changes before locking")
    record = dict(schema=1, vibe=git(root, "rev-parse", "HEAD"))
    for key in ("utils", "bsp"):
        rel = "submodule/esp-mosaico-" + key
        revision = git(root, "rev-parse", "HEAD:" + rel)
        if not (root / rel / ".git").exists() or git(root / rel, "rev-parse", "HEAD") != revision:
            raise ValueError(f"Initialize the pinned {rel} checkout first")
        record[key] = revision
    tools = root / "submodule/esp-mosaico-utils/mosaico-tools"
    record["raylib"] = json.loads((tools / "raylib-toolchain.json").read_bytes())
    match = re.search(
        r"(?:ESP-IDF at exactly|recommended CI-verified(?: ESP-IDF)? commit)"
        r"(?:(?!\n\s*(?:-|\n))[\s\S]){0,120}?(?<![0-9a-f])([0-9a-f]{40})(?![0-9a-f])",
        (root / "AGENTS.md").read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if not match:
        raise ValueError("Cannot determine ESP-IDF pin from AGENTS.md")
    record["idf"] = match[1]
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--lock-file", type=Path)
    parser.add_argument("--check", action="store_true", help="Compare with an existing lock")
    args = parser.parse_args()
    root = workspace_root(args.workspace)
    record = snapshot(root)
    lock = args.lock_file
    if args.check:
        if not lock:
            parser.error("--check requires --lock-file")
        saved = json.loads(lock.read_bytes())
        if any(saved.get(k) != v for k, v in record.items()):
            raise ValueError("Local inputs differ from lock")
    elif lock:
        lock.parent.mkdir(parents=True, exist_ok=True)
        record["synced_at"] = datetime.now(timezone.utc).isoformat()
        with lock.open("x", encoding="utf-8") as out:
            json.dump(record, out, indent=2)
    print(json.dumps(dict(workspace=str(root), mode="local", **record), indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"Local inputs could not be verified: {exc}")
