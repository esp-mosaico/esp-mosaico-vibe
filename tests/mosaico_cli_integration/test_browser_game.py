"""Opt-in end-to-end Chromium test. See tests/skills/client-matrix.md."""
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

import pytest

ROOT = Path(__file__).resolve().parents[2]
pytestmark = pytest.mark.skipif(os.environ.get("MOSAICO_BROWSER_TEST") != "1",
                                reason="requires Playwright Chromium and a prepared game toolchain")


@pytest.fixture
def preview(tmp_path):
    tools = Path(os.environ.get("MOSAICO_BROWSER_TOOLS", ROOT / "submodule/esp-mosaico-utils/mosaico-tools"))
    config = json.loads((ROOT / ".mosaico.json").read_bytes())
    config["dependencies"] = {k: str(ROOT / v) for k, v in config["dependencies"].items()}
    config["dependencies"]["esp_iris"] = str(tools.parent / "ESP-Iris")
    config["workspace"]["init_template"] = str(tools / "templates/hello_world/mosaico-template.json")
    config["workspace"]["run_dir"] = str(ROOT / config["workspace"]["run_dir"])
    if os.environ.get("MOSAICO_BROWSER_ENGINE"):
        config["dependencies"]["raylib"] = os.environ["MOSAICO_BROWSER_ENGINE"]
    (tmp_path / ".mosaico.json").write_text(json.dumps(config))
    cli = [sys.executable, str(tools / "mosaico.py"), "--workspace", str(tmp_path), "game"]
    subprocess.run([*cli, "create", "browser_probe"], cwd=tmp_path, check=True, timeout=90)
    project = tmp_path / "projects/browser_probe"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen([*cli, "sim", "--project", str(project), "--port", str(port)],
                            cwd=tmp_path, start_new_session=True)
    try:
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline and proc.poll() is None:
            try:
                with urlopen(url + "/api/v1/state", timeout=1) as response:
                    assert json.load(response)["game_id"] == "browser_probe"
                break
            except (URLError, TimeoutError):
                time.sleep(.1)
        else:
            pytest.fail(f"Preview did not start, exit={proc.poll()}")
        yield url, project
    finally:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], check=False)
        else:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        proc.wait(timeout=10)


def test_browser_input_and_component_reload(preview):
    from playwright.sync_api import sync_playwright

    url, project = preview
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(has_touch=True, viewport={"width": 354, "height": 800})
        page.goto(url)
        page.wait_for_function("document.querySelector('#screen').naturalWidth === 480")
        bounds = page.locator("#screen").bounding_box()
        assert bounds["width"] == bounds["height"] == 320
        assert page.locator("#state").evaluate("el => el.scrollHeight <= el.clientHeight + 1")
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")

        def expect(**values):
            page.wait_for_function("""async expected => {
                const s = await (await fetch('/api/v1/state')).json();
                return Object.entries(expected).every(([k,v]) => s[k] === v);
            }""", arg=values, timeout=10000)

        x, y = bounds["x"], bounds["y"]
        page.mouse.move(x + 80, y + 160)
        page.mouse.down()
        expect(pointer_x=120, pointer_y=240, pointer_down=True)
        page.mouse.move(x + 240, y + 160, steps=12)
        expect(pointer_x=360, pointer_y=240, pointer_down=True)
        page.mouse.up()
        expect(pointer_down=False)
        page.mouse.down()
        expect(pointer_down=True)
        page.evaluate("window.dispatchEvent(new Event('blur'))")
        expect(pointer_down=False)
        page.mouse.up()
        cdp = page.context.new_cdp_session(page)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [
            {"x": x + 100, "y": y + 80, "id": 4}]})
        expect(pointer_down=True, pointer_x=150, pointer_y=120)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchCancel", "touchPoints": []})
        expect(pointer_down=False)

        def contacts(*points):
            response = page.request.post(url + "/api/v1/input", data={"pointers": [
                dict(track=t, x=px, y=200, pressed=down) for t, px, down in points]})
            assert response.ok

        def record():
            assert page.request.post(url + "/api/v1/control", data={"command": "record"}).ok

        record()
        contacts((7, 100, True), (0, 400, True))
        expect(pointer_down=True, pointer_x=100)
        contacts((7, 120, True), (0, 400, False))
        expect(pointer_down=True, pointer_x=120)
        contacts((7, 125, False))
        expect(pointer_down=False, pointer_x=125)
        record()
        events = page.request.get(url + "/api/v1/recording").json()["events"]
        primary = [(event["x"], event["pressed"]) for event in events
                   if event["type"] == "pointer" and event["track"] == 7]
        assert primary == [(100, True), (120, True), (125, False)]
        contacts((9, 80, True))
        expect(pointer_down=True)
        page.locator("#reset").click()
        expect(pointer_down=False)
        contacts((3, 140, True))
        expect(pointer_down=True, pointer_x=140)
        contacts()
        expect(pointer_down=False)
        header = project / "components/app_game_runtime/private/game_config.h"
        header.write_text(header.read_text().replace('"browser_probe"', '"reloaded"'))
        expect(game_id="reloaded", reload_error="")
        browser.close()
