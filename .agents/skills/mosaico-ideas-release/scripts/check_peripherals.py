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
    lines = ["## Peripheral evidence", "", "- Build output matches the delivered firmware.",
             "- See the [peripheral record](evidence/peripherals.json) for the assessment."]
    if not rows:
        lines.append("- No peripheral migration or regression required. " + review["unchanged"])
    else:
        lines.extend(["- Source board configuration — " + review["baseline"]["bsp"],
                      "- Target BSP recorded in the version lock. " + review["results"]["diff"]])
        if review["host"]:
            lines.append("- Host test command — " + review["host"]["command"])
        for key, expected, reason in rows:
            status = "pending — " + reason if reason else "passed"
            lines.append(f"- {key} matched statically ({expected}). Host regression {status}.")
    lines.extend(["- Device behavior requires separate observations on the matching firmware.", ""])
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
