"""Exercise delivery creation and read-only verification outside the working repo."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1]


class DeliveryPaths(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.checkout = self.base / "任意名称 with spaces"
        self.scripts = self.checkout / ".agents/skills" / SKILL.name / "scripts"
        self.source = self.base / "source"
        self.source.mkdir()
        (self.source / "demo.txt").write_text("demo", encoding="utf-8")
        self.output = self.checkout / "deliverables"
        shutil.copytree(SKILL / "scripts", self.scripts, ignore=shutil.ignore_patterns("__pycache__"))
        (self.scripts.parent / "SKILL.md").touch()
        (self.checkout / "install_skills.sh").touch()
        tools = Path("mosaico-ideas-release/scripts/ideas_release_tool.py")
        target = self.checkout / ".agents/skills" / tools
        target.parent.mkdir(parents=True)
        shutil.copyfile(SKILL.parent / tools, target)

    def cli(self, *args, script="delivery.py", cwd=None, ok=True):
        result = subprocess.run([sys.executable, "-B", self.scripts / script, *args],
                                cwd=cwd or self.source, env=dict(os.environ, PYTHONUTF8="1"),
                                capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode == 0, ok, result.stderr or result.stdout)
        return json.loads(result.stdout) if ok else result.stderr

    def test_preparation_is_idempotent_and_keeps_source_clean(self):
        options = ("--slug", "timer", "prepare", "--source", self.source)
        paths = self.cli(*options)
        project = self.output / "timer"
        self.assertTrue(project.is_dir())
        self.assertEqual(paths, {"root": str(self.output), "delivery": str(project),
                                 "evidence": str(project / "evidence"),
                                 "lock": str(project / "versions.lock.json")})
        lock = Path(paths["lock"])
        lock.write_bytes(b"keep")
        self.assertEqual(self.cli(*options), paths)
        self.assertEqual(lock.read_bytes(), b"keep")
        self.assertFalse((self.source / "deliverables").exists())
        self.assertFalse((self.checkout / "examples").exists())

    def test_init_with_slug_and_legacy_directory(self):
        include = self.base / "include.json"
        include.write_text('["demo.txt"]', encoding="utf-8")
        init = ("init", "--source", self.source, "--include", include)
        for options, dest in [(("--slug", "timer"), self.output / "timer"),
                              (("--delivery", self.base / "existing"), self.base / "existing")]:
            self.assertEqual(self.cli(*options, *init)["copied"], 1)
            self.assertEqual((dest / "repo/demo.txt").read_bytes(), b"demo")
            self.assertIn("New delivery only", self.cli(*options, *init, ok=False))

    def install(self):
        installed = self.base / "home/.agents/skills"
        shutil.copytree(self.checkout / ".agents/skills", installed)
        self.scripts = installed / SKILL.name / "scripts"
        return self.scripts.parent / ".mosaico-source-root"

    def test_installed_copy_uses_recorded_checkout(self):
        marker = self.install()
        marker.write_text(str(self.checkout) + "\n", encoding="utf-8")
        paths = self.cli("--slug", "timer", "prepare")
        self.assertEqual(Path(paths["delivery"]), self.output / "timer")
        error = self.cli("--slug", "timer", "--strict", script="verify_deliverables.py", ok=False)
        self.assertIn(str(self.output / "timer"), error)
        self.assertFalse((self.base / "home/.agents/deliverables").exists())

    def test_moved_or_manual_install_and_explicit_override(self):
        marker = self.install()
        marker.write_text(str(self.base / "gone"), encoding="utf-8")
        self.assertIn("--root", self.cli("--slug", "timer", "prepare", ok=False))
        custom = self.base / "自定义 输出"
        opts = ("--root", custom, "--slug", "timer")
        self.assertEqual(Path(self.cli(*opts, "prepare")["delivery"]), custom / "timer")
        error = self.cli(*opts, script="verify_deliverables.py", ok=False)
        self.assertIn(str(custom / "timer"), error)
        self.assertFalse(self.output.exists())
        marker.unlink()
        paths = self.cli("--slug", "timer", "prepare", cwd=self.checkout / ".agents/skills")
        self.assertEqual(Path(paths["root"]), self.output)

    def test_invalid_locations_do_not_create_directories(self):
        for slug in (".", "..", ".git", "/tmp", "nested/name", r"..\escape", "C:escape"):
            self.assertIn("slug", self.cli("--slug", slug, "prepare", ok=False))
        self.assertIn("separate", self.cli("--slug", "timer", "prepare",
                                          "--source", self.checkout, ok=False))
        self.assertIn("Missing", self.cli("--slug", "unknown", "--strict",
                                         script="verify_deliverables.py", ok=False))
        self.assertFalse(self.output.exists())

    def test_link_cannot_redirect_default_output(self):
        try:
            self.output.symlink_to(self.source, target_is_directory=True)
        except OSError as exc:
            self.skipTest(str(exc))
        self.assertIn("linked", self.cli("--slug", "timer", "prepare", ok=False))
        self.assertFalse((self.source / "timer").exists())


if __name__ == "__main__":
    unittest.main()
