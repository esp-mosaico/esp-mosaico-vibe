#!/usr/bin/env python3
"""Summarize perf windows from the newest boot (plain-text iris logs or Gateway JSON).

Reads stdin from either:
  1. Plain text: `python3 mosaico.py iris logs --project <dir> --snapshot`
     (rejoins wrapped lines and keeps only the segment after the last uptime reset)
  2. Gateway JSON: `{"events": [{"boot_id": ..., "text": ...}, ...]}` or `[...]`
     (keeps only events matching the newest `boot_id`)

Usage:
  perf_windows.py [--prefix app] [list]      one line per window: fps, pipeline split, phases, state
  perf_windows.py [--prefix app] count       number of complete windows (min per phase if PHASES set)
  perf_windows.py [--prefix app] ab          A/B summary: mean fps per (mode, phase); drops first window
                                             after each switch. Env: PHASES=a,b  BASE=a
  perf_windows.py [--prefix app] lines TAG   print matching lines from the newest boot

Line formats (see references/measurement-and-gates.md; prefix defaults to TAG_PREFIX or "app"):
  <p>_perf: <fps> fps | build avg <us> us max <us> | wait avg <us> max <us> | commit avg <us> max <us> | step avg <us> | interval max <us> | ...
  <p>_perf: <fps> fps | tick avg <us> us max <us> us | ...
  <p>_gap: between ticks avg <us> ...
  <p>_phase:   <name>   <us> us/frame
  <p>_state: mode=<mode> ...
  <p>_ab: phase <name>
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import defaultdict

LOG_LINE_RE = re.compile(r"^(?:\x1b\[[0-9;]*m)?[IWEVD] \((\d+)\)")
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def compile_patterns(prefix: str) -> dict[str, re.Pattern[str]]:
    p = re.escape(prefix)
    return {
        "prod": re.compile(
            rf"{p}_perf: ([\d.]+) fps \| build avg (\d+) us max (\d+) \| wait avg (\d+) max (\d+) \| "
            rf"commit avg (\d+) max (\d+) \| step avg (\d+) \| interval max (\d+)"
        ),
        "sync": re.compile(rf"{p}_perf: ([\d.]+) fps \| tick avg (\d+) us max (\d+) us"),
        "gsp": re.compile(r"\bperf:\s*([\d.]+)\s+rendered\s+fps\b"),
        "phase": re.compile(rf"{p}_phase:\s+(.+?)\s+(\d+) us/frame"),
        "state": re.compile(rf"{p}_state: mode=(\S+)"),
        "gap": re.compile(rf"{p}_gap: between ticks avg (\d+)"),
        "ab": re.compile(rf"{p}_ab: phase (\S+)"),
    }


def _rejoin_and_last_boot_text(raw: str) -> list[str]:
    joined: list[str] = []
    for line in raw.splitlines():
        clean = ANSI_RE.sub("", line).rstrip("\r\n")
        if not clean:
            continue
        if LOG_LINE_RE.match(clean) or not joined:
            joined.append(clean)
        else:
            joined[-1] += clean

    last_start = 0
    prev_ts: int | None = None
    for idx, line in enumerate(joined):
        m = LOG_LINE_RE.match(line)
        if not m:
            continue
        ts = int(m.group(1))
        if prev_ts is not None and ts < prev_ts:
            last_start = idx
        prev_ts = ts
    return joined[last_start:]


def load_last_boot_lines(raw: str) -> list[str]:
    stripped = raw.lstrip()
    if stripped.startswith(("{", "[")):
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict) and isinstance(payload.get("events"), list):
            events = payload["events"]
        elif isinstance(payload, list):
            events = payload
        else:
            events = None
        if events is not None:
            boots = [e.get("boot_id") for e in events if isinstance(e, dict) and e.get("boot_id") is not None]
            last = boots[-1] if boots else None
            return [
                ANSI_RE.sub("", str(e.get("text", ""))).rstrip()
                for e in events
                if isinstance(e, dict) and (last is None or e.get("boot_id") == last)
            ]
    return _rejoin_and_last_boot_text(raw)


def parse_windows(lines: list[str], pats: dict[str, re.Pattern[str]]) -> list[dict]:
    rows: list[dict] = []
    cur: dict | None = None
    phase: str | None = None
    fresh = False
    for t in lines:
        m = pats["ab"].search(t)
        if m:
            phase, fresh, cur = m.group(1), True, None
            continue
        m = pats["prod"].search(t)
        if m:
            g = [float(x) for x in m.groups()]
            cur = {
                "kind": "prod",
                "fps": g[0],
                "build": g[1] / 1e3,
                "build_max": g[2] / 1e3,
                "wait": g[3] / 1e3,
                "commit": g[5] / 1e3,
                "step": g[7] / 1e3,
                "interval_max": g[8] / 1e3,
                "phase": phase,
                "first": fresh,
                "p": {},
            }
            fresh = False
            rows.append(cur)
            continue
        m = pats["sync"].search(t)
        if m:
            cur = {
                "kind": "sync",
                "fps": float(m.group(1)),
                "tick": int(m.group(2)) / 1e3,
                "phase": phase,
                "first": fresh,
                "p": {},
            }
            fresh = False
            rows.append(cur)
            continue
        m = pats["gsp"].search(t)
        if m:
            cur = {
                "kind": "gsp",
                "fps": float(m.group(1)),
                "mode": "gsp",
                "phase": phase,
                "first": fresh,
                "p": {},
            }
            fresh = False
            rows.append(cur)
            continue
        if cur is None:
            continue
        m = pats["phase"].search(t)
        if m:
            cur["p"][m.group(1).strip()] = int(m.group(2)) / 1e3
        m = pats["gap"].search(t)
        if m:
            cur["gap"] = int(m.group(1)) / 1e3
        m = pats["state"].search(t)
        if m:
            cur["mode"] = m.group(1)
    # Drop the first window of a boot when multiple windows exist (includes start-up work).
    trimmed = rows[1:] if len(rows) > 1 else rows
    return [r for r in trimmed if "mode" in r]


def parse_columns() -> list[tuple[str, str]]:
    spec = os.environ.get(
        "COLUMNS",
        "actor_prepare:prep,bands core0:bands0,bands core1:bands1,damage_copy:dcopy,overlay:ov",
    )
    out: list[tuple[str, str]] = []
    for item in spec.split(","):
        if ":" in item:
            name, label = item.split(":", 1)
            out.append((name, label))
    return out


def fmt(r: dict, columns: list[tuple[str, str]]) -> str:
    p = r["p"]
    phases = " ".join(f"{label} {p[name]:.1f}" for name, label in columns if name in p)
    if r["kind"] == "prod":
        head = (
            f"fps {r['fps']:4.1f} build {r['build']:5.1f} (max {r['build_max']:5.1f}) "
            f"wait {r['wait']:4.1f} commit {r['commit']:4.1f} step {r['step']:4.1f} "
            f"ivl_max {r['interval_max']:5.1f}"
        )
    elif r["kind"] == "gsp":
        head = f"fps {r['fps']:4.1f} (esp-gsp perf_log)"
    else:
        head = f"fps {r['fps']:4.1f} tick {r['tick']:5.1f} gap {r.get('gap', 0):4.1f}"
    tag = f"{r['phase']:9s} " if r.get("phase") else ""
    return f"{tag}{r['mode']:9s} {head} | {phases}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prefix", default=os.environ.get("TAG_PREFIX", "app"), help="Log tag prefix (default: TAG_PREFIX or app)")
    ap.add_argument("cmd", nargs="?", default="list", choices=["list", "count", "ab", "lines"])
    ap.add_argument("tag", nargs="?", help="Substring filter for 'lines'")
    args = ap.parse_args()

    lines = load_last_boot_lines(sys.stdin.read())
    if args.cmd == "lines":
        if not args.tag:
            ap.error("lines requires a TAG argument")
        for line in lines:
            if args.tag in line:
                print(line)
        return

    rows = parse_windows(lines, compile_patterns(args.prefix))
    if args.cmd == "count":
        if os.environ.get("PHASES"):
            wanted = [x for x in os.environ["PHASES"].split(",") if x]
            n: dict[str, int] = defaultdict(int)
            for r in rows:
                if not r["first"] and r["phase"] in wanted:
                    n[r["phase"]] += 1
            print(min((n[p] for p in wanted), default=0))
        else:
            print(len(rows))
        return

    if args.cmd == "ab":
        if not rows:
            print("perf_windows: no matching perf windows found in input.", file=sys.stderr)
            sys.exit(1)
        wanted = [x for x in os.environ.get("PHASES", "").split(",") if x] or None
        by: dict[tuple[str, str], list[float]] = defaultdict(list)
        for r in rows:
            if r["first"] or r["phase"] is None or (wanted and r["phase"] not in wanted):
                continue
            by[(r["mode"], r["phase"])].append(r["fps"])
        if not by:
            print("perf_windows: no A/B phase windows found in input.", file=sys.stderr)
            sys.exit(1)
        phases = wanted or sorted({k[1] for k in by})
        base_name = os.environ.get("BASE", phases[0] if phases else "")
        for mode in sorted({k[0] for k in by}):
            base = by.get((mode, base_name), [])
            fb = sum(base) / len(base) if base else None
            out = []
            for ph in phases:
                xs = by.get((mode, ph), [])
                if xs:
                    f = sum(xs) / len(xs)
                    rel = f" x{f / fb:.3f}" if fb else ""
                    out.append(f"{ph} {f:5.2f} (n={len(xs)}{rel})")
            print(f"{mode:9s} " + " | ".join(out))
        return

    if not rows:
        print(
            f"perf_windows: no matching '{args.prefix}_perf:' or 'perf: ... rendered fps' windows found in input.",
            file=sys.stderr,
        )
        sys.exit(1)
    columns = parse_columns()
    for r in rows:
        print(fmt(r, columns))


if __name__ == "__main__":
    main()
