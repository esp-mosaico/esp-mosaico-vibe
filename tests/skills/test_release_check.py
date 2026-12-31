"""Drive the public launcher with a synthetic bundle and a real pinned Utils."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
TOOLS = ROOT / "submodule/esp-mosaico-utils/mosaico-tools"


def run(project, *args):
    cmd = [sys.executable, "-B", ROOT / "mosaico.py", "project", "release-check",
           "--project", project, "--output", project.parent / "dist", "--json", *args]
    proc = subprocess.run(cmd, text=True, capture_output=True, timeout=90, cwd=ROOT,
                          env=dict(os.environ, UV_OFFLINE="1", GIT_ALLOW_PROTOCOL=""))
    result = json.loads(proc.stdout)
    assert proc.returncode == (0 if result["ok"] else 2), proc.stderr
    assert json.loads(Path(result["report"]).read_bytes()) == result
    assert not result["uploaded"]
    return result


def test_release_feedback_and_verified_rerun(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS / "tools"))
    monkeypatch.syspath_prepend(str(TOOLS / "tests/fixtures"))
    from listing import valid_listing
    project = tmp_path / "sample"
    project.mkdir()
    (project / "CMakeLists.txt").write_text("project(sample VERSION 1.0.0)\n")
    (project / "README.md").write_text("# Sample\n")
    with zipfile.ZipFile(io.BytesIO(valid_listing())) as z:
        z.extractall(project)
        manifest = json.loads(z.read("manifest.json"))
    (project / "firmware").rename(project / "build")
    config = dict(schema="mosaico-ideas/project-release/1", project=manifest["project"],
                  firmware="build/application.irisfw",
                  website={k: [i["path"] for i in v] if isinstance(v, list) else v["path"]
                           for k, v in manifest["website"].items()},
                  device=dict(default_locale="zh-CN", presentations={
                      lang: dict(mode="prebuilt", display=f"device/{lang}/display.json")
                      for lang in ("en", "zh-CN")}))
    (project / "mosaico-ideas.json").write_text(json.dumps(config))
    page = project / "website/readme.md"
    text = page.read_text(encoding="utf-8")
    page.write_text(text.replace("## 硬件与外设需求", "## 设备"), encoding="utf-8")
    first = run(project)
    assert not first["ok"] and any("硬件与外设需求" in b["message"] for b in first["blockers"]), first["blockers"]
    page.write_text(text, encoding="utf-8")
    result = run(project, "--update", "existing")
    assert result["ok"], result["blockers"]
    assert result["report"] != first["report"] and Path(first["report"]).exists()
    assert result["stages"]["upload-preview"]["action"] == "update"
    assert result["stages"]["upload-preview"]["preview_id"]
    archive = Path(result["artifacts"]["zip"])
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == result["sha256"]
    assert result["sha256"] in Path(result["artifacts"]["html"]).read_text(encoding="utf-8")
    assert result["firmware_sha256"] == manifest["firmware"]["sha256"]
    fresh = run(project)
    assert fresh["ok"] and fresh["status"] == "review_required"
    assert fresh["checklist"]["ask"] == ["source", "video", "screenshots"]
    assert fresh["checklist"]["items"]["preview"]["sha256"] == fresh["sha256"]
    assert fresh["checklist"]["items"]["target"]["action"] == "create"
    assert fresh["reminders"] == list(dict.fromkeys(
        note for stage in fresh["stages"].values() for note in stage.get("reminders", [])))
    assert any("video" in note for note in fresh["reminders"])
    decisions = tmp_path / "choices.json"
    decisions.write_text(json.dumps(dict(project="sample", public_id="existing",
                                         source="firmware-only", video="skip", screenshots="keep")))
    repeat = run(project, "--update", "existing", "--decisions", decisions)
    assert repeat["ok"] and repeat["checklist"]["ask"] == []
    assert repeat["checklist"]["items"]["rights"]["status"] == "review"
    assert repeat["checklist"]["items"]["target"]["public_id"] == "existing"
    assert not repeat["checklist"]["upload_authorized"]
    assert repeat["sha256"] == result["sha256"] == fresh["sha256"]
    assert Path(repeat["artifacts"]["zip"]).read_bytes() == archive.read_bytes()
    del config["project"]["category_id"]
    (project / "mosaico-ideas.json").write_text(json.dumps(config))
    local = run(project)
    assert not local["ok"] and local["blockers"][0]["action"] == "supply_input"
    assert local["stages"]["upload-preview"]["preview_id"] is None
    assert Path(local["artifacts"]["html"]).is_file()


def test_generate_with_explicit_bundle(tmp_path, monkeypatch):
    import ctypes
    from ctypes.util import find_library
    import pytest
    lib = find_library("raqm")
    if not lib:
        pytest.skip("Native text shaping requires libraqm")
    try:
        raqm = ctypes.CDLL(lib)
    except OSError:
        pytest.skip("Native text shaping requires loadable libraqm")
    if not hasattr(raqm, "raqm_get_par_resolved_direction"):
        pytest.skip("Native text shaping requires libraqm >= 0.9")
    monkeypatch.syspath_prepend(str(TOOLS / "tools"))
    monkeypatch.syspath_prepend(str(TOOLS / "tests/fixtures"))
    from listing import valid_listing
    project = tmp_path / "sample"
    project.mkdir()
    (project / "CMakeLists.txt").write_text("project(sample VERSION 1.0.0)\n")
    (project / "README.md").write_text("# Sample\n")
    with zipfile.ZipFile(io.BytesIO(valid_listing())) as z:
        manifest = json.loads(z.read("manifest.json"))
        for path in z.namelist():
            if path.startswith("website/") or path.endswith("/icon.png"):
                z.extract(path, project)
        tested = tmp_path / "tested.irisfw"
        tested.write_bytes(z.read(manifest["firmware"]["path"]))
    (project / "font.ttf").write_bytes(
        (TOOLS / "templates/hello_world/components/app_hello/ui/fonts/DejaVuSans.ttf").read_bytes())
    config = dict(schema="mosaico-ideas/project-release/1", project=manifest["project"],
                  firmware="build/absent.irisfw",
                  website={k: [i["path"] for i in v] if isinstance(v, list) else v["path"]
                           for k, v in manifest["website"].items()},
                  device=dict(default_locale="zh-CN", presentations={
                      lang: dict(name="Test", font="font.ttf", icon=f"device/{lang}/icon.png") for lang in ("en", "zh-CN")}))
    (project / "mosaico-ideas.json").write_text(json.dumps(config))
    result = run(project, "--bundle", str(tested))
    assert result["ok"], result["blockers"]
    assert result["stages"]["audit-repo"]["versions"][".irisfw release"] == "1.0.0"
    assert result["firmware_sha256"] == manifest["firmware"]["sha256"]


def test_spanish_plan_keeps_release_one(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS / "tools"))
    monkeypatch.syspath_prepend(str(TOOLS / "tests/fixtures"))
    from listing import valid_listing, complete

    project = tmp_path / "aforo"
    project.mkdir()
    (project / "CMakeLists.txt").write_text("project(aforo VERSION 1.0.0)\n")
    (project / "README.md").write_text("# Capacity counter\n")
    with zipfile.ZipFile(io.BytesIO(valid_listing())) as z:
        z.extractall(project)
        manifest = json.loads(z.read("manifest.json"))
    (project / "firmware").rename(project / "build")
    views = {lang: dict(mode="prebuilt", display=f"device/{lang}/display.json")
             for lang in ("en", "zh-CN")}
    cfg = dict(schema="mosaico-ideas/project-release/1", project=manifest["project"],
               firmware="build/application.irisfw",
               website={k: [i["path"] for i in v] if isinstance(v, list) else v["path"]
                        for k, v in manifest["website"].items()},
               device=dict(default_locale="en", presentations=views))
    (project / "mosaico-ideas.json").write_text(json.dumps(cfg))
    plan = dict(design_locale="es", app_locales=["es"], default_locale="es",
                fallback_locale="es", publication_locale="en", media_locale="es")
    (project / "mosaico-locales.json").write_text(json.dumps(plan))
    page = project / "website/readme.md"
    main = complete("en").replace("resources/home.png", "home.png").replace("resources/action.png", "setup.png")
    page.write_text(main)
    first = run(project)
    assert first["blockers"][0]["stage"] == "localization"
    assert not first["artifacts"]
    evidence = dict(languages=dict(es=dict(source="simulator", screens=cfg["website"]["resources"],
                                          text_free=True, layout_ok=True)))
    (project / "locale-evidence.json").write_text(json.dumps(evidence))
    done = run(project)
    assert done["ok"], done["blockers"]
    assert done["status"] == "review_required"
    local = done["stages"]["localization"]
    assert (local["publication_locale"], local["media_locale"]) == ("en", "es")
    assert not any("screenshot evidence" in m for m in local["review"])
    assert page.read_text() == main
    assert '<html lang="en">' in Path(done["artifacts"]["html"]).read_text()
    with zipfile.ZipFile(done["artifacts"]["zip"]) as z:
        assert not {"locale-evidence.json", "mosaico-locales.json"}.intersection(z.namelist())
        assert json.loads(z.read("manifest.json"))["schema"] == "mosaico-ideas/release/1"
        assert {n.split("/")[1] for n in z.namelist() if n.startswith("device/")} == set(views)

    # A legacy plan with optional native copy must still pass unchanged.
    plan.pop("media_locale")
    plan["publication_locale"] = "es"
    (project / "mosaico-locales.json").write_text(json.dumps(plan))
    before = main + "\n## Español\n\n¡Entrada y salida!\n"
    page.write_text(before, encoding="utf-8")
    legacy = run(project)
    assert legacy["ok"] and page.read_text(encoding="utf-8") == before
    assert legacy["stages"]["localization"]["media_locale"] == "es"
    page.write_text(main.replace("## Credits", "## Not credits"))
    invalid = run(project)
    assert not invalid["ok"] and any("credits" in b["message"].lower() for b in invalid["blockers"])


def test_scope_is_local_and_major_publication_is_not_a_ui_rebuild(tmp_path):
    project = tmp_path / "existing"
    project.mkdir()
    (project / "CMakeLists.txt").write_text("project(existing)\n")
    ui = project / "screen.txt"
    ui.write_text("Entrada / Salida")
    for scope in ("port", "rebuild", "ui-redesign", "minor", "release-only"):
        cmd = [sys.executable, "-B", ROOT / "mosaico.py", "project", "locale-check",
               "--project", project, "--scope", scope, "--original-locale", "es", "--plan-only", "--json"]
        report = json.loads(subprocess.check_output(cmd, cwd=ROOT))
        expected = ["es"] if scope in ("minor", "release-only") else ["es", "zh-CN", "en"]
        assert report["ok"] and report["target_locales"] == expected
    assert {p.name for p in project.iterdir()} == {"CMakeLists.txt", "screen.txt"}
    first = run(project, "--release-kind", "major", "--language", "en")
    assert first["blockers"][0]["stage"] == "materials"
    assert not (project / "mosaico-locales.json").exists()
    assert not (project / "locale-evidence.json").exists()
    assert ui.read_text() == "Entrada / Salida"
    device = json.loads((project / "mosaico-ideas.json").read_text())["device"]
    assert set(device["presentations"]) == {"en", "zh-CN"}
