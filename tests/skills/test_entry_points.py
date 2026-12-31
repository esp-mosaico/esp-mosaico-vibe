"""Check local documentation against pinned dependencies without executing user tasks."""
import json
from pathlib import Path
import re
import runpy
import shlex
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".agents/skills"
DOCS = ROOT / "docs"
TOOLS = ROOT / "submodule/esp-mosaico-utils/mosaico-tools"


def test_documented_cli_examples_parse(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS / "tools"))
    from mosaico_cli.cli import build_parser

    parser = build_parser()
    files = [ROOT / "README.md", ROOT / "README_CN.md", *DOCS.glob("*.md"),
             *SKILLS.glob("*/SKILL.md")]
    parsed = set()
    for path in files:
        for line in path.read_text().splitlines():
            match = re.match(r"^\s*python3? (?:\.\./\.\./)?mosaico\.py (.+)$", line)
            if not match:
                continue
            args = shlex.split(match[1], comments=True)
            # Supply representative values for typed documentation placeholders.
            args = ["00000000-0000-4000-8000-000000000001"
                    if value in ("<ID>", "<operation-id>") else value for value in args]
            try:
                parser.parse_args(args)
            except SystemExit:
                pytest.fail(f"{path}: invalid CLI example: {line}")
            parsed.add(tuple(args[:2]))
    assert {("project", "sim"), ("game", "sim"), ("project", "package"), ("project", "validate"),
            ("project", "release-check"),
            ("iris", "system-update")} <= parsed


def test_gsp_preview_entry():
    help_text = subprocess.check_output(
        [sys.executable, "mosaico.py", "project", "sim", "--help"], cwd=ROOT, text=True)
    assert all(flag in help_text for flag in ("--interactive", "--headless", "--duration"))
    assert "project sim --project" in (DOCS / "project-init.md").read_text()


def test_bsp_discovery():
    index = ROOT / "submodule/esp-mosaico-bsp/README.md"
    assert index.is_file()
    assert "submodule/esp-mosaico-bsp/README.md" in (DOCS / "hardware-integration.md").read_text()


def test_agent_metadata_and_external_references():
    files = subprocess.check_output(
        ["git", "ls-files", ".agents/skills"], cwd=ROOT, text=True).splitlines()
    for name in files:
        path = ROOT / name
        if name.endswith("/agents/openai.yaml"):
            metadata = yaml.safe_load(path.read_text())["interface"]
            assert metadata["display_name"] and metadata["short_description"], name
            if "default_prompt" in metadata:
                assert "$" + path.parents[1].name in metadata["default_prompt"], name
        if path.suffix == ".md":
            text = path.read_text()
            for obsolete in ("common_components/esp_iris/", "esp-gsp/tools/sim_bridge/rpc_client.py"):
                assert obsolete not in text, (name, obsolete)
            for ref in re.findall(r"`(submodule/esp-mosaico-utils/[\w./-]+)`", text):
                assert (ROOT / ref).exists(), (name, ref)


def test_upstream_links_match_gitlinks():
    pattern = re.compile(
        r"https://github.com/esp-mosaico/(esp-mosaico-(?:utils|bsp))/(?:tree|blob)/"
        r"([a-f0-9]{40})(/[^)#\s]*)?"
    )
    page = "README.md"
    matches = pattern.findall((DOCS / page).read_text())
    assert {repo for repo, _, _ in matches} == {"esp-mosaico-utils", "esp-mosaico-bsp"}
    for repo, revision, relative in matches:
        source = ROOT / "submodule" / repo
        pin = subprocess.check_output(
            ["git", "rev-parse", f"HEAD:submodule/{repo}"], cwd=ROOT, text=True
        ).strip()
        assert revision == pin, (page, repo, revision, pin)
        if (source / ".git").exists():
            actual = subprocess.check_output(
                ["git", "-C", str(source), "--git-dir=.git", "rev-parse", "HEAD"], text=True
            ).strip()
            assert actual == pin, (repo, actual, pin)
            target = (source / relative.lstrip("/")).resolve()
            assert target.is_relative_to(source) and target.exists(), (page, target)


def test_engine_reading_list_with_local_fixture(tmp_path):
    check = runpy.run_path(str(Path(__file__).with_name("check_engine_docs.py")))["check"]
    pin = json.loads((TOOLS / "raylib-toolchain.json").read_bytes())
    prepared = dict(toolchain=str(tmp_path), revision=pin["revision"])
    for name in ("API.md", "examples/README.md", "docs/game-development.CN.md",
                 "docs/game-development.EN.md"):
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    check(prepared)
    (tmp_path / "API.md").unlink()
    with pytest.raises(ValueError, match="API"):
        check(prepared)
    with pytest.raises(ValueError, match="revision"):
        check(dict(prepared, revision="outdated"))


def test_documented_product_calls_have_public_declarations():
    """Look up inline C calls without prescribing which hardware the guides must cover."""
    files = subprocess.check_output(
        ["git", "ls-files", "AGENTS.md", "projects/AGENTS.md", "docs/*.md",
         ".agents/skills/*.md"], cwd=ROOT, text=True
    ).splitlines()
    call = re.compile(r"`((?:bsp|mosaico|iris_ota_support)_[a-z0-9_]+)\(")
    references = {}
    for name in files:
        for symbol in call.findall((ROOT / name).read_text(encoding="utf-8")):
            references.setdefault(symbol, []).append(name)

    components = (
        ROOT / "submodule/esp-mosaico-bsp/components",
        TOOLS / "components",
        TOOLS.parent / "ESP-Iris/components",
    )
    declarations = set()
    for directory in components:
        for header in directory.glob("*/include/**/*.h"):
            source = header.read_text(encoding="utf-8", errors="replace")
            source = re.sub(r"/\*.*?\*/|//[^\n]*", "", source, flags=re.S)
            declarations.update(re.findall(r"\b(\w+)\s*\(", source))
    missing = {symbol: pages for symbol, pages in references.items() if symbol not in declarations}
    assert not missing, missing


def test_settings_plan_from_workspace_before_scaffolding(tmp_path):
    result = subprocess.run(
        [sys.executable, ROOT / "mosaico.py", "--workspace", ROOT, "project", "settings-plan",
         "--app-type", "clock", "--locale", "es", "--locale", "en", "--json"],
        cwd=tmp_path, capture_output=True, text=True, check=True,
    )
    plan = json.loads(result.stdout)
    assert plan["entry"] == "swipe-down"
    assert plan["language"] == "settings/app-language"
    assert plan["surface"] == "language-sheet"
    assert not any(tmp_path.iterdir())
