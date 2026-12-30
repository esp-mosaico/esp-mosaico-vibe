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
PACK = {
    "mosaico-app-settings", "mosaico-demo-port", "mosaico-frame-perf",
    "mosaico-idea-review", "mosaico-ideas-release",
}


def test_catalog_and_routes():
    index = (SKILLS / "README.md").read_text()
    rules = (ROOT / "AGENTS.md").read_text()
    entry = ROOT / "CLAUDE.md"
    assert not entry.is_symlink() and entry.read_text().strip() == "@AGENTS.md"
    assert rules.strip()
    entries = subprocess.check_output(
        ["git", "ls-files", ".agents/skills/*/SKILL.md"], cwd=ROOT, text=True
    ).splitlines()
    assert entries
    assert set(re.findall(r"\]\(([^/]+)/SKILL.md\)", index)) == {Path(e).parts[2] for e in entries}
    for entry in entries:
        path = ROOT / entry
        head, metadata, _ = path.read_text().split("---", 2)
        info = yaml.safe_load(metadata)
        assert not head.strip() and info["name"] == path.parent.name and info["description"].strip(), entry
        assert f"]({entry})" in rules, entry



def test_skills_do_not_depend_on_peers():
    # Include metadata, references, code and example assets, not only Markdown links.
    paths = subprocess.check_output(
        ["git", "ls-files", ".agents/skills"], cwd=ROOT, text=True
    ).splitlines()
    names = {Path(p).parent.name for p in paths if p.endswith("/SKILL.md")}
    for rel in paths:
        path = Path(rel)
        owner = path.parts[2]
        if owner not in names:
            continue
        raw = (ROOT / path).read_bytes()
        if b"\0" in raw:
            continue
        text = raw.decode("utf-8")
        # A Utils tool can share a name with a workspace skill.
        text = re.sub(r"submodule/esp-mosaico-utils/mosaico-tools/tools/[a-z0-9-]+/", "", text)
        for peer in names - {owner}:
            assert not re.search(rf"(?<![\w-]){re.escape(peer)}(?![\w-])", text), (rel, peer)


def test_shared_mcp_endpoints():
    codex = tomllib.loads((ROOT / ".codex/config.toml").read_text())["mcp_servers"]
    expected = {name: server["url"] for name, server in codex.items()}
    assert expected
    for config in [".cursor/mcp.json", ".mcp.json"]:
        servers = json.loads((ROOT / config).read_text())["mcpServers"]
        assert {name: server["url"] for name, server in servers.items()} == expected


def test_public_skill_links():
    paths = [ROOT / "AGENTS.md", ROOT / "projects/AGENTS.md", SKILLS / "README.md"]
    for topic in ("README", "ideas-release", "localization", "hardware-integration"):
        paths.extend(ROOT.glob(f"docs/{topic}*.md"))
    paths.extend((SKILLS / "mosaico-ui/references").glob("*.md"))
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
    (idf / "tools").mkdir(parents=True)
    (idf / "tools/idf.py").write_text("# idf stub\n")
    (idf / "CMakeLists.txt").write_text("# idf root\n")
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
    def app_fixture(path):
        path.mkdir(parents=True)
        (path / "CMakeLists.txt").write_text("project(demo)")
        (path / ".gitignore").write_text("/build/\n")
        revision = init(path)
        build = path / "build"
        build.mkdir()
        components = [root / "submodule/esp-mosaico-utils/mosaico-tools/components/esp_mosaico_app_recovery",
                      root / "submodule/esp-mosaico-bsp/components/esp-mosaico-bsp"]
        for component in components:
            component.mkdir(exist_ok=True, parents=True)
        (build / "project_description.json").write_text(json.dumps({
            "target": "esp32s31", "project_path": str(path), "build_dir": str(build),
            "idf_path": str(idf), "build_component_paths": list(map(str, components)),
        }))
        return revision

    app = root / "apps/demo"
    expected = app_fixture(app)
    lock = tmp_path / "versions.lock.json"
    common = ["--workspace", str(root), "--lock-file", str(lock)]
    record = [sys.executable, "-B", RELEASE / "refresh_references.py", *common]
    check = [sys.executable, "-B", RELEASE / "ideas_release_tool.py", "check-vibe",
             "--project", app, "--idf-path", idf, *common]
    subprocess.run(record, check=True)
    assert subprocess.run(record, capture_output=True).returncode != 0
    res_ws = json.loads(subprocess.check_output(check))
    assert res_ws["commit"] == expected and res_ws["dependency_mode"] == "workspace"

    # Standalone project consuming external locked Vibe workspace (e.g. Hello Mosaico) passes check-vibe.
    standalone = tmp_path / "mosaico-idea-hello"
    standalone_rev = app_fixture(standalone)
    out_standalone = json.loads(subprocess.check_output([
        sys.executable, "-B", RELEASE / "ideas_release_tool.py", "check-vibe",
        "--project", standalone, "--idf-path", idf, *common,
    ]))
    assert out_standalone["ok"] is True
    assert out_standalone["commit"] == standalone_rev
    assert out_standalone["dependency_mode"] == "standalone-external-vibe"

    assert out_standalone["build_roots"]["utils"] == str(root / "submodule/esp-mosaico-utils")
    # An empty repository or a different app's build cannot prove the selected dependencies.
    empty = tmp_path / "empty-app"
    init(empty)
    for target, extra in [(empty, []), (standalone, ["--build-dir", app / "build"])]:
        invalid = subprocess.run([*check, "--project", target, *extra], capture_output=True, text=True)
        assert invalid.returncode and not json.loads(invalid.stdout)["ok"]

    # Drifted external --utils-root override is rejected.
    bad_utils = tmp_path / "drifted-utils"
    init(bad_utils)
    bad_ext = subprocess.run([
        sys.executable, "-B", RELEASE / "ideas_release_tool.py", "check-vibe",
        "--project", standalone, "--idf-path", idf, "--utils-root", bad_utils, *common,
    ], capture_output=True, text=True)
    assert bad_ext.returncode and not json.loads(bad_ext.stdout)["ok"]

    # The built path must be verified even when the caller has not supplied an override.
    description = standalone / "build/project_description.json"
    original = description.read_text()
    changed = json.loads(original)
    wrong = bad_utils / "mosaico-tools/components/esp_mosaico_app_recovery"
    wrong.mkdir(parents=True)
    changed["build_component_paths"][0] = str(wrong)
    description.write_text(json.dumps(changed))
    drift = subprocess.run([*check, "--project", standalone], capture_output=True, text=True)
    assert drift.returncode and "utils build revision" in drift.stdout
    description.write_text(original)

    # Metadata-only IDF checkout (missing tools/idf.py / CMakeLists.txt) is rejected even if HEAD matches.
    empty_idf = tmp_path / "empty-idf"
    subprocess.run(["git", "clone", "-q", "--no-checkout", str(idf), str(empty_idf)], check=True)
    bad_idf = subprocess.run([
        sys.executable, "-B", RELEASE / "ideas_release_tool.py", "check-vibe",
        "--project", standalone, "--idf-path", empty_idf, *common,
    ], capture_output=True, text=True)
    assert bad_idf.returncode and not json.loads(bad_idf.stdout)["ok"]

    # Default projects_dir fallback when .mosaico.json omits workspace.projects_dir.
    (root / ".mosaico.json").write_text("{}")
    git(root, "commit", "-qam", "omit projects_dir")
    default_app = root / "projects/demo_default"
    default_rev = app_fixture(default_app)
    lock_default = tmp_path / "versions-default.lock.json"
    subprocess.run([sys.executable, "-B", RELEASE / "refresh_references.py",
                    "--workspace", str(root), "--lock-file", str(lock_default)], check=True)
    out_default = subprocess.check_output([
        sys.executable, "-B", RELEASE / "ideas_release_tool.py", "check-vibe",
        "--project", default_app, "--idf-path", idf,
        "--workspace", str(root), "--lock-file", str(lock_default),
    ])
    assert json.loads(out_default)["commit"] == default_rev
    git(idf, "commit", "--allow-empty", "-qm", "drift")
    bad = subprocess.run([
        sys.executable, "-B", RELEASE / "ideas_release_tool.py", "check-vibe",
        "--project", default_app, "--idf-path", idf,
        "--workspace", str(root), "--lock-file", str(lock_default),
    ], capture_output=True, text=True)
    assert bad.returncode and not json.loads(bad.stdout)["ok"]


def test_inspect_fw_rejects_missing_partition_table(tmp_path):
    import zipfile

    bundle = tmp_path / "broken.irisfw"
    manifest = {
        "schema": 1,
        "release": "0.1.0",
        "chip_id": 32,
        "flash_size": 16 * 1024 * 1024,
        "components": [
            {"kind": "partition_table", "file": "partition-table.bin", "target_offset": 0x8000, "size": 4096},
            {"kind": "application", "file": "app.bin", "target_offset": 0x210000, "size": 16},
        ],
    }
    with zipfile.ZipFile(bundle, "w") as zf:
        zf.writestr("manifest.json", json.dumps(manifest))
        zf.writestr("app.bin", b"\x00" * 16)
    proc = subprocess.run(
        [sys.executable, "-B", RELEASE / "ideas_release_tool.py", "inspect-fw",
         "--project", tmp_path, "--bundle", bundle, "--workspace", ROOT],
        env=dict(os.environ, MOSAICO_RELEASE_PYTHON=sys.executable),
        capture_output=True, text=True,
    )
    assert proc.returncode != 0
    assert not proc.stdout.strip() or json.loads(proc.stdout).get("ok") is not True


def test_upload_accepts_official_app_irisfw_zip(tmp_path):
    import zipfile

    # Build a minimal mock Agent-API mosaico.py (offline, no network).
    tools = tmp_path / "mock_tools"
    (tools / "tools/mosaico_cli").mkdir(parents=True)
    (tools / "mosaico-ideas.schema.json").write_text('{"properties": {"category_id": {}}}')
    (tools / "tools/mosaico_cli/platform_upload.py").write_text('ENDPOINT = "/agent/projects"\n')
    mock_cli = tools / "mosaico.py"
    mock_cli.write_text(
        "import hashlib, json, sys\n"
        "args = sys.argv[1:]\n"
        "if args[:1] == ['--workspace']:\n"
        "    args = args[2:]\n"
        "if args[:2] == ['project', 'validate']:\n"
        "    print(json.dumps({'status': 'valid', 'listing': {'blockers': []}, 'version': '0.1.0', 'sha256': hashlib.sha256(open(args[2],'rb').read()).hexdigest(), 'files': 2}))\n"
        "elif args[:2] == ['project', 'upload']:\n"
        "    print(json.dumps({'ok': True, 'draft_id': 'mock-123', 'status': 'draft'}))\n"
        "else:\n"
        "    sys.exit(2)\n"
    )
    pkg = tmp_path / "official.zip"
    with zipfile.ZipFile(pkg, "w") as zf:
        zf.writestr("manifest.json", json.dumps({"project": {"category_id": 1}, "firmware": {"path": "firmware/app.irisfw"}}))
        zf.writestr("firmware/app.irisfw", b"dummy")
    env = dict(os.environ, MOSAICO_RELEASE_PYTHON=sys.executable)
    cmd = [sys.executable, "-B", RELEASE / "ideas_release_tool.py", "upload",
           "--project", tmp_path, "--package", pkg, "--create", "--cli", mock_cli]
    preview = json.loads(subprocess.check_output([*cmd, "--preview"], env=env))
    proc = subprocess.run(
        [*cmd, "--yes", "--preview-id", preview["preview_id"]],
        env=env, capture_output=True, text=True, check=True,
    )
    out = json.loads(proc.stdout)
    assert out["ok"] is True and out["firmware_entry"] == "firmware/app.irisfw"


def test_audit_repo_ignores_submodules(tmp_path):
    proj = tmp_path / "app"
    proj.mkdir()
    subprocess.run(["git", "-C", str(proj), "init", "-q"], check=True)
    (proj / "README.md").write_text(
        "| Supported Targets | ESP32-S31 |\n| --- | --- |\n\n* [中文版](./README_CN.md)\n\n# Demo App\n"
    )
    (proj / "README_CN.md").write_text(
        "| 支持的芯片 | ESP32-S31 |\n| --- | --- |\n\n* [English Version](./README.md)\n\n# 示例应用\n"
    )
    (proj / "LICENSE").write_text("Apache License 2.0\n")
    # Simulate an initialized upstream submodule containing a broken Markdown link.
    sub = proj / "submodule/esp-mosaico-utils"
    sub.mkdir(parents=True)
    subprocess.run(["git", "-C", str(sub), "init", "-q"], check=True)
    (sub / "broken.md").write_text("# Upstream\n\nSee [missing](./does-not-exist.md).\n")
    proc = subprocess.run(
        [sys.executable, "-B", RELEASE / "ideas_release_tool.py", "audit-repo",
         "--project", proj, "--workspace", ROOT],
        capture_output=True, text=True,
    )
    out = json.loads(proc.stdout)
    assert proc.returncode == 0, out
    assert out["markdown_files_checked"] == 2


def test_audit_repo_recognizes_extensionless_font_license(tmp_path):
    import shutil

    proj = tmp_path / "app"
    font_dir = proj / "components/app_hello/ui/fonts"
    font_dir.mkdir(parents=True)
    comp = proj / "components/app_hello"
    (comp / "CMakeLists.txt").write_text("idf_component_register()\n", encoding="utf-8")
    (comp / "idf_component.yml").write_text("version: 0.1.0\n", encoding="utf-8")
    (comp / "README.md").write_text("# app_hello\n", encoding="utf-8")
    (proj / "README.md").write_text(
        "| Supported Targets | ESP32-S31 |\n| --- | --- |\n\n* [中文版](./README_CN.md)\n\n# Demo App\n",
        encoding="utf-8",
    )
    (proj / "README_CN.md").write_text(
        "| 支持的芯片 | ESP32-S31 |\n| --- | --- |\n\n* [English Version](./README.md)\n\n# 示例应用\n",
        encoding="utf-8",
    )
    (proj / "LICENSE").write_text("Apache License 2.0\n", encoding="utf-8")
    template_fonts = (
        ROOT / "submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/components/app_hello/ui/fonts"
    )
    shutil.copy2(template_fonts / "DejaVuSans.ttf", font_dir / "DejaVuSans.ttf")
    shutil.copy2(template_fonts / "LICENSE", font_dir / "LICENSE")
    subprocess.run(["git", "-C", str(proj), "init", "-q"], check=True)

    def review():
        result = subprocess.check_output(
            [sys.executable, "-B", RELEASE / "ideas_release_tool.py", "audit-repo",
             "--project", proj, "--workspace", ROOT],
            env=dict(os.environ, MOSAICO_RELEASE_PYTHON=sys.executable), text=True)
        return json.loads(result)["review"]

    (font_dir / "LICENSE.png").write_bytes(b"not a license")
    assert not any("no OFL/font license" in msg or "appears truncated" in msg for msg in review())
    (font_dir / "OFL.txt").write_text("SIL Open Font License")
    assert any("OFL.txt appears truncated" in msg for msg in review())
    (font_dir / "LICENSE").unlink()
    (font_dir / "OFL.txt").unlink()
    assert any("no OFL/font license" in msg for msg in review())


def test_preflight_requirement_without_packaging():
    script = (
        "import sys; sys.modules['packaging'] = None; "
        "sys.path.insert(0, sys.argv[1]); "
        "import preflight, ideas_release_tool as rel; "
        "pkgs = {'Pillow': '11.2.1', 'freetype-py': '2.5.1', 'jsonschema': '4.23.0', "
        "'markdown-it-py': '3.0.0', 'fonttools': '4.56.0', 'cryptography': '44.0.0'}; "
        "assert all(preflight.requirement_satisfied(d, pkgs)[2] for d in rel.UV_DEPS); "
        "assert not preflight.requirement_satisfied('Pillow>=10.4,<12', {'Pillow': '12.0.0'})[2]; "
        "assert not preflight.requirement_satisfied('Pillow>=10.4,<12', {'Pillow': '10.3.9'})[2]"
    )
    subprocess.run([sys.executable, "-B", "-c", script, str(RELEASE)], check=True)


def test_installed_detect_cli_and_upgrade_lifecycle(tmp_path):
    env = dict(os.environ, HOME=str(tmp_path))
    env.pop("ESP_MOSAICO_VIBE", None)
    env.pop("MOSAICO_TOOLS_CLI", None)

    # Simulate a legacy installation without manifests + deprecated split skill directory.
    legacy_master = tmp_path / ".agents/skills"
    legacy_master.mkdir(parents=True)
    for name in PACK | {"mosaico-idea-icons"}:
        (legacy_master / name).mkdir()
        (legacy_master / name / "SKILL.md").write_text("# legacy old version\n")
    (legacy_master / "mosaico-idea-review-release").mkdir()
    (legacy_master / "mosaico-idea-review-release/SKILL.md").write_text("# deprecated\n")

    chk = subprocess.run(["bash", ROOT / "install_skills.sh", "--check"], cwd=tmp_path, env=env,
                         capture_output=True, text=True)
    assert chk.returncode != 0
    assert "legacy" in chk.stdout and "LEGACY:" in chk.stdout

    # A legacy directory could contain customer edits. This applies to client copies too.
    client = tmp_path / ".claude/skills/mosaico-demo-port"
    client.mkdir(parents=True)
    (client / "notes.txt").write_text("custom")
    for flags in ([], ["--update"]):
        result = subprocess.run(["bash", ROOT / "install_skills.sh", *flags], cwd=tmp_path, env=env,
                                capture_output=True, text=True, check=True)
        assert "PRESERVED master (legacy)" in result.stdout
        assert (client / "notes.txt").read_text() == "custom"
        assert (legacy_master / "mosaico-demo-port/SKILL.md").read_text() == "# legacy old version\n"

    subprocess.run(["bash", ROOT / "install_skills.sh", "--force"], cwd=tmp_path, env=env, check=True)
    assert (legacy_master / "mosaico-ideas-release/.mosaico-install.json").is_file()

    # Installed copy outside workspace locates official CLI via .mosaico-source-root without --workspace.
    isolated_proj = tmp_path / "external_app"
    isolated_proj.mkdir()
    installed_tool = legacy_master / "mosaico-ideas-release/scripts/ideas_release_tool.py"
    det = json.loads(subprocess.check_output(
        [sys.executable, "-B", installed_tool, "detect-cli", "--project", isolated_proj],
        cwd=isolated_proj, env=env, text=True,
    ))
    assert det["ok"] is True and Path(det["workspace"]).resolve() == ROOT.resolve()

    # Local user edits are preserved by --update and only overwritten with --force.
    edited = legacy_master / "mosaico-demo-port/SKILL.md"
    edited.write_text(edited.read_text() + "\n<!-- user local edit -->\n")
    upd2 = subprocess.run(["bash", ROOT / "install_skills.sh", "--update"], cwd=tmp_path, env=env,
                          capture_output=True, text=True, check=True)
    assert "PRESERVED master (modified)" in upd2.stdout and "user local edit" in edited.read_text()
    subprocess.run(["bash", ROOT / "install_skills.sh", "--force"], cwd=tmp_path, env=env, check=True)
    assert "user local edit" not in edited.read_text()


def test_public_skills_hygiene_and_file_size():
    banned = re.compile(
        r"\b(?:fangya|cloudling|signal_lab|cloudpet)\b|maker_spark|\b(?:fy|FY)_[A-Za-z0-9_]+|v0\.3\.0\+",
        re.I,
    )
    for path in SKILLS.rglob("*"):
        if not path.is_file() or "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert not banned.search(text), f"Internal codename or legacy marker in {path.relative_to(ROOT)}"
        if path.suffix in {".py", ".c", ".h", ".S", ".sh"}:
            assert len(text.splitlines()) <= 1500, f"Source file exceeds 1500 lines: {path.relative_to(ROOT)}"


def test_install_mode_and_source_move(tmp_path):
    import shutil
    checkout = tmp_path / "original"
    shutil.copytree(SKILLS, checkout / ".agents/skills")
    shutil.copy(ROOT / "install_skills.sh", checkout)
    home = tmp_path / "home"

    def run(*args, status=0):
        result = subprocess.run(["bash", checkout / "install_skills.sh", *args],
                                env=dict(os.environ, HOME=str(home)), capture_output=True, text=True)
        assert result.returncode == status, result.stdout + result.stderr

    run()
    link = home / ".claude/skills/mosaico-ideas-release"
    assert link.is_symlink()
    checkout = checkout.rename(tmp_path / "moved checkout")
    run("--check", status=1)
    run("--update")
    assert (link / ".mosaico-source-root").read_text().strip() == checkout.as_posix()
    run("--check", "--copy", status=1)
    run("--copy", "--update")
    run("--copy", "--check")
    assert not link.is_symlink()
    run("--check", status=1)
    run("--update")
    assert link.is_symlink()


def test_selective_install_and_isolated_links(tmp_path):
    env = dict(os.environ, HOME=str(tmp_path))
    cmd = ["bash", ROOT / "install_skills.sh"]
    names = subprocess.check_output([*cmd, "--list"], env=env, text=True).splitlines()
    assert set(names) == {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
    for flags in (["--skill"], ["--skill", "../other"], ["--skill", "missing"],
                  ["--skill", "mosaico-ui", "--core-only"]):
        assert subprocess.run([*cmd, *flags], env=env).returncode == 2
    assert not (tmp_path / ".agents").exists()
    selected = ["mosaico-ui", "mosaico-power"]
    args = [*cmd, "--copy", "--skill", selected[0], "--skill", selected[1], "--skill", selected[0]]
    subprocess.run(args, env=env, check=True)
    subprocess.run([*args, "--check"], env=env, check=True)
    folder = tmp_path / ".claude/skills"
    assert {p.name for p in folder.iterdir()} == set(selected)
    for name in names:
        base = (folder if name in selected else SKILLS) / name
        for doc in base.rglob("*.md"):
            prose = re.sub(r"```.*?```|`[^`\n]*`", "", doc.read_text(), flags=re.S)
            for link in re.findall(r"\]\(([^)\s]+)\)", prose):
                if link.startswith(("https:", "http:", "#", "mailto:")):
                    continue
                target = (doc.parent / link.split("#")[0]).resolve()
                assert target.is_relative_to(base) and target.exists(), (doc, link)


@pytest.mark.parametrize("name,reference", [
    ("mosaico-app-settings", "references/setup-ui.md"),
    ("mosaico-idea-review", "references/review-checks.md"),
    ("mosaico-demo-port", "references/platform-mapping.md"),
    ("mosaico-ui", "references/interaction-audit.md"),
    ("mosaico-game-development", None),
])
def test_settings_guidance_in_standalone_copy(tmp_path, name, reference):
    env = dict(os.environ, HOME=str(tmp_path))
    for key in ("ESP_MOSAICO_VIBE", "MOSAICO_WORKSPACE"):
        env.pop(key, None)
    subprocess.run(["bash", ROOT / "install_skills.sh", "--copy", "--skill", name],
                   cwd=tmp_path, env=env, check=True)
    folder = tmp_path / ".agents/skills"
    assert {p.name for p in folder.iterdir()} == {name}
    installed = folder / name
    instructions = (installed / "SKILL.md").read_text()
    assert "Standalone fallback" in instructions and "unverified" in instructions
    if reference:
        assert reference in instructions and (installed / reference).is_file()
    assert not (installed / "docs/vibe-settings.md").exists()
