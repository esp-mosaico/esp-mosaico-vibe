"""Exercise the optional, non-destructive R60 preview."""
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
import pytest

SCRIPT = Path(__file__).resolve().parents[2] / ".agents/skills/mosaico-ui/scripts/overlay_r60.py"


@pytest.mark.parametrize("size", [240, 480, 960])
def test_overlay_preserves_source_and_visible_area(tmp_path, size):
    src, dst = tmp_path / "source.png", tmp_path / "mask.png"
    base = (12, 34, 56, 180)
    Image.new("RGBA", (size, size), base).save(src)
    original = src.read_bytes()
    cmd = [sys.executable, SCRIPT, "--json", "--input", src, "--output", dst]
    assert json.loads(subprocess.check_output(cmd))["radius_px"] == size // 8
    with Image.open(dst) as image:
        for x in (0, size - 1):
            for y in (0, size - 1):
                assert image.getpixel((x, y)) != base
            assert image.getpixel((x, size // 2)) == base
            assert image.getpixel((size // 2, x)) == base
        assert image.getpixel((size // 2, size // 2)) == base
    assert subprocess.run(cmd, capture_output=True).returncode != 0
    assert subprocess.run([*cmd[:-1], src], capture_output=True).returncode != 0
    assert src.read_bytes() == original


def test_reject_browser_frame(tmp_path):
    src, dst = tmp_path / "browser.png", tmp_path / "mask.png"
    Image.new("RGB", (640, 480)).save(src)
    result = subprocess.run([sys.executable, SCRIPT, "--input", src, "--output", dst],
                            capture_output=True)
    assert result.returncode != 0 and not dst.exists()
