---
name: gsp-sim
description: >
  Exercise a selected GSP app on a PC with its native C backend (GSP
  模拟器、电脑上预览已有工程、不烧录调试). Requires an implementation to run. Excludes concept mockups,
  game simulation and physical-device acceptance.
---

# GSP application preview

Before running workspace commands, check the selected root and `docs/project-init.md`.
Prepare only missing pinned dependencies for the requested stage, preserve local
edits, and resume the original task. Offline, report gaps and use verified local inputs.

Resolve the workspace from the current Vibe root or `ESP_MOSAICO_VIBE`.
Select an implemented GSP application. Follow `docs/project-init.md` for
first preview and the pinned `submodule/esp-mosaico-utils/mosaico-tools/tools/gsp-sim/README.md`
for rendering modes. Use `docs/preview-troubleshooting.md` for connection failures.

For offline checks compare the selected app’s resolved ESP-GSP and compiler
requirements with local tools. A runnable binary or an old build directory
alone cannot establish compatibility. Do not start a build for a status request.

After the first application build/reconfigure resolves the pinned ESP-GSP component:

```sh
python mosaico.py project sim --project projects/<name> --interactive
python mosaico.py project sim --project projects/<name> --headless --duration 3
```

Confirm that the native backend ran and exercise a real callback with visible state
change. Scene-only rendering cannot verify interactions or produce behavioral
evidence. Check clicks, held input, counters and timers as applicable. Keep
hardware dependencies outside the portable UI. Report remaining board checks.
