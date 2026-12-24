"""Compare source expectations, migrated routes and optional host-test observations."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), f"Duplicate JSON key in {path}")
        return obj
    data = json.loads(path.read_bytes(), object_pairs_hook=unique)
    require(isinstance(data, dict), f"Expected an object in {path}")
    return data


def text(value, label):
    require(isinstance(value, str) and value.strip() and value == value.strip()
            and value.isprintable(), f"Expected nonempty single-line text: {label}")
    return value


def fields(obj, keys, label):
    require(isinstance(obj, dict), f"Expected object: {label}")
    missing, extra = sorted(keys - obj.keys()), sorted(obj.keys() - keys)
    require(not missing and not extra, f"{label}: missing={missing}, unexpected={extra}")


def compare(review):
    """Reject missing paths, unexpected paths and any static or observed mismatch."""
    if "unchanged" in review:
        fields(review, {"unchanged"}, "unchanged")
        text(review["unchanged"], "scope rationale")
        return []
    fields(review, {"baseline", "results", "host"}, "review")
    base, result, host = review["baseline"], review["results"], review["host"]
    fields(base, {"bsp", "cases"}, "baseline")
    fields(result, {"diff", "cases"}, "results")
    text(base["bsp"], "source BSP / board configuration")
    text(result["diff"], "BSP / driver comparison")
    cases = base["cases"]
    require(isinstance(cases, dict) and cases, "No source cases")
    fields(result["cases"], set(cases), "target cases")
    observed = {}
    if host is not None:
        fields(host, {"command", "observed"}, "host")
        text(host["command"], "host command")
        observed = host["observed"]
        require(isinstance(observed, dict) and observed and observed.keys() <= cases.keys(),
                "Host results must cover known cases")
    rows = []
    for key, src in cases.items():
        text(key, "case")
        dst = result["cases"][key]
        fields(src, {"source", "expected"}, key)
        tested = key in observed
        fields(dst, {"target", "actual"} if tested else {"target", "actual", "pending"}, key)
        text(src["source"], key)
        text(dst["target"], key)
        expected = text(src["expected"], key)
        require(dst["actual"] == expected, f"{key} static: expected {expected!r}, got {dst['actual']!r}")
        if tested:
            require(observed[key] == expected, f"{key} host: expected {expected!r}, got {observed[key]!r}")
        rows.append((key, expected, None if tested else text(dst["pending"], key)))
    return rows


def summary(rows):
    return {"scope": "migration" if rows else "unchanged", "cases": len(rows),
            "host_pending": [key for key, _, reason in rows if reason], "device": "unverified"}


def validate(record, commit, lock, inputs):
    fields(record, {"commit", "lock_sha256", "inputs_sha256", "review"}, "peripheral evidence")
    require((record["commit"], record["lock_sha256"], record["inputs_sha256"]) ==
            (commit, lock, inputs), "Peripheral evidence belongs to a different revision, lock or input")
    require(isinstance(record["review"], dict), "Invalid peripheral review")
    return compare(record["review"])


def render(review, rows):
    lines = ["## 外设验证范围", "", "- 固件构建通过，已核对构建产物与交付固件。",
             "- [外设核对记录](evidence/peripherals.json)包含本轮判断依据。"]
    if not rows:
        lines.append("- 外设迁移与回归不适用。" + review["unchanged"])
    else:
        lines.extend(["- 源板级配置 " + review["baseline"]["bsp"],
                      "- 目标 BSP 见版本锁。差异与处理 " + review["results"]["diff"]])
        if review["host"]:
            lines.append("- 主机回归命令 " + review["host"]["command"])
        for key, expected, reason in rows:
            status = "未运行，" + reason if reason else "通过"
            lines.append(f"- {key}　静态核对一致（{expected}），主机回归{status}。")
    lines.extend(["- 本地流程未验证实机表现。实机结论仅以对应固件的单独观察记录为准。", ""])
    return lines


def main():
    from delivery import git, safe, save, sha
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--delivery", type=Path, required=True)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--unchanged", help="Why no hardware path is affected")
    modes.add_argument("--baseline", type=Path)
    parser.add_argument("--results", type=Path)
    parser.add_argument("--host", type=Path, help="JSON emitted by a successful, reviewed host test")
    args = parser.parse_args()
    if args.unchanged is not None:
        require(not args.results and not args.host, "Cannot skip supplied checks")
        review = {"unchanged": args.unchanged}
    else:
        require(args.results, "Provide --results with --baseline")
        review = {"baseline": read(args.baseline), "results": read(args.results),
                  "host": read(args.host) if args.host else None}
    rows = compare(review)
    root = args.delivery.resolve(strict=True)
    repo = safe(root, "repo")
    require(Path(git(repo, "rev-parse", "--show-toplevel")).resolve() == repo
            and not git(repo, "status", "--porcelain", "--ignore-submodules=none"),
            "Commit changes in the delivery repo first")
    record = dict(commit=git(repo, "rev-parse", "HEAD"),
                  inputs_sha256=sha(safe(root, "evidence/inputs.json")),
                  lock_sha256=sha(safe(root, "versions.lock.json")), review=review)
    dest = safe(root, "evidence/peripherals.json")
    if dest.exists():
        require(read(dest) == record, "Archive earlier peripheral evidence before replacing it")
    else:
        save(dest, record)
    print(json.dumps({"record": str(dest), **summary(rows)}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, OSError, ValueError, TypeError, subprocess.CalledProcessError) as exc:
        sys.exit(f"peripherals: {exc}")
