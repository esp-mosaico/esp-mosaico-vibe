"""Cover listing-card and firmware-version warnings used by audit and ZIP preview."""
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from audit_repo import (
    _audit_components_and_versions,
    _audit_ip_and_licenses,
    collect_firmware_release,
    warn_card_summary,
    warn_storefront_content,
    warn_title_hygiene,
    warn_version_prefix,
)
from ideas_release_tool import publication_check


def _irisfw_bytes(release: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("manifest.json", json.dumps({"release": release}))
    return buf.getvalue()


def _ideas_zip(path: Path, *, release: str, readme: str, summary: str | None = None) -> None:
    project = {"title": "Demo Idea"}
    if summary is not None:
        project["summary"] = summary
    firmware = _irisfw_bytes(release)
    manifest = {
        "schema": "mosaico-ideas/release/1",
        "project": project,
        "firmware": {"path": "firmware/app.irisfw", "size": len(firmware), "sha256": "0" * 64},
        "website": {
            "readme": {"path": "website/README.md", "size": len(readme.encode("utf-8")), "sha256": "1" * 64},
            "covers": [],
        },
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("manifest.json", json.dumps(manifest))
        archive.writestr("firmware/app.irisfw", firmware)
        archive.writestr("website/README.md", readme)


class VersionPrefixWarnings(unittest.TestCase):
    def test_leading_v_warns(self):
        warnings: list[str] = []
        warn_version_prefix({"PROJECT_VER": "v2.6.0-rc1"}, warnings)
        self.assertEqual(len(warnings), 1)
        self.assertIn("vv", warnings[0])
        self.assertIn("v2.6.0-rc1", warnings[0])

    def test_bare_version_is_clean(self):
        warnings: list[str] = []
        warn_version_prefix({"PROJECT_VER": "2.6.0-rc1", "version.txt": "1.0.0"}, warnings)
        warn_version_prefix("2.6.0-rc1", warnings)
        self.assertEqual(warnings, [])

    def test_uppercase_v_prefix_warns(self):
        warnings: list[str] = []
        warn_version_prefix("V1.0.0", warnings)
        self.assertEqual(len(warnings), 1)
        self.assertNotIn("cmake_project_ver", warnings[0])

    def test_cmake_comments_vars_and_relative_irisfw_paths(self):
        import os

        with tempfile.TemporaryDirectory() as folder:
            proj = Path(folder) / "app"
            (proj / "build").mkdir(parents=True)
            (proj / "CMakeLists.txt").write_text(
                "# set(PROJECT_VER \"v0.0.1\")\n"
                "set(PROJECT_VER \"${DYNAMIC_VER}\")\n"
                "project(demo VERSION 1.2.0)\n",
                encoding="utf-8",
            )
            (proj / "sdkconfig.application.defaults").write_text(
                'CONFIG_APP_PROJECT_VER="1.2.0"\n',
                encoding="utf-8",
            )
            (proj / "version.txt").write_text("# release tag\n1.2.0\n", encoding="utf-8")
            old_fw = proj / "build" / "a_old.irisfw"
            new_fw = proj / "build" / "z_new.irisfw"
            old_fw.write_bytes(_irisfw_bytes("0.9.0"))
            new_fw.write_bytes(_irisfw_bytes("v1.2.0"))
            os.utime(old_fw, (1_700_000_000, 1_700_000_000))
            os.utime(new_fw, (1_700_000_100, 1_700_000_100))

            errors: list[str] = []
            warnings: list[str] = []
            _, versions = _audit_components_and_versions(proj, errors, warnings)
            self.assertEqual(errors, [])
            self.assertEqual(versions["CMakeLists.txt"], "1.2.0")
            self.assertEqual(versions["sdkconfig.application.defaults"], "1.2.0")
            self.assertEqual(versions["version.txt"], "1.2.0")
            self.assertNotIn("PROJECT_VER", versions)

            cwd = Path.cwd()
            try:
                os.chdir(folder)
                rel_versions: dict[str, str] = {}
                collect_firmware_release(Path("app"), {"firmware": "build/z_new.irisfw"}, rel_versions)
                self.assertEqual(rel_versions.get(".irisfw release"), "v1.2.0")

                auto_versions: dict[str, str] = {}
                collect_firmware_release(Path("app"), {}, auto_versions)
                self.assertEqual(auto_versions.get(".irisfw release"), "v1.2.0")
            finally:
                os.chdir(cwd)


class CardSummaryWarnings(unittest.TestCase):
    def test_early_table_without_summary_warns(self):
        warnings: list[str] = []
        readme = (
            "# Character cards\n\n"
            "![Hero](cover.png)\n\n"
            "Try these looks.\n\n"
            "| Role | Look | Try |\n"
            "| --- | --- | --- |\n"
            "| A | round | tap |\n"
        )
        warn_card_summary("website/README.md", {}, readme, warnings)
        self.assertEqual(len(warnings), 1)
        self.assertIn("table", warnings[0].lower())
        self.assertIn("website/README.md", warnings[0])

        fence_warnings: list[str] = []
        warn_card_summary("website/README.md", {}, "# Demo\n\n```sh\nidf.py build\n```\n", fence_warnings)
        self.assertEqual(len(fence_warnings), 1)
        self.assertIn("code fences", fence_warnings[0])

    def test_markdown_inside_summary_warns(self):
        warnings: list[str] = []
        warn_card_summary(
            "website/README.md",
            {"summary": "See [docs](https://example.com) and ![cover](cover.png)."},
            "Plain opening paragraph that is long enough for a card.",
            warnings,
        )
        self.assertEqual(len(warnings), 1)
        self.assertIn("plain text", warnings[0])

        warnings = []
        warn_card_summary(
            "website/README.md",
            {"summary": "| Role | Look |\n| --- | --- |"},
            "",
            warnings,
        )
        self.assertEqual(len(warnings), 1)

        warnings = []
        warn_card_summary("website/README.md", {"summary": "# Heading\n\n```\ncode\n```"}, "", warnings)
        self.assertEqual(len(warnings), 1)

        empty_warnings = []
        warn_card_summary("website/README.md", {"summary": "   "}, "| A | B |\n| --- | --- |", empty_warnings)
        self.assertEqual(len(empty_warnings), 1)
        self.assertIn("empty or whitespace", empty_warnings[0])

    def test_clean_prose_or_summary_passes(self):
        warnings: list[str] = []
        lead = "A handheld character player with tap controls and offline play. " * 8
        readme = f"# Title\n\n{lead}\n\n| Role | Look |\n| --- | --- |\n"
        warn_card_summary("website/README.md", {}, readme, warnings)
        warn_card_summary(
            "website/README.md",
            {"summary": "A handheld character player with tap controls and offline play."},
            readme,
            warnings,
        )
        self.assertEqual(warnings, [])


class PublicationCheckWarnings(unittest.TestCase):
    def test_zip_catches_leading_v_and_early_table(self):
        readme = (
            "# Demo\n\n"
            "Short lead.\n\n"
            "| Role | Look | Try |\n"
            "| --- | --- | --- |\n"
        )
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "idea.zip"
            project = Path(folder) / "project"
            project.mkdir()
            _ideas_zip(package, release="v2.6.0-s31-unified-rc1", readme=readme)
            findings = publication_check(package, project, "package", "new")
        joined = "\n".join(findings["warnings"])
        self.assertIn("vv", joined)
        self.assertIn("v2.6.0-s31-unified-rc1", joined)
        self.assertIn("table", joined.lower())

    def test_zip_clean_release_and_lead_are_quiet_for_these_checks(self):
        lead = "A handheld character player with tap controls and offline play. " * 8
        readme = f"# Demo\n\n{lead}\n\n| Role | Look |\n| --- | --- |\n"
        with tempfile.TemporaryDirectory() as folder:
            package = Path(folder) / "idea.zip"
            project = Path(folder) / "project"
            project.mkdir()
            _ideas_zip(package, release="2.6.0-s31-unified-rc1", readme=readme)
            findings = publication_check(package, project, "package", "new")
        joined = "\n".join(findings["warnings"])
        self.assertNotIn("vv", joined)
        self.assertNotIn("raw table pipes", joined)


class StorefrontHygieneWarnings(unittest.TestCase):
    def test_title_hygiene_catches_versions_length_spaces_and_shouting(self):
        for bad, token in (
            ("四屏磁吸积木 Pure-Edu v8.0.3", "embeds a version string"),
            ("圣诞小屋日历 1.3.12", "embeds a version string"),
            ("机关弹珠盒 3.0", "embeds a version string"),
            (" 圣诞心愿传递站", "whitespace"),
            ("FM92.1 聆听世界的声音！！", "exclamation"),
            ("这是一个超过三十个字符的超长标题把整段宣传语和副标题全塞进来了呀", "characters"),
        ):
            warnings: list[str] = []
            warn_title_hygiene({"title": bad}, warnings)
            self.assertTrue(any(token in w for w in warnings), (bad, warnings))

        clean_warnings: list[str] = []
        for clean in ("FM92.1 环球电台", "USB 2.0 音频分析仪", "2048 数字合成", "{{应用名称}}"):
            warn_title_hygiene({"title": clean}, clean_warnings)
        self.assertEqual(clean_warnings, [])

    def test_storefront_copy_screenshots_and_whats_new(self):
        warnings: list[str] = []
        warn_storefront_content(
            "website/README.md",
            '<h1><span style="font-family: 微软雅黑;">标题</span></h1>\n\n```sh\nidf.py build\n```\n',
            {"covers": ["website/covers/hero.png"]},
            "major",
            warnings,
        )
        joined = "\n".join(warnings)
        self.assertIn("inline HTML styles", joined)
        self.assertIn("developer build commands", joined)
        self.assertIn("Only 1 listing image", joined)
        self.assertIn("What's New", joined)

        quiet: list[str] = []
        warn_storefront_content(
            "website/README.md",
            "# 示例应用\n\n## 本次更新\n\n- 新增中英双语切换与离线演示数据。\n",
            {
                "covers": ["website/covers/hero.png"],
                "resources": ["website/shots/home.png", "website/shots/play.png"],
            },
            "major",
            quiet,
        )
        self.assertEqual(quiet, [])

    def test_cjk_commercial_ip_names_enter_manual_review(self):
        with tempfile.TemporaryDirectory() as folder:
            proj = Path(folder) / "quiz_game"
            proj.mkdir()
            review: list[str] = []
            _audit_ip_and_licenses(
                proj,
                {"project": {"title": "猜奥特曼-200"}},
                [],
                review,
                die_fn=lambda msg: (_ for _ in ()).throw(AssertionError(msg)),
                release_command_fn=lambda: [sys.executable],
                uv_env_fn=dict,
            )
            self.assertTrue(any("奥特曼" in r for r in review), review)


if __name__ == "__main__":
    unittest.main()
