"""Initialize, review, and finish an independent Idea delivery. Never edit its source."""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile
from fnmatch import fnmatchcase

from preflight import release, sha
from verify_deliverables import verify_archive
from delivery_paths import delivery_path, linked


def require(ok, message):
    if not ok:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(repo), *args],
                                   encoding="utf-8").rstrip("\n")


def safe(root, rel):
    """Reject traversal, links, NTFS streams and alternate path spellings."""
    require(isinstance(rel, str) and rel and "\\" not in rel and ":" not in rel, f"Bad path {rel!r}")
    p = root
    for part in rel.split("/"):
        require(part not in ("", ".", "..") and part.lower() != ".git"
                and part.rstrip(" .") == part, f"Bad path {rel!r}")
        p = p / part
        if p.exists() or p.is_symlink():
            require(not linked(p), f"Linked path {p}")
    require(p.resolve().is_relative_to(root), f"Outside root {rel}")
    return p


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as out:
        json.dump(value, out, ensure_ascii=False, indent=2)


def load(path):
    return json.loads(path.read_bytes())


def excluded(name, directory=False):
    n = name.lower()
    return (n in {".git", "build", "managed_components", ".gateway", "__pycache__",
                  ".venv", ".codex-runs", "sdkconfig", ".env", ".mosaico", ".ssh", ".aws"}
            or (directory and n.startswith(("build-", "build_")))
            or n.startswith(".env.")
            or n.endswith((".pyc", ".pyo", ".irisfw", ".pem", ".key", ".pfx", ".p12")))


def check_source(path, root):
    source = path.resolve(strict=True)
    require(source.is_dir() and not root.is_relative_to(source) and not source.is_relative_to(root),
            "Keep source and delivery separate")
    return source


def initialize(args, root, repo):
    source = check_source(args.source, root)
    record = safe(root, "evidence/inputs.json")
    require(not repo.exists() and not record.exists(), "New delivery only. Resume without init.")
    files = {}
    items = load(args.include)
    require(isinstance(items, list) and items, "Supply a JSON list of relative inputs")

    def add(rel):
        p = safe(source, rel)
        require(not excluded(p.name, p.is_dir()) and not any(excluded(x, True) for x in rel.split("/")[:-1]), f"Excluded {rel}")
        if p.is_dir():
            require(not (p / ".git").exists(), f"Recreate dependency from its pin: {rel}")
            for child in sorted(p.iterdir()):
                if not excluded(child.name, child.is_dir()):
                    add(rel + "/" + child.name)
        else:
            require(p.is_file(), f"Missing input {rel}")
            files[rel] = sha(p)

    for rel in items:
        add(rel)
    require(files, "No input files")
    repo.mkdir(parents=True, exist_ok=False)
    git(repo, "init", "-b", "main")
    for rel, digest in files.items():
        dst = safe(repo, rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(safe(source, rel), dst)
        require(sha(dst) == digest, f"Changed during copy: {rel}")
    save(record, dict(source=str(source), repo=str(repo), files=files, peripheral_review=True))
    return {"copied": len(files)}


def check_docs(repo):
    errors = []
    en, zh = repo / "README.md", repo / "README_CN.md"
    config = load(repo / "mosaico-ideas.json")
    errors.extend(release.cover_errors(repo, config))
    cmake = (repo / "CMakeLists.txt").read_text("utf-8")
    sdk = (repo / "sdkconfig.defaults").read_text("utf-8")
    match = re.search(r"(?im)^\s*project\s*\([^)]*?\bVERSION\s+[\x22]?(\d+\.\d+\.\d+)(?=[\s)\x22])", cmake)
    if not match:
        errors.append("Missing project VERSION x.y.z")
    else:
        version = match[1]
        if re.findall(r'(?m)^\s*CONFIG_APP_PROJECT_VER="([^"]+)"\s*$', sdk) != [version]:
            errors.append("sdkconfig.defaults version mismatch")
        for path in (en, zh):
            if not path.is_file() or not re.search(r"(?<![\d.])" + re.escape(version) + r"(?!\d|\.\d)",
                                                   path.read_text("utf-8")):
                errors.append(f"{path.name} missing version {version}")
    require(not errors, "\n".join(errors))
    return {"version": version}


def resume(root, repo, backup):
    """Take an accurate current baseline. Never claim to reconstruct an earlier run."""
    require(not git(repo, "status", "--porcelain", "--ignore-submodules=none"), "Commit or preserve pending work first")
    require((repo / ".git").is_dir() and not linked(repo / ".git"), "Require an independent Git checkout")
    record = safe(root, "evidence/inputs.json")
    require(not record.exists(), "Use the current baseline for an interrupted run")
    backup = backup.resolve()
    require(backup.suffix.lower() == ".zip" and not backup.is_relative_to(root), "Choose a new ZIP outside the delivery")
    require(safe(root, "versions.lock.json").is_file(), "Missing original lock")
    current = inventory(root, repo)
    files = {}
    paths = {}
    for name in git(repo, "ls-files", "-z").split("\0"):
        if not name:
            continue
        f = safe(repo, name)
        if f.is_file():
            files[name] = sha(f)
            paths["repo/" + name] = f
    for item in current["candidates"]:
        paths["repo/" + item["path"]] = safe(repo, item["path"])
    for rel in ("firmware", "evidence", "."):
        parent = root if rel == "." else safe(root, rel)
        for f in parent.iterdir():
            if f.is_file():
                name = f.relative_to(root).as_posix()
                paths[name] = safe(root, name)
    with zipfile.ZipFile(backup, "x", compression=zipfile.ZIP_DEFLATED) as out:
        for name, path in paths.items():
            out.write(path, name)
    with zipfile.ZipFile(backup) as saved:
        require(not saved.testzip() and all(saved.read(n) == p.read_bytes() for n,p in paths.items()),
                "Snapshot differs from disk")
    base = git(repo, "rev-parse", "HEAD")
    save(record, dict(source=str(repo), repo=str(repo), files=files, mode="resume", baseline=base, peripheral_review=True,
                      backup=str(backup), backup_sha256=sha(backup)))
    return {"baseline": base, "files": len(files), "backup": str(backup)}


def preview_info(repo):
    config = safe(repo, "game.sim.json")
    if not config.exists():
        return None
    name = load(config).get("preview")
    if not name:
        return None
    page = safe(repo, name)
    return {"path": name, "exists": page.is_file(), "review": "Compare custom controls with the pinned host before removal"}


def trim_preview(root, repo, engine):
    info = preview_info(repo)
    require(info and info["exists"], "Expected an existing custom preview")
    name = info["path"]
    page = safe(repo, name)
    require(page.suffix.lower() in (".htm", ".html") and page.stat().st_nlink == 1, "Expected one HTML file")
    cfg = safe(repo, "game.sim.json")
    obj = load(cfg)
    require(obj.get("sources") and obj.get("schema") == "raylib-lite-game-sim/v1", "Unrecognized simulator schema")
    ray = load(safe(root, "versions.lock.json"))["raylib"]
    marker = load(engine / ".mosaico-toolchain.json")
    require(all(marker[k] == ray[k] for k in ("revision","version","archive_sha256","component")), "Engine mismatch")
    host = (engine / "host/run_game.py").read_text("utf-8")
    require('get("preview")' in host and "return default_page" in host, "Check host fallback manually")
    require(not git(repo, "status", "--porcelain", "--ignore-submodules=none"), "Use a clean baseline")
    for f in (name, "game.sim.json"):
        require(git(repo, "ls-files", "--", ":(literal)" + f), "Both inputs must be tracked")
    hits = subprocess.run(["git", "--no-optional-locks", "-C", str(repo), "grep", "-l", "-F",
                           "-e", page.name, "--", ".", ":(exclude,literal)" + name,
                           ":(exclude,literal)game.sim.json"], capture_output=True)
    require(hits.returncode == 1, "Other references or search failure. Review manually.")
    del obj["preview"]
    require(page.name not in json.dumps(obj), "Manifest still references preview")
    cfg.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    page.unlink()
    return {"removed": name, "sources_preserved": len(obj["sources"])}


def inventory(root, repo, apply=False):
    record = safe(root, "evidence/inputs.json")
    inputs = load(record) if record.exists() else None
    if apply:
        require(inputs and inputs["repo"] == str(repo) and (repo / ".git").is_dir()
                and not linked(repo / ".git"), "Apply only to delivery.py init repositories")
        original = Path(inputs["source"]).resolve()
        if inputs.get('mode') == 'resume':
            require(original == repo and repo == root / 'repo', 'Mismatch in resume target')
            archive = Path(inputs['backup']).resolve(strict=True)
            require(not archive.is_relative_to(root) and sha(archive) == inputs['backup_sha256'],
                    'The external recovery snapshot is unavailable or changed')
            require(re.fullmatch('[a-f0-9]{40}|[a-f0-9]{64}', inputs['baseline']), 'Invalid baseline')
            git(repo, 'merge-base', '--is-ancestor', inputs['baseline'], 'HEAD')
        else:
            require(not original.is_relative_to(root) and not root.is_relative_to(original), 'Overlapping inputs')
    # Never traverse another checkout, including ignored or unregistered nested repositories.
    index = git(repo, "ls-files", "--stage", "-z").split("\0")
    submodules = {x.split("\t", 1)[1] for x in index if x.startswith("160000 ")}
    tracked_paths = {x.split("\t", 1)[1] for x in index if x}
    tracked = {x.casefold() for x in tracked_paths}
    ignored = set(git(repo, "ls-files", "--others", "--ignored", "--exclude-standard", "-z").split("\0"))
    original_files = {p.casefold() for p in inputs["files"]} if inputs else set()
    by_hash, candidates, review, skipped = defaultdict(list), [], [], []
    by_folder = {}
    firmware = safe(root, "firmware")
    copies = list(firmware.glob("*.irisfw"))
    verified = None
    if len(copies) == 1 and (root / "release.zip").is_file():
        verified = verify_archive(safe(root, "release.zip"), safe(root, "firmware/" + copies[0].name))
    previous = None
    if inputs and inputs.get("mode") == "resume":
        snapshot = Path(inputs["backup"])
        require(sha(snapshot) == inputs["backup_sha256"], "Snapshot mismatch")
        with zipfile.ZipFile(snapshot) as archive:
            old = [n for n in archive.namelist() if n.startswith("firmware/") and n.endswith(".irisfw")]
            if len(old) == 1:
                import hashlib
                previous = hashlib.sha256(archive.read(old[0])).hexdigest()
    manifest = safe(repo, "assets_src/game_assets.json")
    sounds = {}
    if apply:
        require(verified and not git(repo, "status", "--porcelain", "--ignore-submodules=none"),
                "Require a clean checkout and matching ZIP and firmware before cleanup")
    if manifest.is_file():
        for item in load(manifest).get("sounds", []):
            pattern = item["source"]
            for wav in tracked_paths:
                if not wav.startswith("assets_src/") or not wav.lower().endswith(".wav"):
                    continue
                source = wav[len("assets_src/"):]
                if fnmatchcase(source, pattern) and safe(repo, wav).is_file():
                    output = item.get("output", Path(source).stem + ".sound")
                    sounds["assets/" + output] = source

    def on_error(error):
        raise error

    for folder, dirs, files in os.walk(repo, onerror=on_error):
        base = Path(folder)
        for name in list(dirs):
            p = base / name
            rel = p.relative_to(repo).as_posix()
            if name.casefold() == ".git" or linked(p) or rel in submodules or (p / ".git").exists():
                dirs.remove(name)
                if name != ".git":
                    skipped.append(rel)
        for name in files:
            p = base / name
            rel = p.relative_to(repo).as_posix()
            if linked(p) or not p.is_file() or name == ".git":
                skipped.append(rel)
                continue
            plain = rel.casefold()
            disposable = (rel in ignored and plain not in tracked and plain not in original_files
                          and p.stat().st_nlink == 1)
            digest = sha(p)
            by_hash[digest].append(rel)
            reason = None
            if base.name == "__pycache__" and p.suffix == ".pyc":
                reason = "python-cache"
            elif base == repo / "build" and p.suffix == ".irisfw" and digest in (verified, previous):
                reason = "verified-firmware-copy"
            elif rel in sounds and p.suffix == ".sound" and p.read_bytes()[:4] == b"MSN1":
                reason = "generated-sound"
            if reason and disposable:
                candidates.append({"path": rel, "sha256": digest, "kind": reason})
            elif (reason or rel in ignored or p.suffix in (".tmp", ".log", ".atlas", ".sound")
                  or rel.startswith(("build/", "docs/scenarios/"))):
                review.append(rel)
            by_folder.setdefault(rel.split("/")[0], 0)
            by_folder[rel.split("/")[0]] += p.stat().st_size
    result = dict(preview=preview_info(repo), candidates=candidates, review_only=sorted(review), skipped=sorted(skipped),
                  duplicates=[group for group in by_hash.values() if len(group) > 1],
                  bytes_by_entry=by_folder, moved=[])
    if apply:
        destination = safe(root, "evidence/cleanup.json")
        require(not destination.exists(), "Cleanup recorded. Use scan for reinspection.")
        for item in candidates:
            rel = item["path"]
            p = safe(repo, rel)
            dest = safe(root, "evidence/recovered/" + rel)
            require(not dest.exists() and sha(p) == item["sha256"] and p.stat().st_nlink == 1,
                    f"Review changed path {rel}")
            require(git(repo, "ls-files", "--others", "--ignored", "--exclude-standard",
                        "-z", "--", ":(literal)" + rel) == rel + "\0", f"Index changed: {rel}")
            if inputs.get("mode") == "resume":
                with zipfile.ZipFile(snapshot) as archive:
                    require(archive.read("repo/" + rel) == p.read_bytes(), f"Not in verified backup: {rel}")
                p.unlink()
                result["moved"].append(rel)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive destination, retain recoverable bytes even if interrupted.
            with p.open("rb") as src, dest.open("xb") as dst:
                shutil.copyfileobj(src, dst)
            require(sha(dest) == sha(p) == item["sha256"], f"Changed: {rel}")
            p.unlink()
            result["moved"].append(rel)
        save(destination, result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    dest = p.add_mutually_exclusive_group(required=True)
    dest.add_argument("--delivery", type=Path, help="Exact directory containing repo and release.zip")
    dest.add_argument("--slug", help="Project directory under the selected deliverables root")
    p.add_argument("--root", type=Path, help="Override the skills repository's deliverables directory")
    sub = p.add_subparsers(dest="action", required=True)
    prepare = sub.add_parser("prepare", help="Create the output directory and return absolute paths")
    prepare.add_argument("--source", type=Path, help="Original Idea to keep separate from output")
    init = sub.add_parser("init")
    init.add_argument("--source", type=Path, required=True)
    init.add_argument("--include", type=Path, required=True)
    sub.add_parser("resume").add_argument("--backup", required=True, type=Path)
    preview = sub.add_parser("trim-preview")
    preview.add_argument("--engine-root", type=Path, required=True)
    preview.add_argument("--confirmed-equivalent", action="store_true", required=True)
    sub.add_parser("docs")
    scan = sub.add_parser("scan")
    scan.add_argument("--apply", action="store_true")
    scan.add_argument("--record-only", action="store_true", help="Document a reviewed inventory without moving files")
    args = p.parse_args()
    if args.delivery is not None:
        require(args.root is None, "Use --root with --slug, not --delivery")
        require(not linked(args.delivery), "Linked delivery root")
        root = args.delivery.resolve()
    else:
        root = delivery_path(args.slug, args.root)
    if args.action == "prepare":
        if args.source is not None:
            check_source(args.source, root)
        lock = safe(root, "versions.lock.json")
        evidence = safe(root, "evidence")
        root.mkdir(parents=True, exist_ok=True)
        return {"root": str(root.parent), "delivery": str(root),
                "lock": str(lock), "evidence": str(evidence)}
    repo = safe(root, "repo")
    if args.action == "init":
        return initialize(args, root, repo)
    require(Path(git(repo, "rev-parse", "--show-toplevel")).resolve() == repo, "Not a repository root")
    if args.action == "resume":
        return resume(root, repo, args.backup)
    if args.action == "trim-preview":
        return trim_preview(root, repo, args.engine_root)
    if args.action == "docs":
        return check_docs(repo)
    require(not (args.apply and args.record_only), "Choose one cleanup mode")
    result = inventory(root, repo, args.apply)
    if args.record_only:
        save(safe(root, "evidence/cleanup.json"), result)
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        sys.exit(f"delivery: {exc}")

