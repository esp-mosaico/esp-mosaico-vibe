"""Regression tests for skill helper scripts outside mosaico-ideas-release."""
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def test_render_icon_rejects_svg_with_helpful_message(tmp_path):
    icon_script = ROOT / ".agents/skills/mosaico-idea-icons/scripts/render_icon.py"
    svg_file = tmp_path / "icon.svg"
    svg_file.write_text("<svg/>", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(icon_script), str(svg_file), "--out", str(tmp_path / "out")],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
    assert ".icon.json" in proc.stderr


def test_perf_windows_parses_gsp_perf_log_and_fails_on_empty_input():
    perf_script = ROOT / ".agents/skills/mosaico-frame-perf/scripts/perf_windows.py"
    empty = subprocess.run(
        [sys.executable, str(perf_script), "list"],
        input="I (100) main: hello\n",
        capture_output=True,
        text=True,
    )
    assert empty.returncode != 0
    gsp_log = (
        "I (1000) esp_gsp_lcd: perf: 58.4 rendered fps\n"
        "I (6000) esp_gsp_lcd: perf: 59.8 rendered fps\n"
    )
    ok = subprocess.run(
        [sys.executable, str(perf_script), "list"],
        input=gsp_log,
        capture_output=True,
        text=True,
    )
    assert ok.returncode == 0, ok.stderr
    assert "59.8" in ok.stdout
    assert "esp-gsp perf_log" in ok.stdout


def test_check_ui_accepts_scene_root_font_charset_file(tmp_path):
    check_ui_script = ROOT / ".agents/skills/mosaico-idea-review/scripts/check_ui.py"
    repo = tmp_path / "repo"
    (repo / "components/app_ui/ui").mkdir(parents=True)
    (repo / "components/app_ui/ui/main.json").write_text(
        json.dumps(
            {
                "font_charset_file": "charset.txt",
                "objects": [{"bind_target": "text", "bind": "title"}],
            }
        ),
        encoding="utf-8",
    )
    spec = tmp_path / "spec.json"
    spec.write_text(
        json.dumps(
            {
                "engine": "gsp",
                "bindings": [
                    {
                        "file": "components/app_ui/ui/main.json",
                        "path": ["objects", 0],
                        "target": "text",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    proc = subprocess.run(
        [sys.executable, "-B", str(check_ui_script), "--repo", str(repo), "--spec", str(spec)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["checks"] == 1
