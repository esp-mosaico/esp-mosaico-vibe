"""Offline consumer checks. Synthetic firmware is never executable or uploadable."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[2]
RELEASE = ROOT / ".agents/skills/mosaico-ideas-release/scripts/ideas_release_tool.py"
TOOLS = ROOT / "submodule/esp-mosaico-utils/mosaico-tools"


@pytest.mark.parametrize("copy", [False, True], ids=["links", "copies"])
def test_independent_app_installation(tmp_path, copy):
    home = tmp_path / "user home"
    app = tmp_path / "external app"
    app.mkdir()
    env = dict(os.environ, HOME=str(home), PYTHONDONTWRITEBYTECODE="1")
    for key in ("ESP_MOSAICO_VIBE", "MOSAICO_TOOLS_CLI"):
        env.pop(key, None)
    args = ["bash", ROOT / "install_skills.sh", "--core-only"]
    if copy:
        args.append("--copy")
    subprocess.run(args, cwd=app, env=env, check=True)
    subprocess.run([*args, "--check"], cwd=app, env=env, check=True)
    for client in (".agents", ".claude", ".gemini/config"):
        skill = home / client / "skills/mosaico-ideas-release"
        assert skill.is_symlink() == (client != ".agents" and not copy)
        tool = skill / "scripts" / RELEASE.name
        result = subprocess.check_output(
            [sys.executable, "-B", tool, "detect-cli", "--project", app], cwd=app, env=env
        )
        report = json.loads(result)
        assert Path(report["workspace"]).resolve() == ROOT
        assert Path(report["selected_cli"]).resolve() == TOOLS / "mosaico.py"
    assert not list(app.iterdir())


def test_hello_listing_offline(tmp_path):
    """Opt in with a local Git checkout. Read only the pinned source tree."""
    checkout = os.environ.get("MOSAICO_HELLO_REPO")
    if not checkout:
        pytest.skip("Set MOSAICO_HELLO_REPO to an existing Hello Mosaico Git checkout")
    pattern = r"github\.com/esp-mosaico/mosaico-idea-hello/tree/([a-f0-9]{40})"
    pins = re.findall(pattern, (ROOT / "docs/README.md").read_text())
    assert len(pins) == 1
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", MOSAICO_RELEASE_PYTHON=sys.executable,
               GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", UV_OFFLINE="1", HOME=str(tmp_path))
    env.pop("MOSAICO_TOOLS_CLI", None)
    source = subprocess.check_output(
        ["git", "--no-optional-locks", "-C", Path(checkout).resolve(), "archive",
         "--format=zip", pins[0]], env=env)
    app = tmp_path / "Hello Mosaico"
    with zipfile.ZipFile(io.BytesIO(source)) as files:
        files.extractall(app)
    for path in ("components/mosaico_power/factory_power.c", "components/app_display/README.md"):
        assert (app / path).is_file()
    deps = json.loads((app / "tools/dependency-versions.json").read_bytes())
    # Hello is an independent consumer. Verify its original framework lock and
    # the checkout under test separately before exercising today's packaging CLI.
    framework = deps["framework"]["commit"]
    assert re.fullmatch(r"[0-9a-f]{40}", framework)
    for name in ("utils", "bsp"):
        path = f"submodule/esp-mosaico-{name}"
        original, current = subprocess.check_output(
            ["git", "rev-parse", f"{framework}:{path}", f"HEAD:{path}"],
            cwd=ROOT, env=env, text=True,
        ).splitlines()
        assert deps[name]["commit"] == original, f"Hello {name} differs from its framework"
        actual = subprocess.check_output(
            ["git", "-C", path, "--git-dir=.git", "rev-parse", "HEAD"],
            cwd=ROOT, env=env, text=True,
        ).strip()
        assert actual == current, f"Initialize the pinned {name} checkout"
        if original != current:
            print(f"Offline consumer check only: Hello {name} {original}, Vibe {current}")

    # Keep CLI run records inside the temporary directory too.
    (tmp_path / ".mosaico.json").write_bytes((ROOT / ".mosaico.json").read_bytes())

    def helper(command, *args):
        workspace = (["--workspace", ROOT] if command == "audit-repo" else
                     ["--workspace", tmp_path, "--cli", TOOLS / "mosaico.py"])
        process = subprocess.run([sys.executable, "-B", RELEASE, command,
                                  *workspace, "--project", app, *args],
                                 cwd=tmp_path, env=env, capture_output=True, text=True)
        assert process.returncode == 0, process.stderr or process.stdout
        return json.loads(process.stdout)

    audit = helper("audit-repo")
    assert audit["ok"] and audit["covers"]
    config = app / "mosaico-ideas.json"
    author = json.loads(config.read_bytes())
    assert [row["path"] for row in audit["covers"]] == author["website"]["covers"]
    # This reference predates the current author schema. Never guess a live category.
    from jsonschema import Draft202012Validator
    schema = Draft202012Validator(json.loads((TOOLS / "mosaico-ideas.schema.json").read_bytes()))
    if "categories" in author["project"] and not schema.is_valid(author):
        del author["project"]["categories"]
        config.write_text(json.dumps(author, ensure_ascii=False), encoding="utf-8")
    schema.validate(author)
    fixture = runpy.run_path(str(TOOLS / "tests/fixtures/ideas_release.py"))
    _, members, _ = fixture["upload"]()
    firmware = tmp_path / "synthetic.irisfw"
    firmware.write_bytes(members["firmware/application.irisfw"])
    expected = hashlib.sha256(firmware.read_bytes()).hexdigest()
    package = tmp_path / "offline.zip"
    result = helper("package", "--bundle", firmware, "--expect-sha256", expected,
                    "--output", package, "--in-place")
    assert result["status"] == "valid" and result["firmware_sha256"] == expected
    preview = helper("upload", "--preview", "--create", "--package", package)
    assert preview["command"] == "upload-preview"
    assert preview["sha256"] == result["sha256"] == hashlib.sha256(package.read_bytes()).hexdigest()
    assert preview["covers"] == audit["covers"]
    if "category_id" not in author["project"]:
        assert preview["blockers"] and preview["preview_id"] is None


@pytest.mark.parametrize("phone", [False, True], ids=["plain", "phone"])
def test_generated_controller_and_startup(tmp_path, phone):
    """Check the consumer's exported app, including relative includes and timer dispatch."""
    import shutil
    if not any(shutil.which(name) for name in ("cc", "gcc", "clang")):
        pytest.skip("Host compiler required")
    config = json.loads((ROOT / ".mosaico.json").read_bytes())
    config["workspace"]["init_template"] = str(ROOT / config["workspace"]["init_template"])
    config["dependencies"] = {key: str(ROOT / value) for key, value in config["dependencies"].items()}
    (tmp_path / ".mosaico.json").write_text(json.dumps(config))
    subprocess.run([sys.executable, ROOT / "mosaico.py", "--workspace", tmp_path,
                    "project", "init", "check_probe", *(["--phone-setup"] if phone else [])],
                   cwd=tmp_path, check=True)
    project = tmp_path / "projects/check_probe"
    case = project / "interaction.json"
    case.write_text(json.dumps([{"expect": {"count": "00"}},
                                {"tap": "say_hello", "expect": {"count": "01"}}]))
    subprocess.run([sys.executable, TOOLS / "tools/check_app.py", "--project", project,
                    "--scenario", case], cwd=tmp_path, check=True, timeout=60)
    if phone:
        subprocess.run([sys.executable, TOOLS / "tools/check_app.py", "--project", project,
                        "--scenario", project / "phone_check.json"], cwd=tmp_path, check=True, timeout=60)
