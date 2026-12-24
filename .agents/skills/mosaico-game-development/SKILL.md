---
name: mosaico-game-development
description: >
  Create, simulate and debug Mosaico gameplay with Raylib Lite Engine
  (新建游戏、贪吃蛇、体感滚球、碰撞、关卡、计分). Includes Raylib frame pacing. Excludes decorative UI
  animation and source-platform migration analysis.
---

# Mosaico games

Use the workspace game guide ([English](../../../docs/game-development.md) /
[简体中文](../../../docs/game-development_CN.md)) as the
single entry for creation, pinned Engine technical references, simulation,
Board Manager setup and product builds. Check the pinned Registry version and
revision in `submodule/esp-mosaico-utils/mosaico-tools/raylib-toolchain.json`
(initialize utils first if absent). Keep ordinary app manifests pinned; local Engine
overrides are an explicit development choice.

User games belong in `projects/`; runtime and reusable reference games belong
to the Engine. Use shared C gameplay/rendering on Host and device, never a
separate Python or browser renderer. Inspect real APIs before implementation.

Confirm unsettled visuals and interactions before implementing them. Exercise
complete gameplay and actual browser input before device delivery; headless
success alone is insufficient. Follow the guide's preview troubleshooting and
hardware coverage notes when those paths apply.

For inherited brightness, Wi-Fi or language, follow
[settings reuse](../../../docs/vibe-settings.md). Product integration must
preserve the [application contract](../../../submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md).
Install through the [product CLI](../../../docs/mosaico-cli.md); keep the OTA
writer in Vibe Mode and mark healthy after the first successful frame.
