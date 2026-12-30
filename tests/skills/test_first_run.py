"""Offline onboarding checks in disposable directories."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]


def run(root, *args, ok=True):
    result = subprocess.run(args, cwd=root, text=True, capture_output=True,
                            env=dict(os.environ, GIT_ALLOW_PROTOCOL="", UV_OFFLINE="1",
                                     PYTHONDONTWRITEBYTECODE="1"))
    assert (result.returncode == 0) == ok, result.stderr
    return result.stdout + result.stderr


def test_missing_utils_in_archive_and_git(tmp_path):
    shutil.copy(ROOT / "mosaico.py", tmp_path)
    cli = [sys.executable, "mosaico.py", "doctor"]
    archive = run(tmp_path, *cli, ok=False)
    assert "no Git metadata" in archive and "submodule update" not in archive
    run(tmp_path, "git", "init", "-q")
    assert "submodule update --init" in run(tmp_path, *cli, ok=False)
    (tmp_path / "submodule/esp-mosaico-utils/.git").mkdir(parents=True)
    assert "local edits" in run(tmp_path, *cli, ok=False)


def test_export_uses_committed_files_and_detects_changes(tmp_path):
    root = tmp_path / "repo"
    (root / "tools").mkdir(parents=True)
    script = "tools/workspace_archive.py"
    shutil.copy(ROOT / script, root / script)
    run(root, "git", "init", "-q")
    run(root, "git", "add", script)
    run(root, "git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
        "commit", "-qm", "initial")
    (root / "private.txt").write_text("untracked")
    archive = tmp_path / "fixture.zip"
    run(root, sys.executable, script, "--output", archive)
    target = tmp_path / "unpacked"
    shutil.unpack_archive(archive, target)
    assert not (target / "private.txt").exists()
    run(target, sys.executable, script, "--verify", ".")
    (target / script).write_text("changed")
    assert "Missing or changed" in run(root, sys.executable, script, "--verify", target, ok=False)


@pytest.mark.parametrize("forbidden", ["git config --global", "pip config set global.", "git submodule update --init --recursive -f"])
def test_setup_preserves_user_configuration(forbidden):
    for page in (ROOT / ".agents/skills/espressif-env-setup").rglob("*.md"):
        assert forbidden not in page.read_text(), page
