---
name: gsp-sim
description: >
  Exercise a selected GSP app on a PC with its native C backend (GSP
  模拟器、电脑上预览已有工程、不烧录调试). Requires an implementation to run. Excludes concept mockups,
  game simulation and physical-device acceptance.
---

# GSP application preview

For Hello-derived apps, also run the selected Utils
`mosaico-tools/tools/check_app.py` with `--project` and `--scenario` using the
Host behavior checks in `docs/project-init.md`. This runs real controller
callbacks even without IDF. Report simulated bindings separately from native
renders. When the SDK is unavailable, still finish and test portable logic.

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

Before running `project sim` on a fresh scaffold or clean source archive, resolve the pinned `espressif/esp-gsp` component once with a compatible activated ESP-IDF environment for `esp32s31`, then run the native PC simulator:

```sh
idf.py -C projects/<name> --preview -D IDF_TARGET=esp32s31 reconfigure
python mosaico.py project sim --project projects/<name> --interactive
python mosaico.py project sim --project projects/<name> --headless --duration 3
```

Confirm that the native backend ran and exercise a real callback with visible state
change. Scene-only rendering cannot verify interactions or produce behavioral
evidence. Check clicks, held input, counters and timers as applicable. Keep
hardware dependencies outside the portable UI. Report remaining board checks.

## Project languages

If the design includes Settings, use the native controller to open it,
change language when supported, cancel and return. Verify the main state
survives and the opening gesture cannot activate controls underneath.

For bilingual project READMEs capture matching states on the same build.
Use `preview/en/home.png` and `preview/zh-CN/home.png`, plus a matching
action filename in both directories. Keep originals for source distribution.
Do not mix screenshots from different languages to reach the two-state minimum.

Read the app's `mosaico-locales.json` when present. Use the approved set for
ports, full rebuilds and UI redesigns. For small edits and release-only work,
keep existing UI languages without introducing a new plan. Exercise each locale in
the running controller, capture home and action states under `preview/<tag>/`,
and record the real locale and source in `locale-evidence.json` as specified
in `docs/localization.md`. Inspect every label for missing characters and
overflow. Repeat after a font or translation change. Select the verified `media_locale` captures for publication, independently of listing text.
