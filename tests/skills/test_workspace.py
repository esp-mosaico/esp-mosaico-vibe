"""Offline checks for the tracked workspace, installed copies and portable assets."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest
import yaml
from PIL import Image

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".agents/skills"
RELEASE = SKILLS / "mosaico-ideas-release/scripts"
REVIEW = SKILLS / "mosaico-idea-review"
PACK = {"mosaico-demo-port", "mosaico-frame-perf", "mosaico-idea-review", "mosaico-ideas-release"}


def test_catalog_and_routes():
    index = (SKILLS / "README.md").read_text()
    rules = (ROOT / "AGENTS.md").read_text()
    assert (ROOT / "CLAUDE.md").read_text() == rules
    entries = subprocess.check_output(
        ["git", "ls-files", ".agents/skills/*/SKILL.md"], cwd=ROOT, text=True
    ).splitlines()
    assert entries
    assert set(re.findall(r"\]\(([^/]+)/SKILL.md\)", index)) == {Path(e).parts[2] for e in entries}
    for entry in entries:
        path = ROOT / entry
        head, metadata, body = path.read_text().split("---", 2)
        info = yaml.safe_load(metadata)
        assert not head.strip() and info["name"] == path.parent.name and info["description"].strip(), entry
        assert f"]({entry})" in rules, entry
        assert not re.search(r"\.\./(?:mosaico-|gsp-sim/|idf-low-noise-build/)", body), entry


def test_shared_mcp_endpoints():
    codex = tomllib.loads((ROOT / ".codex/config.toml").read_text())["mcp_servers"]
    expected = {name: server["url"] for name, server in codex.items()}
    assert expected
    for config in [".cursor/mcp.json", ".mcp.json"]:
        servers = json.loads((ROOT / config).read_text())["mcpServers"]
        assert {name: server["url"] for name, server in servers.items()} == expected


def test_public_skill_links():
    paths = [ROOT / "AGENTS.md", SKILLS / "README.md", *ROOT.glob("docs/ideas-release*.md")]
    for name in PACK | {"mosaico-idea-icons"}:
        paths.extend((SKILLS / name).rglob("*.md"))
    for path in paths:
        prose = re.sub(r"```.*?```|`[^`\n]*`", "", path.read_text(), flags=re.S)
        for link in re.findall(r"\]\(([^)\s]+)\)", prose):
            if link.startswith(("https:", "http:", "#", "mailto:")):
                continue
            target = (path.parent / link.split("#")[0]).resolve()
            assert target.is_relative_to(ROOT) and target.exists(), (path, link)


@pytest.mark.parametrize("flags", [[], ["--core-only"], ["--vibe-only", "--copy", "--codex-legacy"]])
def test_external_install(tmp_path, flags):
    env = dict(os.environ, HOME=str(tmp_path))
    cmd = ["bash", ROOT / "install_skills.sh", *flags]
    subprocess.run([*cmd, "--dry-run"], cwd=tmp_path, env=env, check=True)
    assert not (tmp_path / ".agents").exists()
    subprocess.run(cmd, cwd=tmp_path, env=env, check=True)
    expected = PACK if "--core-only" in flags else PACK | {"mosaico-idea-icons"}
    roots = [".agents", ".claude", ".gemini/config"]
    if "--codex-legacy" in flags:
        roots.append(".codex")
    for root in roots:
        folder = tmp_path / root / "skills"
        assert {d.name for d in folder.iterdir()} == expected
        for name in expected:
            assert (folder / name / "SKILL.md").read_bytes() == (SKILLS / name / "SKILL.md").read_bytes()
    scripts = tmp_path / ".agents/skills/mosaico-ideas-release/scripts"
    output = subprocess.check_output(
        [sys.executable, "-B", scripts / "delivery.py", "--root", str(tmp_path / "delivery"),
         "--slug", "probe", "prepare"],
        text=True, cwd=tmp_path, env=env)
    assert Path(json.loads(output)["delivery"]) == tmp_path / "delivery/probe"
    for name, script in [("mosaico-idea-review", "check_ui.py"), ("mosaico-ideas-release", "preflight.py")]:
        isolated = tmp_path / name
        (tmp_path / ".agents/skills" / name).rename(isolated)
        subprocess.run([sys.executable, "-B", isolated / "scripts" / script, "--help"],
                       cwd=tmp_path, env=env, check=True)


def test_language_fallback(tmp_path):
    host = Path(__file__).parent / "host"
    exe = tmp_path / "language"
    subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", host,
                    "-I", REVIEW / "assets/runtime", host / "language.c", "-o", exe], check=True)
    subprocess.run([exe], check=True)


def test_generated_icon_uses_utils(tmp_path):
    # Exercise the release tool through the same import path as its script entry point.
    cmd = [sys.executable, "-B", "-c",
           "import sys; sys.path.insert(0, sys.argv[1]); from ideas_release_tool import check_source_icon;"
           "from pathlib import Path; check_source_icon(Path.cwd(),sys.argv[2],sys.argv[3])", str(RELEASE)]
    source = tmp_path / "icon.png"
    Image.new("RGB", (256, 256)).save(source)
    env = dict(os.environ, MOSAICO_RELEASE_PYTHON=sys.executable)

    def accepts(name):
        return subprocess.run([*cmd, name, str(ROOT)], cwd=tmp_path, env=env).returncode == 0

    assert accepts(source.name)
    assert not accepts("../icon.png")
    source.write_text("version https://git-lfs.github.com/spec/v1")
    assert not accepts(source.name)
    Image.new("RGB", (64, 64)).save(source, save_all=True, append_images=[Image.new("RGB", (64, 64), "red")])
    assert not accepts(source.name)


def test_local_version_lock_and_custom_projects(tmp_path):
    def git(path, *args):
        return subprocess.check_output(["git", "-C", str(path), "-c", "user.name=Test",
                                        "-c", "user.email=test@example.org", "-c", "commit.gpgSign=false",
                                        *args], text=True).strip()

    def init(path):
        path.mkdir(parents=True, exist_ok=True)
        git(path, "init", "-q")
        git(path, "add", ".")
        git(path, "commit", "--allow-empty", "-qm", "fixture")
        return git(path, "rev-parse", "HEAD")

    idf = tmp_path / "idf"
    version = init(idf)
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "AGENTS.md").write_text(f"ESP-IDF at exactly `{version}`")
    (root / "mosaico.py").touch()
    (root / ".mosaico.json").write_text(json.dumps({"workspace": {"projects_dir": "apps"}}))
    init(root)
    for name in ("utils", "bsp"):
        path = root / "submodule" / f"esp-mosaico-{name}"
        if name == "utils":
            tools = path / "mosaico-tools"
            tools.mkdir(parents=True)
            (tools / "raylib-toolchain.json").write_text("{}")
        revision = init(path)
        git(root, "update-index", "--add", "--cacheinfo", f"160000,{revision},{path.relative_to(root)}")
    git(root, "commit", "-qm", "pin dependencies")
    app = root / "apps/demo"
    expected = init(app)
    lock = tmp_path / "versions.lock.json"
    common = ["--workspace", str(root), "--lock-file", str(lock)]
    record = [sys.executable, "-B", RELEASE / "refresh_references.py", *common]
    check = [sys.executable, "-B", RELEASE / "ideas_release_tool.py", "check-vibe",
             "--project", app, "--idf-path", idf, *common]
    subprocess.run(record, check=True)
    assert subprocess.run(record, capture_output=True).returncode != 0
    assert json.loads(subprocess.check_output(check))["commit"] == expected
    git(idf, "commit", "--allow-empty", "-qm", "drift")
    bad = subprocess.run(check, capture_output=True, text=True)
    assert bad.returncode and not json.loads(bad.stdout)["ok"]
