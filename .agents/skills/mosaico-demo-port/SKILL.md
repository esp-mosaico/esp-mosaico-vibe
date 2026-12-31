---
name: mosaico-demo-port
description: >
  Map an existing HTML/Canvas, desktop, LVGL or other board application to Mosaico
  (网页转设备应用、移植、功能还原). Use for source analysis, platform mapping and parity. Excludes
  designs from screenshots alone, BSP example lookup and dependency-only upgrades.
---

# Port an existing application

For a GSP port preserve generated include paths and the battery timer and
polling fallback. Port the original event and timer behavior, including
mode changes. Run the selected Utils `mosaico-tools/tools/check_app.py`
with `--project` and a port-specific `--scenario` when available. Compare
both implementations and report missing transitions even if the layout matches.

For a separately installed copy, resolve workspace documents from the selected
Vibe root (`ESP_MOSAICO_VIBE`). See `docs/standalone-app.md` there for external
projects. Paths under `references/` belong to this skill.

**Standalone fallback.** Without a selected workspace or checklist, continue
source analysis with the bundled [platform mapping](references/platform-mapping.md).
Separate private fields from device preferences. Mark unavailable platform
mappings unverified and defer only steps requiring the missing dependencies.
Do not guess workspace paths from the application directory.

Start from a working reference and preserve its observable behavior. Stop at the
requested deliverable. A port alone does not authorize board writes or publishing.

## 1. Identify the source

- Follow [source analysis](references/source-analysis.md). Identify the reference
  revision, startup path, inputs, state transitions, resources and storage.
- Agree on what should match and which desktop-only features need alternatives
  in a concise **editable port brief** (`docs/development-workflow.md`).
  For any text-bearing port, inventory source and target languages before edits.
  Preserve all of them and add Simplified Chinese and English by default.
  Run `project locale-check --scope port` with the project and one
  `--original-locale` per original tag. Use `--plan-only` for the brief and
  omit it for acceptance. Respect explicit language choices (`docs/localization.md`).
  Define a usable first-launch demo or setup screen when
  external ROMs, servers or API keys are absent, and replace third-party brand
  names or copyrighted assets unless rights are confirmed. Reuse an approved
  design. Keep an unknown dependency visible in the report.
- Record the original settings entry, language picker and Back behavior in
  the port brief. Keep mature navigation. If missing and needed, choose the
  type-specific entry in `docs/vibe-settings.md` and put Language inside it.
- When mapping settings, use `docs/vibe-settings.md#settings-screen-checklist` if available.
  Preserve custom fields. Map device preferences to supported platform controls
  and verify the new navigation against the source.
- For a web reference, see [web parity](references/web-parity-port.md).
  Capture the actual source before changing it.

## 2. Choose the target

Run workspace commands from the Vibe checkout. For an independent project use
the user's selected checkout or `ESP_MOSAICO_VIBE`. Read that checkout's
`AGENTS.md`, `projects/AGENTS.md` and `docs/hardware-integration.md`.

- For an existing target, keep its layout, engine, dependency pins and local
  changes. Confirm migrations before touching integration files.
- Choose the target engine before scaffolding: use **ESP-GSP** for UI tools,
  clocks, timers, dashboards and HTML/Canvas pages; use **Raylib Lite** for
  interactive gameplay with collision, physics, levels or score loops. Confirm
  the editable port brief with the user before creating the project.
- For a new GSP application, follow `docs/project-init.md`. Dry-run the scaffold
  check with `python mosaico.py project init my_app --dry-run`, then create the
  agreed project with `python mosaico.py project init my_app` (run
  `idf.py -C projects/my_app --preview -D IDF_TARGET=esp32s31 reconfigure` once
  before the first `project sim`).
- For games, follow `docs/game-development.md` and choose the appropriate
  `python mosaico.py game create` template.
- Work in the target project directly. Keep the source intact. Maintain a second
  export or standalone copy only when explicitly required.

## 3. Map and port one working path

Use the [platform mapping](references/platform-mapping.md) to separate business
logic from rendering, device services and input. Start with one end-to-end path
such as opening a page, changing a value and restoring it after restart.

Keep template integration, partition ownership and pinned dependencies intact.
Check battery protection when replacing example controllers or importing a game.
Map the device warning, safe saves, critical input lock and cancellation. Confirm
the selected template actually supplies these before relying on defaults.
Preserve the functional model on host and device. Avoid browser-only stand-ins
for a native implementation. Port the remaining paths in small increments.

## 4. Verify and report

Use the [parity checklist](references/parity-checklist.md) to compare the source
and target. Run applicable existing tests. For changed native UI, use the
workspace simulator before device checks. For GSP use the first native preview
in `docs/project-init.md` and `python mosaico.py project sim --project <path> --interactive`.
For games use `docs/game-development.md` and `python mosaico.py game sim --project <path>`.
Use `docs/preview-troubleshooting.md` only for connection issues. Report coverage gaps.

For authorized device work, follow the selected workspace's `docs/mosaico-cli.md`
and `docs/device-operations.md`. Use only `python mosaico.py` for device operations.
Record observed results separately from simulated ones. Return the target path,
changed features, verified behavior, differences and remaining limitations.
