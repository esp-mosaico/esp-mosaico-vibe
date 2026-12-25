"""Prepare a blind routing exercise or score a model response, without executing tasks."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[2]


def inputs(root):
    cases = yaml.safe_load((root / "tests/skills/routing.yaml").read_text(encoding="utf-8"))
    catalog = {}
    paths = subprocess.check_output(
        ["git", "ls-files", ".agents/skills/*/SKILL.md"], cwd=root, text=True)
    for relative in paths.splitlines():
        path = root / relative
        info = yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])
        catalog[info["name"]] = info["description"].strip()
    rules = (root / "AGENTS.md").read_text(encoding="utf-8")
    prompt = """Classify the following independent requests for ESP-Mosaico Vibe.
This is a routing evaluation only. Do not use tools, inspect files, or perform any request.
Use only these rules and the skill descriptions. Choose one primary skill per request,
then additional skills required for this task in also. Exclude the primary from also.
Give a brief boundary describing what to do and where to stop.
Return only a JSON array in input order. Each item must have exactly these fields:
{"id":1,"primary":"skill name","also":[],"boundary":"short phrase"}

Workspace rules:
""" + rules + "\nCatalog:\n" + json.dumps(catalog, ensure_ascii=False, indent=2)
    tasks = [dict(id=i, prompt=c["prompt"]) for i, c in enumerate(cases, 1)]
    prompt += "\nRequests:\n" + json.dumps(tasks, ensure_ascii=False, indent=2) + "\n"
    return prompt, catalog, cases


def score(root, response):
    prompt, catalog, cases = inputs(root)
    rows = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", response.strip()))
    if not isinstance(rows, list) or len(rows) != len(cases):
        raise ValueError("Expected one response per case")
    misses = []
    primary_hits = required_hits = exact_hits = 0
    for i, (case, row) in enumerate(zip(cases, rows), 1):
        if (not isinstance(row, dict) or set(row) != {"id", "primary", "also", "boundary"}
                or type(row["id"]) is not int or row["id"] != i
                or not isinstance(row["primary"], str)
                or row["primary"] not in catalog or not isinstance(row["also"], list)
                or not isinstance(row["boundary"], str) or not row["boundary"].strip()):
            raise ValueError(f"Invalid response at case {i}")
        if not all(isinstance(name, str) for name in row["also"]):
            raise ValueError(f"Invalid skill name at case {i}")
        also = set(row["also"])
        if len(also) != len(row["also"]) or row["primary"] in also or not also <= catalog.keys():
            raise ValueError(f"Invalid additional skills at case {i}")
        expected = set(case.get("also", []))
        primary = case["primary"] == row["primary"]
        primary_hits += primary
        required_hits += primary and expected <= also
        exact_hits += primary and expected == also
        if not primary or expected != also:
            misses.append(dict(id=i, expected=case["primary"], selected=row["primary"],
                               missing=sorted(expected - also), extra=sorted(also - expected)))
    return dict(prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(), total=len(cases),
                primary=primary_hits, required=required_hits, exact=exact_hits, differences=misses)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--response", type=Path, help="Score a JSON response instead of printing the prompt")
    args = parser.parse_args()
    if args.response:
        print(json.dumps(score(ROOT, args.response.read_text(encoding="utf-8")), indent=2))
    else:
        print(inputs(ROOT)[0], end="")
