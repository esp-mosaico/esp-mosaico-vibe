---
name: mosaico-game-development
description: >
  Create, simulate and debug Mosaico gameplay with Raylib Lite Engine
  (新建游戏、贪吃蛇、体感滚球、碰撞、关卡、计分、联网排行榜). Includes Raylib frame pacing. Excludes decorative UI
  animation and source-platform migration analysis.
---

# Mosaico games

Before running workspace commands, check the selected root and `docs/project-init.md`.
Prepare only missing pinned dependencies for the requested stage, preserve local
edits, and resume the original task. Offline, report gaps and use verified local inputs.

Resolve the Vibe root from the workspace or `ESP_MOSAICO_VIBE`.
Use the workspace game guide (`docs/game-development.md`) as the entry point for
creation, pinned Engine technical references, simulation, Board Manager setup and
product builds. Check the pinned Registry version and revision in
`submodule/esp-mosaico-utils/mosaico-tools/raylib-toolchain.json` (initialize utils
first if absent). Keep ordinary app manifests pinned; local Engine overrides are
an explicit development choice.

**Standalone fallback.** Without a selected workspace or its checklist, use
the existing game's controls and available local sources. Keep app-specific
gain separate from device volume. Leave offline play independent of setup.
Mark missing engine, device and settings evidence unverified. Do not borrow
unrelated dependencies. The following workspace commands require a valid root.

Locate Engine references with `python mosaico.py game prepare --json`.
Use the pinned runtime unless explicitly developing the engine.

For source browsing check the matching cached example first. Use
`python mosaico.py game prepare --example <name>` only when retrieval is needed
and online. First retrieval needs a compatible ESP-IDF SDK (`>=6.2`, see
`AGENTS.md`). Stop before creating an app for a read-only request. Host
downloads may require GitHub codeload separately.

User games belong in `projects/`; runtime and reusable reference games belong
to the Engine. Use shared C gameplay/rendering on Host and device, never a
separate Python or browser renderer. Inspect real APIs before implementation.

Confirm unsettled visuals and interactions before implementing them with a
concise **editable game brief** (`docs/development-workflow.md`). For new games,
ports, full rebuilds and UI redesigns, keep all original languages and add
Simplified Chinese and English by default for menus, HUD, pause and results.
Keep existing languages for minor fixes, added screens and release-only work.
Include the settings entry in the first game brief. Keep established controls.
For a new entry prefer Pause → Settings, or Main menu → Settings. Put the
language selector there and omit empty sections. Avoid gameplay swipes and
keep the game paused on Back until Resume. Verify score and level survive.
Preserve the existing startup and fallback choices. For new games follow the
system preference by default. Add approved languages from the design brief and respect
an explicit language set (`docs/localization.md`). Verify state retention,
`480×480` `R60` corner clearance, single-board or missing-module fallback when multi-board magnetic
links or expansion controllers are optional, pause/exit path back to Vibe Mode
(`iris_ota_support_enter_recovery()`), and original game titles/artwork rather
than unauthorized commercial IP names or sprites. Exercise complete gameplay and
actual browser input before device delivery; headless success alone is
insufficient. Follow the guide's preview and hardware checks.

Classify leaderboard credentials (distinguishing one-time invite codes from
long-lived access tokens) and ordinary preferences before implementing setup,
and include an end-user configuration table (`docs/development-workflow.md`) so
players who download from Ideas without a PC can complete setup without
developer commands (`recover`, `iris system-update`, `idf.py`). Creating a blank
game scaffold early is fine for requested creation or an isolated creation test.
Use `game create <name> --dry-run` for environment checks alone. Real creation
also needs a prepared Engine or download access.
For every battery-powered game, preserve or integrate the selected Utils
battery guard in the device adapter. Check that Board Manager retains the
existing bus. Show a bilingual 20% warning over gameplay. At 5%, freeze
simulation and input, finish any save before countdown and preserve the
player's pause choice on power recovery. Test synthetic states on Host.
The default blank game and imported examples follow different creation paths.
Verify imported games separately and integrate equivalent protection if missing.
On supporting templates set `MOSAICO_BATTERY_PREVIEW` to `zh:cycle` and
`en:cycle` before native preview. Check ticks, held touches, controls and
pause retention. Keep hardware APIs out of the game model.

For game settings use `docs/vibe-settings.md#settings-screen-checklist` when available.
Separate game-specific controls such as music balance from device output volume.
Keep the pause and exit controls usable. Offline games need no setup portal.
Check the pinned Utils
`mosaico-tools/docs/application-integration.md` for product integration.
Install through the product CLI only when authorized. Keep the OTA writer
in Vibe Mode and mark healthy after the first successful frame.

## Playable preview

Prioritize device gestures and reachable touch controls. Treat keyboard bindings
as supplementary. Keep scores and controls clear of the 480×480 panel's R60
corners. Check the complete hit area at native and scaled sizes.

After implementing the first playable version, launch the interactive simulator
(pass `--port <N>` if default port `8460` is busy), open its reported loopback
URL when a browser is available and share the address. For SSH or headless hosts
follow the workspace preview troubleshooting guide. Verify actual browser input
through game state, including release and cancellation. A blank scaffold
intentionally renders black. Report it as a startup check only.

For ESP32-S31 firmware builds, set `IDF_PATH` (or pass `--idf-path`) to a
compatible ESP-IDF checkout (`>=6.2`, see `AGENTS.md`) before running `python mosaico.py game build --project projects/<name>`.
To build an `.irisfw` bundle offline without flashing a board, pass `--target iris`
and verify the resulting bundle version against `CMakeLists.txt`.

## Project languages

Include menu, HUD, pause and results in the project language plan
(`mosaico-locales.json`, see `docs/localization.md`). Confirm the design
and separate publication text and media languages with the game brief and verify each supported UI.
