"""Regression tests for source-archive consumer integrity, README CLI checks,
covers+resources media audit (dedup & R60), copy purity, and 4-axis deliverable status."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
VIBE_ROOT = ROOT.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from audit_repo import _audit_hygiene, _audit_ui_i18n, run_audit_repo
from audit_listing import review_document, build_deliverable_status, warn_storefront_content
from audit_media import check_r60_corner_clipping, render_r60_overlay
from audit_source import (
    audit_text_attachments,
    audit_readme_cli_commands,
    audit_source_archive,
    warn_source_sharing,
)
from ideas_release_tool import publication_check


def _png_bytes(width: int, height: int, color: tuple[int, int, int], corner_box: tuple[int, int, int] | None = None) -> bytes:
    img = Image.new("RGB", (width, height), color)
    if corner_box is not None:
        draw = ImageDraw.Draw(img)
        draw.rectangle([0, 0, 32, 32], fill=corner_box)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _irisfw_bytes(release: str = "1.0.0") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("manifest.json", json.dumps({"release": release}))
    return buf.getvalue()


def _make_tar_bytes(entries: list[tuple[str, bytes]]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as archive:
        for name, data in entries:
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def _make_zip_bytes(entries: dict[str, bytes | str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data.encode("utf-8") if isinstance(data, str) else data)
    return buf.getvalue()


def _clean_source_entries(top: str, *, mode: str = "complete_project") -> dict[str, bytes | str]:
    readme_en = (
        "# Demo App\n\n"
        "* [中文版](./README_CN.md)\n\n"
        "Place the unpacked folder under `<esp-mosaico-vibe>/projects/demo_app/` "
        "(ESP-Mosaico Vibe / ESP-IDF 5.5).\n\n"
        "- Preview: `python mosaico.py project sim --project projects/demo_app`\n"
        "- Build: `idf.py set-target esp32s31 && idf.py build`\n"
        "- Install: `python mosaico.py iris system-update --project projects/demo_app`\n"
    )
    readme_cn = (
        "# 示例应用\n\n"
        "* [English](./README.md)\n\n"
        + ("![封面](website/covers/hero.png)\n\n" if mode == "complete_project" else "")
        + "将解压后的目录放到 `<esp-mosaico-vibe>/projects/demo_app/` 下（匹配 esp-mosaico-vibe 与 ESP-IDF）。\n\n"
        "- 预览：`python mosaico.py project sim --project projects/demo_app`\n"
        "- 编译：`idf.py set-target esp32s31 && idf.py build`\n"
        "- 烧录：`python mosaico.py iris system-update --project projects/demo_app`\n"
    )
    entries: dict[str, bytes | str] = {
        f"{top}/CMakeLists.txt": (
            'cmake_minimum_required(VERSION 3.16)\n'
            'set(PROJECT_VER "1.0.0")\n'
            'set(EXTRA_COMPONENT_DIRS "../../submodule/esp-mosaico-utils/components")\n'
            'project(demo_app)\n'
        ),
        f"{top}/main/CMakeLists.txt": 'idf_component_register(SRCS "app_main.c")\n',
        f"{top}/main/app_main.c": "void app_main(void) {}\n",
        f"{top}/LICENSE": "Apache-2.0\n",
        f"{top}/NOTICE.md": "# Notice\nOriginal demo code.\n",
        f"{top}/README.md": readme_en,
        f"{top}/README_CN.md": readme_cn,
    }
    if mode == "complete_project":
        entries[f"{top}/website/README.md"] = (
            "# Demo App\n\n"
            "Clean standalone offline demo.\n\n"
            "## 兼容环境与版本\nVibe Mode 0.3.0\n\n"
            "## 硬件与外设需求\n仅使用主机基础功能，无额外外设。\n\n"
            "## 所需配置\n离线即用，保留 ESP-Iris。\n"
        )
        entries[f"{top}/website/CHANGELOG.md"] = "# Changelog\n\n## 1.0.0\n- Initial release.\n"
        entries[f"{top}/website/covers/hero.png"] = _png_bytes(1280, 720, (24, 48, 80))
        entries[f"{top}/website/resources/shot1.png"] = _png_bytes(480, 480, (20, 30, 40))
        entries[f"{top}/website/resources/shot2.png"] = _png_bytes(480, 480, (40, 60, 80))
        entries[f"{top}/mosaico-ideas.json"] = json.dumps(
            {
                "schema_version": 1,
                "project": {"title": "Demo App", "summary": "Clean offline demo."},
                "website": {
                    "readme": "website/README.md",
                    "changelog": "website/CHANGELOG.md",
                    "covers": ["website/covers/hero.png"],
                    "resources": ["website/resources/shot1.png", "website/resources/shot2.png"],
                    "attachments": [],
                },
            }
        )
    return entries


class FirmwareFeedbackTests(unittest.TestCase):
    def test_explicit_bundle_never_falls_back(self):
        from audit_repo import collect_firmware_release
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "build").mkdir()
            (root / "build/other.irisfw").write_bytes(_irisfw_bytes("2.0.0"))
            cfg = {"firmware": "build/other.irisfw"}
            versions = {}
            collect_firmware_release(root, cfg, versions, "chosen.irisfw")
            self.assertEqual(versions, {})
            (root / "chosen.irisfw").write_bytes(_irisfw_bytes("1.0.0"))
            collect_firmware_release(root, cfg, versions, "chosen.irisfw")
            self.assertEqual(versions[".irisfw release"], "1.0.0")

    def test_inspection_reports_all_reasons(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        import ideas_release_tool as tool
        args = SimpleNamespace(project=".", bundle=None, cli=None, workspace=None)
        result = dict(ok=True, signed=True, chip_id=1, unbundled_app_data_partitions=[
            dict(name="ui_apps", has_local_build_bin=True)])
        output = io.StringIO()
        with patch.object(tool, "inspect_irisfw", return_value=result), contextlib.redirect_stdout(output):
            with self.assertRaises(SystemExit) as failure:
                tool.cmd_inspect_fw(args)
        self.assertEqual(failure.exception.code, 2)
        report = json.loads(output.getvalue())
        self.assertFalse(report["ok"])
        self.assertEqual(len(report["errors"]), 3)
        self.assertIn("ui_apps.bin", report["errors"][-1])

    def test_root_readme_language_style_warns_without_blocking_release(self):
        from audit_repo import _audit_bilingual_docs
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "website").mkdir()
            (root / "website/README.md").write_text("# Aforo\n\nCounter app.\n", encoding="utf-8")
            cfg = {"project": {"title": "Aforo"}, "device": {"default_locale": "en"}, "website": {"readme": "website/README.md"}}
            # Missing root README.md warns instead of blocking closed-source release.
            errors, warnings = [], []
            _audit_bilingual_docs(root, cfg, errors, warnings)
            self.assertEqual(errors, [])
            self.assertTrue(any("Missing root README.md" in w for w in warnings))
            # Mentioning ES / EN / 中文 in root README.md warns instead of blocking release.
            (root / "README.md").write_text("# Aforo\n\nLanguages: ES, EN, 中文\n", encoding="utf-8")
            errors, warnings = [], []
            _audit_bilingual_docs(root, cfg, errors, warnings)
            self.assertEqual(errors, [])
            self.assertTrue(any("CJK character" in w for w in warnings))
            # Storefront listing violations still block release.
            (root / "website/README.md").write_text("# 测试\n\n[English Version](en.md)\n", encoding="utf-8")
            zh_cfg = {"project": {"title": "测试 App Demo"}, "device": {"default_locale": "zh-CN"}, "website": {"readme": "website/README.md"}}
            errors, warnings = [], []
            _audit_bilingual_docs(root, zh_cfg, errors, warnings)
            self.assertTrue(any("project.title" in e for e in errors))
            self.assertTrue(any("English switcher" in e for e in errors))


class CredentialChecks(unittest.TestCase):
    def test_redacted_findings_across_inputs(self):
        for value in ("sk-proj-" + "Q7" * 43, "Bearer " + "Q7" * 38,
                      "-----BEGIN PRIVATE KEY-----", 'access_token="' + "Ab1" * 12 + '"'):
            with self.subTest(kind=value[:3]), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "example.c"
                path.write_text(value)
                repo, doc, source = [], [], []
                _audit_hygiene(path.parent, [path], repo)
                review_document("listing.md", "```\n" + value + "\n```", doc, [])
                entries = _clean_source_entries("demo")
                entries["demo/leak.c"] = value
                report = audit_source_archive(_make_zip_bytes(entries), "demo-source.zip",
                                              source, [], [], workspace=str(VIBE_ROOT))
                for findings in (repo, doc, source):
                    self.assertTrue(any("possible " in error for error in findings), findings)
                    self.assertNotIn(value, str(findings))
                self.assertNotIn(value, str(report))

    def test_placeholders_are_allowed(self):
        errors = []
        sample = "\n".join([
            'API Key: sk-… / Bearer $TOKEN / api_key = getenv("KEY")',
            'api_key = "YOUR_OPENAI_API_KEY_HERE"',
            'mqtt_password = "YOUR_MQTT_PASSWORD_HERE"',
            'refresh_token = "YOUR_REFRESH_TOKEN_HERE"',
            'wifi_password = CONFIG_APP_WIFI_PASSWORD_DEFAULT',
            'access_token = "placeholder_replace_with_real_token"',
            'client_secret = "xxxxxxxxxxxxxxxxxxxxxxxx"',
            'Authorization: Bearer your_access_token_here',
            'access_token = app_config_load_access_token',
            'cfg.wifi_password = pending_wifi_password;',
            'out.access_token = session.access_token;',
            'req.api_key = device_settings.api_key',
        ])
        review_document("guide.md", sample, errors, [])
        self.assertFalse(errors, errors)

    def test_identifier_exceptions_do_not_hide_literals_or_token_substrings(self):
        for value in ("sk-proj-" + "a9B1" * 6 + "example" + "T7" * 12,
                      "Bearer " + "ABCDEFGH" * 3,
                      'wifi_password="correct_horse_battery_staple"',
                      'WIFI_PASSWORD=correct_horse_battery_staple',
                      'WIFI_PASSWORD=my_home_wifi_password',
                      'ACCESS_TOKEN=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0',
                      'wifi_password="pending_wifi_password";',
                      'api_key="CONFIG_APP_PRIVATE_KEY_DEFAULT"'):
            errors = []
            review_document("settings.txt", value, errors, [])
            self.assertEqual(len(errors), 1, value)
            self.assertNotIn(value, str(errors))

    def test_config_literals_are_not_code_references(self):
        marker = "synthetic_config_value_1234"
        files = {
            "settings.ini": f"WIFI_PASSWORD={marker} ; comment",
            "flow.yaml": f"{{access_token: {marker}, region: test}}",
            "settings.txt": f"API_KEY={marker};",
            "app.env": "ACCESS_TOKEN=app_config_load_access_token",
            "notes.md": f"WIFI_PASSWORD={marker};",
        }
        for name, text in files.items():
            with self.subTest(name=name):
                errors = []
                review_document(name, text, errors, [])
                self.assertEqual(errors, [f"{name}:1: possible credential literal"])
        with zipfile.ZipFile(io.BytesIO(_make_zip_bytes(files))) as archive:
            errors = []
            audit_text_attachments(archive, {"attachments": list(files)}, errors, [])
            self.assertEqual(len(errors), len(files))
            self.assertNotIn(marker, str(errors))
        errors = []
        review_document("settings.cpp", "cfg.wifi_password = pending_wifi_password;", errors, [])
        self.assertFalse(errors)

    def test_decoded_json_secrets_block_before_audit_output(self):
        marker = "sk-proj-" + "Z9" * 28
        raw = json.dumps({"project": {"title": " Demo " + marker}}).replace("sk-", r"sk\u002d")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "mosaico-ideas.json").write_text(raw, encoding="utf-8")
            args = type("Args", (), {"project": tmp})()
            output = io.StringIO()
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                with self.assertRaises(SystemExit) as stopped:
                    run_audit_repo(args, die_fn=sys.exit, release_command_fn=list, uv_env_fn=dict)
            self.assertIn("possible API key", str(stopped.exception))
            self.assertNotIn(marker, str(stopped.exception) + output.getvalue())
        errors = []
        review_document("settings.json", r'{"wifi_\u0070assword":"synthetic_config_value_1234"}', errors, [])
        self.assertEqual(len(errors), 1)
        self.assertNotIn("synthetic_config", str(errors))

    def test_redact_filename_before_any_body_error_or_binary_warning(self):
        name = "sk-proj-" + "Q7" * 26 + ".png"
        secret_env = 'WIFI_PASSWORD=correct_horse_battery_staple\n'
        errors, review = [], []
        review_document(name, "-----BEGIN PRIVATE KEY-----", errors, review)
        with zipfile.ZipFile(io.BytesIO(_make_zip_bytes({
            "attachments/" + name: b"\xff",
            "resources/" + name: b"\xff",
            "extras/debug.env": secret_env,
            "attachments/demo-source.zip": b"unexpected",
        }))) as archive:
            audit_text_attachments(archive, {}, errors, review)
        self.assertEqual(len(errors), 5, errors)
        self.assertIn("undeclared", str(errors))
        self.assertNotIn(name, str((errors, review)))
        self.assertNotIn("correct_horse_battery_staple", str((errors, review)))

    def test_audit_repo_redacts_mosaico_ideas_json_before_title_warnings(self):
        secret = "sk-proj-" + "Z9" * 28
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "mosaico-ideas.json").write_text(
                json.dumps({"schema_version": 1, "project": {"title": f"ESP32 Demo {secret}"}}),
                encoding="utf-8",
            )
            caught: list[str] = []

            class _Stop(Exception):
                pass

            def _die(msg: str) -> None:
                caught.append(msg)
                raise _Stop(msg)

            ns = type("Args", (), {"project": str(proj), "workspace": str(VIBE_ROOT), "release_kind": "initial"})()
            with self.assertRaises(_Stop):
                run_audit_repo(ns, die_fn=_die, release_command_fn=lambda: ["python3"], uv_env_fn=dict)
            self.assertEqual(caught, ["mosaico-ideas.json:1: possible API key"])
            self.assertNotIn(secret, str(caught))

    def _ui_audit(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ui").mkdir()
            for name, content in files.items():
                (root / "ui" / name).write_text(content, encoding="utf-8")
            warnings = []
            return _audit_ui_i18n(root, warnings), warnings

    def test_language_api_picker_or_filename_does_not_prove_translation(self):
        for signal in ("mosaico_system_language_read(&lang);", "int id = MOSAICO_PREF_LANGUAGE;",
                       'const char *picker = "中文 / English";', 'TR("设置");',
                       'const char *label = fr ? "Bonjour" : "你好";'):
            with self.subTest(signal=signal):
                result, warnings = self._ui_audit({"locale.c": signal + '\nreturn "设置";'})
                self.assertEqual(result["status"], "chinese_only")
                self.assertFalse(result["resource_signals"])
                self.assertTrue(warnings)

    def test_translation_evidence_requires_paired_values(self):
        for files in (
            {"labels.json": json.dumps({"title": {"zh-CN": "开始", "en": "Start", "es": "Inicio"}})},
            {"zh-CN.json": json.dumps({"title": "开始"}), "en.json": '{"title":"Start"}'},
            {"label.cpp": 'return en ? "Start" : "开始";'},
        ):
            with self.subTest(files=files):
                result, warnings = self._ui_audit(files)
                self.assertTrue(result["resource_signals"])
                self.assertEqual(result["runtime_switching"], "unverified")
                self.assertFalse(warnings)
        for en in ({"other": "Start"}, {"title": ""}, {"title": "开始"}):
            result, warnings = self._ui_audit({"ui.json": json.dumps({"zh": {"title": "开始"}, "en": en})})
            self.assertFalse(result["resource_signals"])
            self.assertTrue(warnings)

    def test_latin_ui_without_chinese_prompts_but_logs_and_textless_apps_do_not(self):
        result, warnings = self._ui_audit({"main.json": '{"text":"Start"}'})
        self.assertEqual(result["status"], "no_cjk_ui")
        self.assertTrue(warnings)
        for src, warn in [('DrawText("Play", x, y, size, WHITE);', True),
                          ('ESP_LOGI(TAG, "Start");', False), ("draw_shape();", False)]:
            result, warnings = self._ui_audit({"menu.c": src})
            self.assertEqual(result["status"], "no_cjk_ui")
            self.assertEqual(bool(warnings), warn)
            self.assertEqual(result["runtime_switching"], "unverified")

    def test_ui_i18n_recognizes_public_system_language_adapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            main_dir = proj / "main"
            main_dir.mkdir()
            (main_dir / "ui.c").write_text(
                '#include "mosaico_system_settings.h"\n'
                'const char *label(void) {\n'
                '    mosaico_language_t lang;\n'
                '    if (mosaico_system_language_read(&lang) == ESP_OK && lang == 1) return "Hello";\n'
                '    return "你好";\n'
                '}\n',
                encoding="utf-8",
            )
            warnings: list[str] = []
            res = _audit_ui_i18n(proj, warnings)
            self.assertEqual(res["status"], "bilingual_or_i18n")
            self.assertFalse(warnings, warnings)

    def test_real_secret_after_placeholder_is_still_caught(self):
        real = "Ab1" * 12
        text = 'api_key = "YOUR_OPENAI_API_KEY_HERE"\naccess_token = "' + real + '"\n'
        errors = []
        review_document("config.c", text, errors, [])
        self.assertEqual(errors, ["config.c:2: possible credential literal"])
        self.assertNotIn(real, str(errors))


class SourceArchiveConsumerTests(unittest.TestCase):
    def test_duplicate_archive_destinations_are_rejected_before_scanning(self):
        name = "demo/main.c"
        for second in (name, "./demo/main.c", "demo//main.c"):
            entries = [(name, b"first"), (second, b"second")]
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w") as archive:
                archive.writestr(*entries[0])
                if second == name:
                    with self.assertWarns(UserWarning):
                        archive.writestr(*entries[1])
                else:
                    archive.writestr(*entries[1])
            for label, raw in (("source.zip", buf.getvalue()), ("source.tgz", _make_tar_bytes(entries))):
                with self.subTest(label=label, second=second):
                    errors = []
                    report = audit_source_archive(raw, label, errors, [], [])
                    self.assertFalse(report["ok"])
                    self.assertIn("Duplicate", " ".join(errors))

    def test_tar_preserves_hidden_names_and_rejects_parent_components(self):
        for path, reason in ((".git/config", "excluded"), ("./.git/config", "excluded"),
                             ("../outside.c", "Unsafe"), ("./../outside.c", "Unsafe")):
            with self.subTest(path=path):
                errors = []
                report = audit_source_archive(_make_tar_bytes([(path, b"demo")]),
                                              "source.tar.gz", errors, [], [])
                self.assertFalse(report["ok"])
                self.assertIn(reason, " ".join(errors))
                self.assertIn(path.removeprefix("./"), " ".join(errors))


    def test_broken_archive_missing_website_and_self_referencing_manifest_fails(self):
        """Reproduces the Breath Pulse P1 defect: source ZIP dropped website/ while keeping broken refs."""
        entries = _clean_source_entries("breath-pulse-v1.0.0", mode="source_only")
        entries["breath-pulse-v1.0.0/README_CN.md"] += "\n![Cover](website/covers/cover-hero-zh.png)\n"
        entries["breath-pulse-v1.0.0/mosaico-ideas.json"] = json.dumps(
            {
                "schema_version": 1,
                "project": {"title": "Breath Pulse"},
                "website": {
                    "readme": "website/README.md",
                    "covers": ["website/covers/cover-hero-zh.png"],
                    "attachments": ["website/attachments/breath-pulse-v1.0.0-source.zip"],
                },
            }
        )
        raw = _make_zip_bytes(entries)
        errors, warnings, review = [], [], []
        report = audit_source_archive(
            raw,
            "website/attachments/breath-pulse-v1.0.0-source.zip",
            errors,
            warnings,
            review,
            workspace=str(VIBE_ROOT),
        )
        self.assertFalse(report["ok"])
        joined = "\n".join(errors)
        self.assertIn("Broken relative Markdown links", joined)
        self.assertIn("website/covers/cover-hero-zh.png", joined)
        self.assertIn("recursively references", joined)

    def test_fake_non_archive_and_empty_and_polluted_archives_are_rejected(self):
        # 1) src-preview.png must NOT satisfy warn_source_sharing
        warnings: list[str] = []
        warn_source_sharing(
            "website/README.md",
            {"external_links": []},
            {"attachments": ["website/attachments/src-preview.png"]},
            "# Demo\nSimple app.",
            warnings,
            source_archives=[],
        )
        self.assertTrue(any("source" in w.lower() for w in warnings), warnings)

        # 2) source-empty.zip fails isolated audit
        empty_zip = _make_zip_bytes({})
        errs, warns, rev = [], [], []
        rep = audit_source_archive(empty_zip, "website/attachments/source-empty.zip", errs, warns, rev)
        self.assertFalse(rep["ok"])
        self.assertTrue(any("empty" in e.lower() for e in errs))

        # 3) Polluted archive (build cache + local path + nested source zip) fails
        entries = _clean_source_entries("demo-v1.0.0", mode="source_only")
        entries["demo-v1.0.0/build/cache.txt"] = "cached"
        entries["demo-v1.0.0/main/app_main.c"] = 'const char *p = "/home/alice/secret/proj";\nvoid app_main(void) {}\n'
        entries["demo-v1.0.0/website/attachments/demo-v1.0.0-source.zip"] = b"PK\x05\x06" + b"\x00" * 18
        errs, warns, rev = [], [], []
        rep = audit_source_archive(_make_zip_bytes(entries), "website/attachments/demo-v1.0.0-source.zip", errs, warns, rev)
        self.assertFalse(rep["ok"])
        joined = "\n".join(errs)
        self.assertIn("build/cache.txt", joined)
        self.assertIn("local path", joined)
        self.assertIn("Recursively contains", joined)

    def test_valid_complete_project_and_source_only_archives_pass(self):
        for mode in ("complete_project", "source_only"):
            with self.subTest(mode=mode):
                raw = _make_zip_bytes(_clean_source_entries("demo_app-v1.0.0", mode=mode))
                errs, warns, rev = [], [], []
                rep = audit_source_archive(
                    raw,
                    "website/attachments/demo_app-v1.0.0-source.zip",
                    errs,
                    warns,
                    rev,
                    workspace=str(VIBE_ROOT),
                )
                self.assertTrue(rep["ok"], errs)
                self.assertEqual(rep["mode"], mode)
                self.assertEqual(errs, [])

    def test_circular_self_sha256_in_archive_warns(self):
        entries = _clean_source_entries("demo-v1.0.0", mode="complete_project")
        entries["demo-v1.0.0/website/README.md"] += (
            "\n源码归档 `demo-v1.0.0-source.zip` SHA-256: `" + "a" * 64 + "`\n"
        )
        raw = _make_zip_bytes(entries)
        errs, warns, rev = [], [], []
        rep = audit_source_archive(
            raw,
            "website/attachments/demo-v1.0.0-source.zip",
            errs,
            warns,
            rev,
            workspace=str(VIBE_ROOT),
        )
        self.assertTrue(rep["ok"], errs)
        self.assertTrue(any("circular SHA-256" in w for w in warns))


class ReadmeCliAndPlacementTests(unittest.TestCase):
    def test_offline_cli_checks_without_a_vibe_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root / "README.md"
            page.write_text("python mosaico.py project sim\npython mosaico.py project invalid\n"
                            "python mosaico.py project release-check --project projects/demo --output dist\n"
                            "python mosaico.py project listing-init --project projects/demo\n"
                            "python mosaico.py project listing-preview demo.zip --output demo.html\n")
            errors = []
            audit_readme_cli_commands(root, [page], tmp, errors)
            self.assertEqual(len(errors), 1)
            self.assertIn("project invalid", errors[0])
            self.assertIn("README.md:2", errors[0])

    def test_invalid_project_build_command_caught_and_valid_commands_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad_file = root / "README.md"
            bad_file.write_text(
                "Run:\n```sh\npython mosaico.py project build --project projects/breath_pulse\n```\n",
                encoding="utf-8",
            )
            errs: list[str] = []
            audit_readme_cli_commands(root, [bad_file], str(VIBE_ROOT), errs)
            self.assertEqual(len(errs), 1)
            self.assertIn("project build", errs[0])
            self.assertIn("README.md:3", errs[0])

            good_file = root / "README_CN.md"
            good_file.write_text(
                "```sh\n"
                "python mosaico.py project sim --project projects/breath_pulse\n"
                "python mosaico.py game build --project projects/snake\n"
                "python mosaico.py iris system-update --project projects/breath_pulse\n"
                "```\n",
                encoding="utf-8",
            )
            errs_good: list[str] = []
            audit_readme_cli_commands(root, [good_file], str(VIBE_ROOT), errs_good)
            self.assertEqual(errs_good, [])

    def test_unpacked_top_dir_mismatch_without_placement_note_warns(self):
        entries = _clean_source_entries("breath-pulse-v1.0.0", mode="source_only")
        entries["breath-pulse-v1.0.0/README.md"] = (
            "# Breath Pulse\n\n"
            "Run `python mosaico.py project sim --project projects/breath_pulse`\n"
        )
        entries["breath-pulse-v1.0.0/README_CN.md"] = (
            "# 静息呼吸\n\n"
            "运行 `python mosaico.py project sim --project projects/breath_pulse`\n"
        )
        errs, warns, rev = [], [], []
        audit_source_archive(
            _make_zip_bytes(entries),
            "website/attachments/breath-pulse-v1.0.0-source.zip",
            errs,
            warns,
            rev,
            workspace=str(VIBE_ROOT),
        )
        self.assertEqual(errs, [])
        self.assertTrue(any("breath-pulse-v1.0.0/" in w and "projects/breath_pulse" in w for w in warns))


class MediaDedupAndR60Tests(unittest.TestCase):
    def _build_release_zip(
        self,
        path: Path,
        *,
        covers: dict[str, bytes],
        resources: dict[str, bytes],
        attachments: dict[str, bytes] | None = None,
        readme: str | None = None,
    ) -> None:
        readme_text = readme or (
            "A focused offline breathing companion for ESP-Mosaico.\n\n"
            "## 兼容环境与版本\nVibe Mode 0.3.0\n\n"
            "## 硬件与外设需求\n仅使用主机基础功能。\n\n"
            "## 所需配置\n离线可用，保留 ESP-Iris。\n"
        )
        fw = _irisfw_bytes("1.0.0")
        website_manifest: dict = {
            "readme": {"path": "website/README.md", "size": len(readme_text.encode()), "sha256": "1" * 64},
            "covers": [
                {"path": p, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()}
                for p, b in covers.items()
            ],
            "resources": [
                {"path": p, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()}
                for p, b in resources.items()
            ],
        }
        if attachments:
            website_manifest["attachments"] = [
                {"path": p, "size": len(b), "sha256": hashlib.sha256(b).hexdigest()}
                for p, b in attachments.items()
            ]
        manifest = {
            "schema": "mosaico-ideas/release/1",
            "project": {"title": "Demo App", "summary": "Focused offline breathing companion."},
            "firmware": {"path": "firmware/demo-v1.0.0.irisfw", "size": len(fw), "sha256": hashlib.sha256(fw).hexdigest()},
            "website": website_manifest,
        }
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("manifest.json", json.dumps(manifest))
            zf.writestr("firmware/demo-v1.0.0.irisfw", fw)
            zf.writestr("website/README.md", readme_text)
            for p, b in {**covers, **resources, **(attachments or {})}.items():
                zf.writestr(p, b)

    def test_two_promo_covers_without_native_shots_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "release.zip"
            self._build_release_zip(
                pkg,
                covers={
                    "website/covers/hero-zh.png": _png_bytes(1280, 720, (10, 20, 30)),
                    "website/covers/hero-en.png": _png_bytes(1280, 720, (30, 20, 10)),
                },
                resources={},
            )
            findings = publication_check(pkg, Path(tmp), "upload", "new", workspace=str(VIBE_ROOT))
            self.assertEqual(findings["media_summary"]["unique_native_480x480_count"], 0)
            self.assertTrue(any("Only 0 unique native 480x480" in w for w in findings["warnings"]))

    def test_zip_only_plain_attachment_leak(self):
        value = "sk-proj-" + "Ab7" * 24
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "release.zip"
            self._build_release_zip(pkg, covers={}, resources={},
                                    attachments={"extras/config.txt": value.encode()})
            out = io.StringIO()
            with contextlib.redirect_stderr(out), self.assertRaises(SystemExit):
                publication_check(pkg, Path(tmp), "upload", "new", workspace=str(VIBE_ROOT))
            self.assertIn("config.txt:1: possible API key", out.getvalue())
            self.assertNotIn(value, out.getvalue())

    def test_duplicate_renamed_native_screenshots_flagged_by_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "release.zip"
            same_shot = _png_bytes(480, 480, (15, 25, 35))
            self._build_release_zip(
                pkg,
                covers={"website/covers/hero.png": _png_bytes(1280, 720, (10, 20, 30))},
                resources={
                    "website/resources/shot-a.png": same_shot,
                    "website/resources/shot-b.png": same_shot,
                },
            )
            findings = publication_check(pkg, Path(tmp), "upload", "new", workspace=str(VIBE_ROOT))
            self.assertEqual(len(findings["resources"]), 2)
            self.assertEqual(findings["media_summary"]["unique_native_480x480_count"], 1)
            self.assertEqual(len(findings["media_summary"]["duplicate_image_groups"]), 1)
            self.assertTrue(any("Duplicate listing image content" in w for w in findings["warnings"]))
            self.assertTrue(any("Only 1 unique native 480x480" in w for w in findings["warnings"]))

    def test_r60_preview_never_overwrites_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "shot.png"
            other = Path(tmp) / "other.png"
            src.write_bytes(_png_bytes(480, 480, (12, 18, 28)))
            other.write_bytes(b"existing file")
            for output in (src, other):
                with self.subTest(output=output):
                    original = output.read_bytes()
                    with self.assertRaises(FileExistsError):
                        render_r60_overlay(src, output)
                    self.assertEqual(output.read_bytes(), original)

    def test_r60_corner_risk_detection_and_overlay_export(self):
        clean_shot = _png_bytes(480, 480, (12, 18, 28))
        risky_shot = _png_bytes(480, 480, (12, 18, 28), corner_box=(250, 250, 250))
        self.assertFalse(check_r60_corner_clipping(clean_shot)["r60_risk"])
        risky_rep = check_r60_corner_clipping(risky_shot)
        self.assertTrue(risky_rep["r60_risk"])
        self.assertIn("top_left", risky_rep["flagged_corners"])

        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "shot.png"
            out = Path(tmp) / "shot-r60.png"
            src.write_bytes(risky_shot)
            overlay_rep = render_r60_overlay(src, out)
            self.assertTrue(out.is_file())
            self.assertTrue(overlay_rep["r60_risk"])
            self.assertIn("top_left", overlay_rep["flagged_corners"])
            with Image.open(out) as rendered:
                self.assertEqual(rendered.size, (480, 480))

    def test_end_to_end_publication_check_reports_covers_resources_source_and_deliverable_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            pkg = Path(tmp) / "release.zip"
            src_zip = _make_zip_bytes(_clean_source_entries("demo_app-v1.0.0", mode="complete_project"))
            self._build_release_zip(
                pkg,
                covers={"website/covers/hero.png": _png_bytes(1280, 720, (10, 20, 30))},
                resources={
                    "website/resources/shot-1.png": _png_bytes(480, 480, (10, 30, 50)),
                    "website/resources/shot-2.png": _png_bytes(480, 480, (50, 30, 10)),
                },
                attachments={"website/attachments/demo_app-v1.0.0-source.zip": src_zip},
            )
            findings = publication_check(pkg, Path(tmp), "upload", "new", workspace=str(VIBE_ROOT))
            self.assertEqual(len(findings["covers"]), 1)
            self.assertEqual(len(findings["resources"]), 2)
            self.assertEqual(findings["media_summary"]["unique_native_480x480_count"], 2)
            self.assertTrue(findings["source_archives"][0]["ok"])
            ds = findings["deliverable_status"]
            self.assertTrue(ds["release_zip_valid"])
            self.assertEqual(ds["source_archive_verified"], "verified")
            self.assertEqual(ds["device_tested_firmware"], "not_verified_by_offline_tool")


class CopyPurityAndDeliverableStatusTests(unittest.TestCase):
    def test_internal_publisher_notes_and_c_symbols_warn_in_website_readme(self):
        warnings: list[str] = []
        text = (
            "# 静息呼吸\n\n"
            "单语 16:9 演示视频可在网页编辑器图库第 2 位起上传。\n"
            "退出时调用 iris_ota_support_enter_recovery() 返回 Vibe Mode。\n"
        )
        warn_storefront_content("website/README.md", text, {}, "new", warnings, skip_image_count_warning=True)
        self.assertTrue(any("internal publisher workflow" in w for w in warnings))
        self.assertTrue(any("low-level C API symbol" in w for w in warnings))

    def test_shared_info_private_secret_anti_pattern_flagged_in_listing_and_code(self):
        for bad_doc in (
            "在 Vibe Mode → 设置 → 共享信息中，将 ai_pulse_token 设为局域网令牌。\n",
            "In Vibe Mode → Settings → Shared Info, add xai_api_key with your API key.\n",
            "在 Vibe Mode → 设置 → 共享信息（Shared information）中新增键值：\n- Key：vkq_key\n- Value：你的访问令牌\n",
        ):
            warns: list[str] = []
            warn_storefront_content("website/README.md", bad_doc, {}, "new", warns, skip_image_count_warning=True)
            self.assertTrue(any("Shared Info" in w for w in warns), (bad_doc, warns))

        for safe_doc in (
            "不要把 API Key 或访问令牌放入 Vibe Mode 的共享信息（Shared Info）。\n",
            "Never put personal API keys or access tokens in Shared information.\n",
            "板子会将自己的令牌保存在 IDEA 的私有存储中，而不是 Shared Info 中。\n",
            "在 Vibe Mode → 设置 → 共享信息中设置 weather_city 为 Shanghai。\n",
        ):
            warns = []
            warn_storefront_content("website/README.md", safe_doc, {}, "new", warns, skip_image_count_warning=True)
            self.assertFalse(any("Shared Info" in w for w in warns), (safe_doc, warns))

        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            src = proj / "config.c"
            src.write_text(
                'void load(void) {\n'
                '    mosaico_shared_get("wifi_password", pwd, sizeof(pwd));\n'
                '    mosaico_shared_get("weather_city", city, sizeof(city));\n'
                '}\n',
                encoding="utf-8",
            )
            errs: list[str] = []
            _audit_hygiene(proj, [src], errs)
            self.assertFalse(errs, errs)

            src.write_text(
                'void load(void) { mosaico_shared_get("xai_api_key", buf, sizeof(buf)); }\n',
                encoding="utf-8",
            )
            _audit_hygiene(proj, [src], errs)
            self.assertTrue(any("mosaico_shared_get()" in e and "xai_api_key" in e for e in errs), errs)

    def test_deliverable_status_tracks_git_commit_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "app"
            proj.mkdir()
            (proj / "mosaico-ideas.json").write_text("{}", encoding="utf-8")
            # No git repo yet
            st0 = build_deliverable_status(proj, release_zip_valid=True, source_archives=[])
            self.assertEqual(st0["reproducible_source_commit"], "no_commit_or_no_git")
            self.assertEqual(st0["source_archive_verified"], "not_attached")

            subprocess.run(["git", "-C", str(proj), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(proj), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(proj), "config", "user.name", "Test"], check=True)
            # Initialized repo with no commits yet
            st1 = build_deliverable_status(proj, release_zip_valid=None, source_archives=[{"ok": False}])
            self.assertEqual(st1["reproducible_source_commit"], "no_commit_or_no_git")
            self.assertEqual(st1["source_archive_verified"], "failed")

            subprocess.run(["git", "-C", str(proj), "add", "mosaico-ideas.json"], check=True)
            subprocess.run(["git", "-C", str(proj), "commit", "-q", "-m", "init"], check=True)
            st2 = build_deliverable_status(proj, release_zip_valid=True, source_archives=[{"ok": True}])
            self.assertEqual(st2["reproducible_source_commit"], "committed")
            self.assertIsNotNone(st2["git_head"])
            self.assertEqual(st2["source_archive_verified"], "verified")

            (proj / "dirty.txt").write_text("changed", encoding="utf-8")
            st3 = build_deliverable_status(proj, release_zip_valid=True, source_archives=[{"ok": True}])
            self.assertEqual(st3["reproducible_source_commit"], "dirty_working_tree")


class E2ERegressionFixesTests(unittest.TestCase):
    def test_audit_repo_ignores_build_sim_and_detect_cli_accepts_vibe_root_launcher(self):
        from audit_repo import _IGNORED_DIRS
        from ideas_release_tool import detect_cli

        self.assertIn("build-sim", _IGNORED_DIRS)
        res = detect_cli(VIBE_ROOT, str(VIBE_ROOT / "mosaico.py"), None)
        self.assertTrue(res["selected_cli"].endswith("submodule/esp-mosaico-utils/mosaico-tools/mosaico.py"))


if __name__ == "__main__":
    unittest.main()
