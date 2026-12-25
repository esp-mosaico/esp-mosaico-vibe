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
from audit_repo import warn_card_summary, warn_version_prefix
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


class CardSummaryWarnings(unittest.TestCase):
    def test_early_table_without_summary_warns(self):
        warnings: list[str] = []
        readme = (
            "# Character cards\n\n"
            "Try these looks.\n\n"
            "| Role | Look | Try |\n"
            "| --- | --- | --- |\n"
            "| A | round | tap |\n"
        )
        warn_card_summary("website/README.md", {}, readme, warnings)
        self.assertEqual(len(warnings), 1)
        self.assertIn("table", warnings[0].lower())
        self.assertIn("website/README.md", warnings[0])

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


if __name__ == "__main__":
    unittest.main()
