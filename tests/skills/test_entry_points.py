"""Check local documentation against pinned dependencies without running commands."""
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
            match = re.match(r"^\s*python3? mosaico\.py (.+)$", line)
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
    assert {("project", "sim"), ("game", "sim"), ("project", "upload"),
            ("iris", "system-update")} <= parsed


def test_gsp_modes_and_manifests(monkeypatch):
    sim = json.loads((TOOLS / "gsp-toolchain.json").read_bytes())["sim"]
    template = TOOLS / "templates/hello_world/main/idf_component.yml"
    assert yaml.safe_load(template.read_text())["dependencies"]["espressif/esp-gsp"] == f"=={sim}"
    assert (TOOLS / ".gspc_version").read_text().strip()
    monkeypatch.setattr(sys, "path", sys.path.copy())
    use_backend = runpy.run_path(str(TOOLS / "tools/gsp-sim/run.py"))["requests_sim_bridge"]
    settings = dict(scene=Path("main.json"), pc=Path("host"), scene_only=False,
                    dump_ppm=None, extra=[], frames=None, fps=None)
    assert use_backend(**settings)
    for override in ({"scene_only": True}, {"dump_ppm": Path("out.ppm")}, {"frames": 1}, {"fps": 30}):
        assert not use_backend(**{**settings, **override})
    for page in [SKILLS / "gsp-sim/SKILL.md", DOCS / "project-init.md", DOCS / "project-init_CN.md"]:
        for flag in ("--scene", "--scene-only", "--dump-ppm", "--frames", "--fps"):
            assert f"`{flag}`" in page.read_text(), (page, flag)


def test_bsp_example_navigation():
    bsp = ROOT / "submodule/esp-mosaico-bsp"
    if not (bsp / "README.md").is_file():
        pytest.skip("Initialize the pinned BSP to check examples")
    api = {"bsp_motor_set_strength", "mosaico_nand_storage"}
    for page in ("hardware-integration.md", "hardware-integration_CN.md"):
        table = (DOCS / page).read_text().split("## ")[1]
        examples = set(re.findall(r"`([a-z0-9_]+)`", table)) - api
        assert examples
        for name in examples:
            assert (bsp / "examples" / name / "README.md").is_file(), (page, name)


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
    for folder in (ROOT, DOCS):
        for page in ("README.md", "README_CN.md"):
            matches = pattern.findall((folder / page).read_text())
            assert {repo for repo, _, _ in matches} == {"esp-mosaico-utils", "esp-mosaico-bsp"}
            for repo, revision, relative in matches:
                source = ROOT / "submodule" / repo
                pin = subprocess.check_output(
                    ["git", "rev-parse", f"HEAD:submodule/{repo}"], cwd=ROOT, text=True
                ).strip()
                assert revision == pin, (page, repo, revision, pin)
                if (source / ".git").exists():
                    target = (source / relative.lstrip("/")).resolve()
                    assert target.is_relative_to(source) and target.exists(), (page, target)


def test_engine_reading_list_with_local_fixture(tmp_path):
    check = runpy.run_path(str(Path(__file__).with_name("check_engine_docs.py")))["check"]
    pin = json.loads((TOOLS / "raylib-toolchain.json").read_bytes())
    prepared = dict(toolchain=str(tmp_path), revision=pin["revision"])
    for name in ("API.md", "examples/README.md", "host/README.md", "docs/custom-api.CN.md",
                 "docs/scene-ui.CN.md", "docs/game-development.CN.md", "docs/game-development.EN.md",
                 "docs/reference-designs.CN.md", "docs/reference-designs.EN.md"):
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    check(prepared)
    (tmp_path / "docs/scene-ui.CN.md").unlink()
    with pytest.raises(ValueError, match="scene-ui"):
        check(prepared)
    with pytest.raises(ValueError, match="revision"):
        check(dict(prepared, revision="outdated"))
