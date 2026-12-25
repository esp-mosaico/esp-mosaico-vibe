#!/usr/bin/env python3
"""Fail if a completed Idea release is outside the selected delivery root."""

import argparse
import hashlib
import json
import zipfile
import subprocess
from pathlib import Path

import check_peripherals
from delivery_paths import delivery_path

PERIPHERALS = "evidence/peripherals.json"
LEGACY_FILES = ("release.zip", "review-report.md", "versions.lock.json", "evidence/package.json",
                 "evidence/audit.json", "evidence/gate.json", "evidence/inspect.json",
                 "evidence/environment.json", "evidence/inputs.json", "evidence/cleanup.json")
RECEIPT_FILES = (*LEGACY_FILES, PERIPHERALS)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_archive(package, firmware):
    """Cross-check the offline package, descriptor and separate firmware copy."""
    def unique(pairs):
        result = dict(pairs)
        if len(pairs) != len(result):
            raise ValueError("Duplicate manifest field")
        return result

    with zipfile.ZipFile(package) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or archive.testzip():
            raise ValueError("Duplicate or corrupt ZIP entry")
        entries = [n for n in names if n.startswith("firmware/") and n.endswith(".irisfw")]
        if len(entries) != 1 or "manifest.json" not in names:
            raise ValueError("Expected one firmware and a root manifest")
        declared = json.loads(archive.read("manifest.json"), object_pairs_hook=unique)["firmware"]
        payload = archive.read(entries[0])
        sha = hashlib.sha256(payload).hexdigest()
        if not payload or digest(firmware) != sha or declared["path"] != entries[0] or (
                declared["sha256"] != sha or declared["size"] != len(payload)):
            raise ValueError("Firmware, copy and ZIP manifest must agree")
        return sha


def verify_receipt(target, required=False):
    evidence = target / "evidence"
    record = evidence / "receipt.json"
    package = target / "release.zip"
    if (evidence / "package.json").exists():
        meta = json.loads((evidence / "package.json").read_bytes())
        if meta["sha256"] != digest(package) or meta["size"] != package.stat().st_size:
            raise ValueError("Package differs from release-tool results")
    inputs = evidence / "inputs.json"
    current = inputs.is_file() and check_peripherals.read(inputs).get("peripheral_review") is True
    if not record.exists() and not required and not current:
        return "no_receipt"
    receipt = json.loads(record.read_bytes())
    repo = target / "repo"

    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", "-C", str(repo), *args],
                                       encoding="utf-8").strip()

    if git("rev-parse", "HEAD") != receipt["commit"] or git("status", "--porcelain", "--ignore-submodules=none"):
        raise ValueError("Repository changed since report")
    legacy = ("schema" not in receipt and not current and not (target / PERIPHERALS).exists()
              and PERIPHERALS not in receipt["files"])
    if not legacy and receipt.get("schema") != 2:
        raise ValueError("Missing or invalid peripheral review receipt version")
    for name in LEGACY_FILES if legacy else RECEIPT_FILES:
        if digest(target / name) != receipt["files"][name]:
            raise ValueError(f"File changed since report: {name}")
    if legacy:
        return "legacy_not_assessed"
    io = check_peripherals.read(target / PERIPHERALS)
    rows = check_peripherals.validate(io, receipt["commit"], digest(target / "versions.lock.json"), digest(inputs))
    return check_peripherals.summary(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--root", type=Path, help="User-selected deliverables root")
    parser.add_argument("--workspace", type=Path, help="Vibe workspace for official validation")
    parser.add_argument("--strict", action="store_true", help="Require a report receipt and clean Git checkout")
    args = parser.parse_args()

    try:
        target = delivery_path(args.slug, args.root)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    repo = target / "repo"
    report = target / "review-report.md"
    package = target / "release.zip"
    firmware = sorted((target / "firmware").glob("*.irisfw"))
    required = {"repo": repo, "git": repo / ".git", "report": report, "package": package}
    missing = [name for name, path in required.items() if not path.exists() or not path.resolve().is_relative_to(target)]
    if not repo.is_dir() or not report.is_file() or not report.stat().st_size or not package.is_file():
        missing.append("nonempty report, repository directory and archive file")
    if len(firmware) != 1 or not firmware[0].resolve().is_relative_to(target):
        missing.append("exactly one firmware/*.irisfw")
    if missing:
        raise SystemExit("Missing in " + str(target) + ": " + ", ".join(missing))

    try:
        if args.strict:
            from ideas_release_tool import VIBE_CLI, offline_project
            from refresh_references import workspace_root
            cli = workspace_root(args.workspace) / VIBE_CLI
            if not cli.is_file():
                raise ValueError("Initialize the workspace Utils checkout")
            validated = offline_project({"selected_cli": str(cli)}, repo, package)
            if validated["status"] != "valid" or validated["sha256"] != digest(package):
                raise ValueError("Official archive verification failed")
        copied_hash = verify_archive(package, firmware[0])
        peripherals = verify_receipt(target, args.strict)
    except (KeyError, OSError, TypeError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        raise SystemExit(f"Delivery verification failed: {exc}")
    print(json.dumps({
        "ok": True,
        "peripherals": peripherals,
        "deliverables": str(target),
        "repo": str(repo),
        "report": str(report),
        "firmware_sha256": copied_hash,
        "release_zip_sha256": digest(package),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
