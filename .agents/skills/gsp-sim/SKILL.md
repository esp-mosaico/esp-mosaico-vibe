---
name: gsp-sim
description: >
  Preview and exercise a GSP device app on a PC using the pinned native C backend
  (模拟器、电脑上预览、先看效果、不烧录调试). Use after selecting the project. Excludes game-engine previews,
  static design approval and physical-device acceptance.
---

# GSP application preview

Read the [product preview guide](../../../submodule/esp-mosaico-utils/mosaico-tools/tools/gsp-sim/README.md).
Follow [GSP version selection](../../../docs/mosaico-cli.md#gsp-versions)
for the app dependency, resolved component, simulator and compiler.
Select the existing project. For a new application or first-time
setup follow [first native preview](../../../docs/project-init.md#first-native-preview).
A full device build is optional. For connection issues see
[preview troubleshooting](../../../docs/simulator-preview.md).

After the first application build/reconfigure resolves the pinned ESP-GSP component:

```sh
python mosaico.py project sim --project projects/<name> --interactive
python mosaico.py project sim --project projects/<name> --headless --duration 3
```

The public command selects explicit --project, current application, valid user
default or the sole created app. No internal Vibe Mode firmware or template directory is
selected implicitly. Native sim_bridge executes the application's portable C UI;
keep board/FreeRTOS/Iris out of the scene owner's `components/<name>/host/`
adapter. The runner falls back to `pc/` for older applications. Preserve
480×480 RGB565 and the shared scene.

For `project sim`, any of `--scene`, `--scene-only`, `--frames`, `--fps`
or `--dump-ppm` bypasses the native application callbacks. Omit them for
behavior checks and recordings. Validate clicks, held input, counters and timers using the native
backend before device work. Tool resolution and preview orchestration are owned
by mosaico-tools; do not copy them into the workspace or an application.

Report the inspected flows, simulator evidence and remaining hardware-validation gaps.
