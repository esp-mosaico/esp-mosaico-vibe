---
name: mosaico-game-development
description: >
  Create, simulate and debug Mosaico gameplay with Raylib Lite Engine
  (新建游戏、贪吃蛇、体感滚球、碰撞、关卡、计分). Includes Raylib frame pacing. Excludes decorative UI
  animation and source-platform migration analysis.
---

# Mosaico games

Before running workspace commands, check the selected root and `docs/project-init.md`.
Prepare only missing pinned dependencies for the requested stage, preserve local
edits, and resume the original task. Offline, report gaps and use verified local inputs.

Resolve the Vibe root from the workspace or `ESP_MOSAICO_VIBE`.
Use `docs/game-development.md` or `docs/game-development_CN.md` there.
Locate Engine references with `python mosaico.py game prepare --json`.
Use the pinned runtime unless explicitly developing the engine.

For source browsing check the matching cached example first. Use
`python mosaico.py game prepare --example <name>` only when retrieval is needed
and online. First retrieval needs the pinned SDK. Stop before creating an app
for a read-only request. Host downloads may require GitHub codeload separately.

User games belong in `projects/`; runtime and reusable reference games belong
to the Engine. Use shared C gameplay/rendering on Host and device, never a
separate Python or browser renderer. Inspect real APIs before implementation.

Confirm unsettled visuals and interactions before implementing them. Exercise
complete gameplay and actual browser input before device delivery; headless
success alone is insufficient. Follow the guide's preview and hardware checks.

Check `docs/vibe-settings.md` for inherited settings and the pinned Utils
`mosaico-tools/docs/application-integration.md` for product integration.
Install through the product CLI only when authorized. Keep the OTA writer
in Vibe Mode and mark healthy after the first successful frame.

## Playable preview

Prioritize device gestures and reachable touch controls. Treat keyboard bindings
as supplementary. Keep scores and controls clear of the 480×480 panel's R60
corners. Check the complete hit area at native and scaled sizes.

After implementing the first playable version, launch the interactive simulator,
open its reported loopback URL when a browser is available and share the address.
For SSH or headless hosts follow the workspace preview troubleshooting guide.
Verify actual browser input through game state, including release and cancellation.
A blank scaffold intentionally renders black. Report it as a startup check only.
