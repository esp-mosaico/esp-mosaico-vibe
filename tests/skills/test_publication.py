"""Offline publication checks. Never use an account or issue a network request."""
import hashlib
import json
import runpy
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".agents/skills/mosaico-ideas-release/scripts"
sys.path.insert(0, str(SCRIPTS))
import audit_repo
import ideas_release_tool as tool


def audit(project):
    result = subprocess.run(
        [sys.executable, "-B", SCRIPTS / "ideas_release_tool.py", "audit-repo",
         "--workspace", ROOT, "--project", project], capture_output=True, text=True,
    )
    output = json.loads(result.stdout)
    assert result.returncode == (0 if output["ok"] else 2), result.stderr
    return output


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("MOSAICO_RELEASE_PYTHON", sys.executable)
    (tmp_path / "README.md").write_text("# Timer\n* [中文版](./README_CN.md)\n")
    (tmp_path / "README_CN.md").write_text("# 时钟\n* [English](./README.md)\n")
    (tmp_path / "website").mkdir()
    (tmp_path / "website/page.md").write_text("# 时钟")
    (tmp_path / "LICENSE").write_text("Example license")
    config = {"project": {"title": "时钟"}, "website": {"readme": "website/page.md"}}
    (tmp_path / "mosaico-ideas.json").write_text(json.dumps(config))
    return tmp_path


def test_battery_checks_are_reminders_even_without_source_or_covers(app):
    result = audit(app)
    for reminders in (result["reminders"], audit_repo.publication_reminders("upload", "patch")):
        checks = [r for r in reminders if "20%" in r and "5%" in r]
        assert len(checks) == 1
        assert "charging" in checks[0] and "invalid" in checks[0]
    assert not any("battery" in error.lower() for error in result["errors"])


def test_ratios_apply_to_covers_only(app):
    website = app / "website"
    for name, size in [("hero", (1280, 720)), ("square", (480, 480)), ("body", (100, 400))]:
        Image.new("RGB", size).save(website / f"{name}.png")
    cfg = app / "mosaico-ideas.json"
    data = json.loads(cfg.read_text())
    data["website"].update(covers=["website/hero.png", "website/square.png"],
                           resources=["website/body.png"])
    cfg.write_text(json.dumps(data))
    result = audit(app)
    assert result["ok"], result["errors"]
    assert [item["width"] for item in result["covers"]] == [1280, 480]
    assert sum("top-left category" in r for r in result["reminders"]) == 1
    assert not any("top-left category" in r for r in result["review"] + result["errors"])
    ratios = [w for w in result["warnings"] if "16:9" in w]
    assert len(ratios) == 1 and "square.png" in ratios[0] and "480x480" in ratios[0]
    assert any("different aspect ratios" in w for w in result["warnings"])
    (website / "square.png").write_bytes(b"invalid")
    assert any("square.png" in e for e in audit(app)["errors"])


def test_attribution_is_per_path_and_manual_review_is_nonblocking(app):
    subprocess.run(["git", "init", "-q", app], check=True)
    (app / "audio").mkdir()
    for name in ("audio/bell.wav", "audio/tick.wav", "角色.svg", "logo.svg"):
        (app / name).touch()
    notice = app / "NOTICE.md"
    notice.write_text("audio/bell.wav | original\n角色.svg | 作者与许可\nother-logo.svg | original\n"
                      "仅供本地评估\nSPDX-License-Identifier: GPL-3.0-only\n")
    result = audit(app)
    assert result["ok"], result["errors"]
    assert set(result["uncredited_assets"]) == {"audio/tick.wav", "logo.svg"}
    assert any("restriction" in item for item in result["review"])
    assert any("copyleft" in item for item in result["review"])
    notice.write_text("audio/* | original\n角色.svg | 作者与许可\nlogo.svg | original\n")
    assert audit(app)["uncredited_assets"] == []


@pytest.mark.parametrize("name", ["README.en.template.md", "README_CN.template.md",
                                  "website-README.template.md", "mosaico-ideas.json"])
def test_template_fields_must_be_replaced(name):
    text = (ROOT / "docs/templates" / name).read_text()
    assert "Apache-2.0" not in text and "github.com/owner" not in text
    errors = []
    audit_repo.review_document(name, text, errors, [])
    assert errors
    errors.clear()
    audit_repo.review_document("page.md", "Example: `{{CODE}}`", errors, [])
    assert not errors


def test_draft_checks_precede_transfer_and_follow_the_exact_zip(tmp_path, monkeypatch, capsys):
    archive = tmp_path / "release.zip"
    cover = tmp_path / "cover.png"
    Image.new("RGB", (480, 480)).save(cover)

    def listing(text, category=1):
        with zipfile.ZipFile(archive, "w") as out:
            out.writestr("manifest.json", json.dumps({
                "project": {"category_id": category},
                "firmware": {"path": "firmware/app.irisfw"},
                "website": {"readme": {"path": "page.md"}, "covers": [{"path": "cover.png"}]},
            }))
            out.writestr("page.md", text)
            out.write(cover, "cover.png")
        return hashlib.sha256(archive.read_bytes()).hexdigest()

    sent = []
    policy = {"blockers": []}

    def fake_cli(info, project, args):
        if args[:2] == ["project", "validate"]:
            return {"status": "valid", "listing": policy, "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}
        assert args[:2] == ["project", "upload"]
        before = json.loads(capsys.readouterr().err)
        assert any("authorization" in r for r in before["reminders"])
        sent.append(args)
        return {"ok": True, "status": "draft"}

    monkeypatch.setattr(tool, "run_mosaico", fake_cli)
    monkeypatch.setattr(tool, "detect_cli", lambda *args: {})

    def invoke(*args):
        monkeypatch.setattr(sys, "argv", ["tool", "upload", "--project", str(tmp_path),
                                         "--package", str(archive), *args])
        tool.main()
        return json.loads(capsys.readouterr().out)

    listing("Clean", None)
    blocked = invoke("--preview", "--create")
    assert blocked["blockers"] and blocked["preview_id"] is None
    assert blocked["content_type"] == "software"
    with pytest.raises(SystemExit):
        invoke("--yes", "--create")
    assert "category_id" in capsys.readouterr().err
    # Missing category_id must block before --reviewed-sha256 even when review notices exist.
    listing("仅供本地评估", None)
    with pytest.raises(SystemExit):
        invoke("--yes", "--create")
    assert "category_id" in capsys.readouterr().err
    listing("Clean")
    policy = None
    denied = invoke("--preview", "--create")
    assert denied["preview_id"] is None and "lacks listing audit" in denied["blockers"][0]
    with pytest.raises(SystemExit):
        invoke("--yes", "--create")
    assert not sent and "lacks listing audit" in capsys.readouterr().err
    policy = {"blockers": ["Missing standard table: Compatibility and versions"]}
    denied = invoke("--preview", "--create")
    assert denied["preview_id"] is None and denied["blockers"] == policy["blockers"]
    with pytest.raises(SystemExit):
        invoke("--yes", "--create")
    assert not sent and "Missing standard table" in capsys.readouterr().err
    policy["blockers"] = []
    token = invoke("--preview", "--create")["preview_id"]
    for flags in (["--create"], ["--update", "other", "--preview-id", token],
                  ["--create", "--server", "https://other.example", "--preview-id", token]):
        with pytest.raises(SystemExit):
            invoke("--yes", *flags)
        assert "preview-id" in capsys.readouterr().err
    listing("{{应用名称}}")
    with pytest.raises(SystemExit):
        invoke("--yes", "--create")
    assert "template" in capsys.readouterr().err
    previous = listing("仅供本地评估")
    first = invoke("--preview", "--create")
    assert first["sha256"] == previous and first["review"] and first["warnings"]
    assert any("16:9 video" in r for r in first["reminders"])
    patch = invoke("--preview", "--update", "existing")
    assert not any("16:9 video" in r for r in patch["reminders"])
    assert any("top-left category" in r for r in patch["reminders"])
    assert any("replaces all draft metadata" in w for w in patch["warnings"])
    major = invoke("--preview", "--update", "existing", "--release-kind", "major")
    assert any("16:9 video" in r for r in major["reminders"])
    with pytest.raises(SystemExit):
        invoke("--yes", "--create")
    assert "--reviewed-sha256" in capsys.readouterr().err
    digest = listing("Revised terms. Internal use only.")
    with pytest.raises(SystemExit):
        invoke("--yes", "--create", "--reviewed-sha256", previous)
    assert "changed" in capsys.readouterr().err
    assert not sent
    token = invoke("--preview", "--create")["preview_id"]
    result = invoke("--yes", "--create", "--reviewed-sha256", digest, "--preview-id", token,
                    "--ca-file", "/tmp/test-ca.pem")
    assert len(sent) == 1 and result["status"] == "draft"
    assert "--ca-file" in sent[0] and "/tmp/test-ca.pem" in sent[0]
    assert any("gallery" in r for r in result["reminders"])
    assert any("top-left category" in r for r in result["reminders"])


def test_no_card_reminder_for_body_images_alone(app):
    Image.new("RGB", (480, 480)).save(app / "website/shot.png")
    config = app / "mosaico-ideas.json"
    data = json.loads(config.read_text())
    data["website"]["resources"] = ["website/shot.png"]
    config.write_text(json.dumps(data))
    assert not any("top-left category" in r for r in audit(app)["reminders"])


def test_author_template_matches_utils_schema():
    from jsonschema import Draft202012Validator

    template = json.loads((ROOT / "docs/templates/mosaico-ideas.json").read_bytes())
    tools = ROOT / "submodule/esp-mosaico-utils/mosaico-tools"
    schema = json.loads((tools / "mosaico-ideas.schema.json").read_bytes())
    Draft202012Validator(schema).validate(template)
    assert "category_id" not in template["project"]


def test_listing_spec_and_cover_size_warnings():
    warnings = []
    audit_repo.warn_listing_spec("website/README.md", "# My App\n\nSimple intro.", warnings)
    assert len(warnings) == 3
    assert any("Vibe Mode" in w for w in warnings)
    assert any("peripherals" in w for w in warnings)
    assert any("configuration" in w for w in warnings)

    # Filled canonical Chinese and English templates emit no spec warnings.
    for name in ("website-README.template.md", "README.en.template.md", "README_CN.template.md"):
        filled = (ROOT / "docs/templates" / name).read_text()
        spec_warnings = []
        audit_repo.warn_listing_spec(name, filled, spec_warnings)
        assert spec_warnings == [], (name, spec_warnings)

    # Cover size & small-dimension warnings are non-blocking and separate from 16:9 ratio checks.
    cover_warnings = []
    audit_repo.warn_cover_ratios(
        [
            {"path": "heavy.png", "width": 1280, "height": 720, "bytes": 3 * 1024 * 1024},
            {"path": "tiny.png", "width": 320, "height": 180, "bytes": 12_000},
        ],
        cover_warnings,
    )
    assert any("heavy.png" in w and "2 MiB" in w for w in cover_warnings)
    assert any("tiny.png" in w and "small" in w for w in cover_warnings)
    assert not any("16:9" in w for w in cover_warnings)

    # Bilingual demo recommendation appears on new/major only.
    new_rem = audit_repo.publication_reminders("audit", "new")
    assert any("16:9 video" in r and "English" in r and "Chinese" in r for r in new_rem)
    assert not any("16:9 video" in r for r in audit_repo.publication_reminders("audit", "patch"))


def test_source_sharing_warning_and_utils_template_schema():
    src_warn = []
    audit_repo.warn_source_sharing("website/README.md", {}, {}, "# App\nJust an app.", src_warn)
    assert len(src_warn) == 1 and "external_links" in src_warn[0] and "website.attachments" in src_warn[0]

    for proj_cfg, web_cfg, text in (
        ({"external_links": [{"label": "Gitee", "url": "https://gitee.com/u/r", "platform": "other"}]}, {}, "Intro"),
        ({}, {"attachments": ["website/attachments/app-v1.0.0-source.zip"]}, "Intro"),
        ({}, {}, "源码暂未公开 / 仅分发固件"),
    ):
        quiet = []
        audit_repo.warn_source_sharing("website/README.md", proj_cfg, web_cfg, text, quiet)
        assert quiet == [], (proj_cfg, web_cfg, text, quiet)

    # Note: strict Utils template assertions await submodule bump after esp-mosaico-utils#74 merges.
    tools = ROOT / "submodule/esp-mosaico-utils/mosaico-tools"
    utils_tmpl = json.loads((tools / "skills/mosaico-ideas-upload/assets/mosaico-ideas.json").read_bytes())
    if "category_id" not in utils_tmpl["project"]:
        from jsonschema import Draft202012Validator

        schema = json.loads((tools / "mosaico-ideas.schema.json").read_bytes())
        assert utils_tmpl["website"]["readme"] == "website/README.md"
        utils_tmpl["project"]["title"] = "Example"
        utils_tmpl["device"]["presentations"]["zh-CN"]["name"] = "示例"
        utils_tmpl["device"]["presentations"]["en"]["name"] = "Example"
        Draft202012Validator(schema).validate(utils_tmpl)


def test_release_python_omits_isolated_flag_and_derive_slug_uses_cmake(tmp_path, monkeypatch):
    fake_py = tmp_path / "py"
    fake_py.write_text("#!/bin/sh\n")
    monkeypatch.setenv("MOSAICO_RELEASE_PYTHON", str(fake_py))
    assert tool.release_command() == [str(fake_py), "-B"]

    app_dir = tmp_path / "app"
    app_dir.mkdir()
    (app_dir / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.16)\nproject(breath_pulse VERSION 1.0.0)\n")
    assert tool.derive_slug(app_dir, None) == "breath-pulse"
    assert tool.derive_slug(app_dir, "custom_slug") == "custom-slug"


def test_explicit_release_selection_does_not_fall_back(tmp_path, monkeypatch):
    (tmp_path / ".mosaico.json").write_text("{}")
    monkeypatch.setenv("MOSAICO_TOOLS_CLI", str(ROOT / tool.VIBE_CLI))
    with pytest.raises(SystemExit):
        tool.detect_cli(tmp_path, workspace_arg=str(tmp_path))
    with pytest.raises(SystemExit):
        tool.detect_cli(tmp_path, explicit_cli=str(tmp_path / "missing.py"))
    monkeypatch.delenv("MOSAICO_RELEASE_PYTHON", raising=False)
    monkeypatch.setattr(tool, "find_uv", lambda: "uv")
    cmd = tool.release_command()
    assert cmd[:2] == ["uv", "run"] and cmd[-3:] == ["python", "-I", "-B"]


def test_strict_offline_delivery_with_pinned_validator(tmp_path):
    import os
    import runpy
    import verify_deliverables as verify

    target = tmp_path / "sample"
    repo = target / "repo"
    repo.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
                    "commit", "-qm", "fixture", "--allow-empty"], cwd=repo, check=True)
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    tools = ROOT / tool.VIBE_CLI.parent
    _, files, data = runpy.run_path(str(tools / "tests/fixtures/ideas_release.py"))["upload"]()
    (target / "firmware").mkdir()
    (target / "firmware/app.irisfw").write_bytes(files["firmware/application.irisfw"])
    (target / "evidence").mkdir()
    for name in verify.RECEIPT_FILES:
        (target / name).write_text("{}")
    (target / "release.zip").write_bytes(data)
    evidence = target / "evidence"
    (evidence / "package.json").write_text(json.dumps(dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())))
    (evidence / "peripherals.json").write_text(json.dumps(dict(
        commit=commit, lock_sha256=verify.digest(target / "versions.lock.json"),
        inputs_sha256=verify.digest(evidence / "inputs.json"), review={"unchanged": "Host fixture only"})))
    (evidence / "receipt.json").write_text(json.dumps(dict(
        schema=2, commit=commit, files={n: verify.digest(target / n) for n in verify.RECEIPT_FILES})))
    result = subprocess.check_output(
        [sys.executable, SCRIPTS / "verify_deliverables.py", "--strict", "--workspace", ROOT,
         "--slug", "sample", "--root", tmp_path],
        env=dict(os.environ, MOSAICO_RELEASE_PYTHON=sys.executable, UV_OFFLINE="1"))
    assert json.loads(result)["ok"]

@pytest.mark.parametrize("suffix", ["miff", "mif"])
def test_display_fonts_do_not_require_attachment_review(tmp_path, suffix):
    fixture = runpy.run_path(str(ROOT / "submodule/esp-mosaico-utils/mosaico-tools/tests/fixtures/ideas_release.py"))
    manifest, files, _ = fixture["upload"]()
    for view in manifest["device"]["presentations"]:
        display = view["display"]["path"]
        font = next(a for a in view["assets"] if a["path"].endswith(".miff"))
        path = font["path"].replace(".miff", "." + suffix)
        files[path] = files.pop(font["path"])
        font["path"] = path
        files[display] = files[display].replace(b"font.miff", ("font." + suffix).encode())
        view["display"] = fixture["ref"](display, files[display])
    files["manifest.json"] = fixture["encoded"](manifest)
    package = tmp_path / "release.zip"
    package.write_bytes(fixture["archive"](files))
    report = tool.publication_check(package, tmp_path, "upload", "new", workspace=str(ROOT))
    assert not report["review"]

    # Unlisted binary lookalikes and user attachments still need review.
    with zipfile.ZipFile(package, "a") as archive:
        archive.writestr("device/en/unlisted.mif", fixture["font"]())
        archive.writestr("attachments/font.miff", fixture["font"]())
    review = tool.publication_check(package, tmp_path, "upload", "new", workspace=str(ROOT))["review"]
    assert len(review) == 2
    assert any("unlisted.mif" in line for line in review)
    assert any("attachments/font.miff" in line for line in review)


def test_battery_audit_distinguishes_runtime_from_source_hints(app):
    assert audit(app)["battery_protection"]["status"] == "source_unavailable"
    source = app / "main"
    source.mkdir()
    (source / "main.c").write_text(
        '/* mosaico_battery_start(NULL); */\nconst char *s = "mosaico_battery_snapshot()";\n'
        'extern esp_err_t mosaico_battery_start(void *);\nvoid app_main(void) {}\n')
    for folder in ("tests", "vendor", "preview", "build-debug", "managed_components"):
        (app / folder).mkdir()
        (app / folder / "fake.c").write_text("mosaico_battery_start(NULL);")
    result = audit(app)
    assert result["battery_protection"]["status"] == "no_guard_calls_found"
    assert any("battery protection" in x for x in result["review"])
    (source / "main.c").write_text("void app_main(void) { mosaico_battery_start(NULL); }")
    assert audit(app)["battery_protection"]["status"] == "manual_review"
    (source / "display.cpp").write_text(
        "void update() { auto v = mosaico_battery_snapshot(); mosaico_battery_text(v, false, msg); }")
    report = audit(app)["battery_protection"]
    assert report["status"] == "guard_calls_found" and report["runtime"] == "unverified"
    assert report["signals"]["start"] == ["main/main.c"]
    assert report["signals"]["notice"] == ["main/display.cpp"]
    (source / "main.c").write_text("void off() { bsp_power_set_shutdown(true); }")
    assert audit(app)["battery_protection"]["status"] == "manual_review"

def test_listing_template_matches_pinned_generator():
    asset = ROOT / "submodule/esp-mosaico-utils/mosaico-tools/skills/mosaico-ideas-upload/assets/listing.zh-CN.md"
    assert asset.read_text(encoding="utf-8") == (ROOT / "docs/templates/website-README.template.md").read_text(encoding="utf-8")


def test_source_listing_reports_missing_sections_and_screenshots(app):
    findings = audit(app)["listing"]["blockers"]
    assert any("兼容环境与版本" in item for item in findings)
    assert any("480x480" in item for item in findings)
    assert any("16:9" in item for item in findings)
    assert any("changelog" in item for item in findings)


def test_legacy_offline_package_and_validation(tmp_path, monkeypatch):
    monkeypatch.setenv("MOSAICO_RELEASE_PYTHON", sys.executable)
    root = tmp_path / "legacy"
    modules = root / "tools/mosaico_cli"
    modules.mkdir(parents=True)
    (modules / "__init__.py").touch()
    cli = root / "mosaico.py"
    cli.touch()
    (root / "mosaico-ideas.schema.json").write_text('{"properties":{"category_id":{}}}')
    (modules / "platform_upload.py").write_text('ENDPOINT = "/agent/projects"')
    (modules / "ideas_archive.py").write_text("""
import hashlib
from types import SimpleNamespace

def package_project(project, output, bundle):
    output.write_bytes(bundle.read_bytes())
    return {"command": "project package"}

def validate_release(path):
    return SimpleNamespace(firmware={"release": "1.0.0"}, files=["sample"],
                           archive_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
""")
    info = tool.detect_cli(tmp_path, explicit_cli=str(cli))
    bundle = tmp_path / "fixture.irisfw"
    bundle.write_bytes(b"synthetic")
    package = tmp_path / "release.zip"
    assert tool.offline_project(info, tmp_path, package, bundle)["command"] == "project package"
    result = tool.offline_project({"selected_cli": str(cli)}, tmp_path, package)
    assert result["status"] == "valid" and result["sha256"] == hashlib.sha256(bundle.read_bytes()).hexdigest()
    assert result["listing"] is None and not info["supports_listing_audit"]
    assert tool.detect_cli(tmp_path, workspace_arg=str(ROOT))["supports_listing_audit"]


def test_markdown_comment_fields_are_not_author_placeholders():
    errors = []
    audit_repo.review_document("page.md", "<!-- {{DRAFT}} -->\nTitle", errors, [])
    assert not errors
