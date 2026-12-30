"""CI-only: verify the workspace preview and the real Hello World callback."""
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops


def check_counter(scene, report):
    objects = json.loads(scene.read_bytes())["objects"]
    label = next(item for item in objects if item.get("bind") == "count")
    x, y = label["x"], label["y"]
    box = x, y, x + label["w"], y + label["h"]
    crops = []
    for name in ("before.png", "after.png"):
        with Image.open(report / name) as image:
            if image.size != (480, 480):
                raise ValueError(f"Unexpected {name} size: {image.size}")
            crops.append(image.convert("RGB").crop(box))
    if not ImageChops.difference(*crops).getbbox():
        raise ValueError("The Hello World counter did not change after the tap")


def main(project, output):
    root = Path.cwd()
    project = project.resolve()
    output.mkdir(parents=True, exist_ok=True)
    # A successful CLI exit can also mean scene-only fallback. Require a bridge session.
    with (output / "native.log").open("w") as log:
        subprocess.run([sys.executable, "mosaico.py", "project", "sim", "--project", project,
                        "--headless", "--duration", "3"], stdout=log, stderr=subprocess.STDOUT, check=True)
    lines = (output / "native.log").read_text(errors="replace").splitlines()
    phases = [json.loads(line.removeprefix("Session: "))["phase"]
              for line in lines if line.startswith("Session: ")]
    if not any(phase in ("backend_spawned", "backend_loaded") for phase in phases):
        raise RuntimeError("No native sim_bridge session in native.log")

    # project sim does not expose --scenario. Test the same resolved backend
    # with the component's scenario runner, keeping its evidence in the CI logs.
    sys.path.insert(0, str(root / "submodule/esp-mosaico-utils/mosaico-tools/tools/gsp-sim"))
    from fetch_gspc import resolve_gsp_root, resolve_gspc, resolve_sim

    component = resolve_gsp_root(project)
    if not component:
        raise RuntimeError("Missing managed ESP-GSP component")
    app = project / "components/app_hello"
    report = output / "tap"
    with (output / "scenario.log").open("w") as log:
        subprocess.run([
            sys.executable, component / "tools/sim_bridge/run.py",
            "--component-dir", component, "--project", app / "host",
            "--build-dir", project / "build-sim",
            "--gspc", resolve_gspc(gsp_root=component, project_dir=project),
            "--host", resolve_sim(gsp_root=component),
            "--scenario", Path(__file__).with_name("hello_tap.json"), "--report-dir", report,
        ], stdout=log, stderr=subprocess.STDOUT, check=True)
    if json.loads((report / "report.json").read_bytes())["status"] != "pass":
        raise RuntimeError("Native input scenario failed")
    check_counter(app / "ui/main.json", report)
    print("Hello World: native session, say_hello callback and visible counter change verified")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
