#!/usr/bin/env python3
"""Sync the dedicated official Vibe checkout and derive the skill snapshot."""
import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "references"
OFFICIAL = Path.home() / "Desktop" / "esp-mosaico-vibe-official"
URL = "https://github.com/esp-mosaico/esp-mosaico-vibe.git"


def git(*args, cwd=OFFICIAL):
    return subprocess.run(["git", "--no-optional-locks", "-C", str(cwd), *args],
                          check=True, stdout=subprocess.PIPE, encoding="utf-8").stdout.strip()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare only, without updating")
    parser.add_argument("--lock-file", type=Path, help="Create a new task lock after online sync")
    args = parser.parse_args()
    check = args.check
    lock = args.lock_file
    if lock:
        require(not check and lock.is_absolute(), "Use an absolute --lock-file without --check")
        require(not lock.exists(), "Lock already exists. Resume with local check-vibe or choose a new task path.")
        lock.parent.mkdir(parents=True, exist_ok=True)
    REF.mkdir(parents=True, exist_ok=True)
    require(Path(git("rev-parse", "--show-toplevel")).resolve() == OFFICIAL.resolve()
            and git("remote", "get-url", "origin").removesuffix(".git") == URL[:-4]
            and git("branch", "--show-current") == "main",
            "Expected the dedicated official checkout on main")
    require(not git("status", "--porcelain", "--ignore-submodules=all"),
            "Local changes in official checkout. Preserve them before syncing.")
    for line in git("submodule", "status", "--recursive").splitlines():
        if line.startswith("-"):
            continue
        module = OFFICIAL / line.split()[1]
        require(not git("status", "--porcelain", "--ignore-submodules=all", cwd=module),
                f"Local changes in {module}")
        if line.startswith("+"):
            require(not git("branch", "--show-current", cwd=module)
                    and not git("rev-list", "--max-count=1", "HEAD", "--not", "--remotes", cwd=module),
                    f"Inspect locally selected submodule before syncing: {module}")
    if check:
        remote = git("ls-remote", "--exit-code", "origin", "refs/heads/main").split()[0]
    else:
        git("fetch", "--no-recurse-submodules", "origin", "refs/heads/main:refs/remotes/origin/main")
        remote = git("rev-parse", "refs/remotes/origin/main")
        if git("rev-parse", "HEAD") != remote:
            git("merge-base", "--is-ancestor", "HEAD", remote)
            git("merge", "--ff-only", remote)
        git("submodule", "sync", "--recursive")
        git("submodule", "update", "--init", "--recursive", "--checkout")
    head = git("rev-parse", "HEAD")
    pins = [head]
    for name in ("esp-mosaico-utils", "esp-mosaico-bsp"):
        pins.append(git("rev-parse", "HEAD:submodule/" + name))
    print(f"workspace={OFFICIAL}\nremote={remote}\nvibe={head}\nutils={pins[1]}\nbsp={pins[2]}")
    if head != remote or any(line.startswith(("-", "+", "U")) for line in
                             git("submodule", "status", "--recursive").splitlines()):
        print("status=out_of_sync")
        return 1
    require(not git("status", "--porcelain", "--ignore-submodules=none"), "Dirty checkout")
    utils = OFFICIAL / "submodule/esp-mosaico-utils/mosaico-tools"
    files = {"partitions.csv": utils / "templates/hello_world/partitions.csv",
             "raylib-toolchain.json": utils / "raylib-toolchain.json"}
    data = {name: path.read_bytes().replace(b"\r\n", b"\n") for name, path in files.items()}
    desc = json.loads(data["raylib-toolchain.json"])
    require(all(desc.get(key) for key in ("version", "revision", "archive_sha256")), "Invalid Raylib descriptor")
    agents = (OFFICIAL / "AGENTS.md").read_text(encoding="utf-8")
    match = re.search(r"ESP-IDF at exactly\s+\W*([0-9a-f]{40})\b", agents)
    require(match, "Review ESP-IDF pin in official AGENTS.md")
    print(f"raylib={desc['version']}\nidf={match[1]}")
    lines = [f"- {key}：{chr(96)}{value}{chr(96)}" for key, value in zip(
        ("esp-mosaico-vibe main", "esp-mosaico-utils", "esp-mosaico-bsp", "Raylib Registry",
         "Raylib 源码提交", "ESP-IDF"), [*pins, desc["version"], desc["revision"], match[1]])]
    note = REF / "UPSTREAM.md"
    prior = note.read_text(encoding="utf-8").splitlines() if note.exists() else []
    changed = any(line not in prior for line in lines)
    for name, content in data.items():
        dest = REF / name
        if not dest.exists() or dest.read_bytes().replace(b"\r\n", b"\n") != content:
            changed = True
            if not check:
                dest.write_bytes(content)
    if changed and check:
        print("status=snapshot_outdated")
        return 1
    if changed:
        note.write_text("\n".join(["# 上游快照", "", "来源为桌面 esp-mosaico-vibe-official 的官方 main。", "",
            "- 刷新时间：" + datetime.now(timezone.utc).isoformat(), *lines, "",
            "recovery-manifest.json 仅供历史参考。", ""]), encoding="utf-8")
    if lock:
        record = dict(schema=1, synced_at=datetime.now(timezone.utc).isoformat(),
                      vibe=head, utils=pins[1], bsp=pins[2], idf=match[1], raylib=desc)
        with lock.open("x", encoding="utf-8") as out:
            json.dump(record, out, indent=2)
        print(f"lock={lock}")
    print("status=current")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(f"status=unverified: {exc}")
