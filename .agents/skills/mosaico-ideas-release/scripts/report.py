"""Collect the four successful local release results, verify bytes and generate a report."""
import argparse
from pathlib import Path
import subprocess
import sys
import zipfile

from verify_deliverables import RECEIPT_FILES, PERIPHERALS
import check_peripherals
from delivery import save, git, load, require, safe, sha, verify_archive, check_docs


def report(root, build, notes):
    repo = safe(root, "repo")
    require(repo != build and not build.is_relative_to(root) and not root.is_relative_to(build), "Use a separate build clone")
    version = check_docs(repo)["version"]
    rev = git(repo, "rev-parse", "HEAD")
    for path in (repo, build):
        require(Path(git(path, "rev-parse", "--show-toplevel")).resolve() == path and
                git(path, "rev-parse", "HEAD") == rev and
                not git(path, "status", "--porcelain", "--ignore-submodules=none"),
                f"Check checkout and HEAD: {path}")
    lockfile = safe(root, "versions.lock.json")
    lock = load(lockfile)

    def evidence(name):
        return load(safe(root, "evidence/" + name + ".json"))

    inputs, env = evidence("inputs"), evidence("environment")
    io_path = safe(root, PERIPHERALS)
    require(io_path.is_file(), "Run scripts/check_peripherals.py before reporting")
    io = check_peripherals.read(io_path)
    rows = check_peripherals.validate(io, rev, sha(lockfile), sha(safe(root, "evidence/inputs.json")))
    gate, fw, audit, pkg = [evidence(k) for k in ("gate", "inspect", "audit", "package")]
    require(inputs["repo"] == str(repo) and env["startup_sha256"] == sha(lockfile),
            "Evidence belongs to a different task")
    require(all(x["ok"] is True for x in (gate, fw, audit, pkg))
            and not gate["issues"] and Path(gate["lock"]).resolve() == lockfile
            and gate.get("commit") == audit.get("commit") == rev
            and gate["mode"] == "local" and not audit["errors"]
            and Path(audit["project"]).resolve() == build, "Failed or stale release evidence")
    require(fw["signed"] is False and fw["chip_id"] == 32
            and not any(p["has_local_build_bin"] for p in fw["unbundled_app_data_partitions"])
            and version == fw["release"] == pkg["version"] and pkg["status"] == "valid",
            "Firmware, data partitions, release version or package status mismatch")
    package = safe(root, "release.zip")
    require(Path(pkg["package"]).resolve() == package and pkg["sha256"] == sha(package)
            and pkg["size"] == package.stat().st_size, "Changed package")
    copies = list(safe(root, "firmware").glob("*.irisfw"))
    require(len(copies) == 1, "Expected one delivered firmware")
    copied = safe(root, "firmware/" + copies[0].name)
    digest = verify_archive(package, copied)
    bundle = Path(fw["bundle"]).resolve(strict=True)
    require(bundle.is_relative_to(build) and digest == pkg["firmware_sha256"] == fw["sha256"] == sha(bundle)
            and fw["size"] == copied.stat().st_size, "Firmware changed after inspection")
    words = notes.read_text(encoding="utf-8-sig").strip()
    require(words, "Supply the project-specific findings")
    cleaned = safe(root, "evidence/cleanup.json")
    cleanup = load(cleaned)
    state = f'移出 {len(cleanup["moved"])} 项，列出 {len(cleanup["review_only"])} 项供复核'
    pins = [f"- {k} `{lock[k]}`" for k in ("vibe", "utils", "bsp", "idf")]
    if env["engine"] == "raylib":
        pins.append(f'- Raylib {lock["raylib"]["version"]} `{lock["raylib"]["revision"]}`')
    components = [f'- {item["file"]} · {item["size"]} 字节 · {item["target_offset"]}'
                  for item in fw["components"]]
    title = load(repo / "mosaico-ideas.json")["project"]["title"]
    text = [f"# {title} {version} 验收与离线交付", "",
            f'- 本次输入目录 `{inputs["source"]}`', f"- 独立仓库 `{repo}`",
            f"- 交付与构建仓库当前提交 `{rev}`", f"- 本地构建副本 `{build}`",
            f'- 引擎 {env["engine"]}，环境见 [工具及资源记录](evidence/environment.json)',
            "", "## 依赖与审计", "",
            f'- [版本锁](versions.lock.json) 同步于 {lock["synced_at"]}，[本地核对](evidence/gate.json)通过。',
            *pins, f'- [仓库审计](evidence/audit.json)无错误，{len(audit["warnings"])} 条警告。',
            *["  - " + w for w in audit["warnings"]],
            *["  - 上传前人工核对：" + item for item in audit.get("review", [])],
            "", "## 固件和离线包", "",
            f'- [固件检查](evidence/inspect.json)通过，芯片 ID {fw["chip_id"]}，未签名。',
            f'- `{copied}`，{fw["size"]} 字节，SHA-256 `{digest}`',
            f'- 分区表 SHA-256 `{fw["partition_table_sha256"]}`', *components,
            f'- [本地打包](evidence/package.json)通过，包内固件、清单及独立副本一致。',
            f'- `{package}`，{pkg["size"]} 字节，SHA-256 `{pkg["sha256"]}`',
            f'- [交付清理](evidence/cleanup.json)已{state}。', "",
            *check_peripherals.render(io["review"], rows),
            "## 项目检查与验证范围", "", words, ""]
    dest = safe(root, "review-report.md")
    receipt = safe(root, "evidence/receipt.json")
    require(not receipt.exists(), "Preserve the prior receipt")
    with dest.open("x", encoding="utf-8") as out:
        out.write("\n".join(text))
    save(receipt, {"schema": 2, "commit": rev, "files": {n: sha(safe(root, n)) for n in RECEIPT_FILES}})
    return dest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("delivery", "build", "notes"):
        p.add_argument("--" + key, type=Path, required=True)
    a = p.parse_args()
    try:
        print(report(a.delivery.resolve(), a.build.resolve(), a.notes))
    except (KeyError, OSError, TypeError, ValueError, subprocess.CalledProcessError, zipfile.BadZipFile) as exc:
        sys.exit(f"report: {exc}")
