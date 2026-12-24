---
name: mosaico-demo-port
description: >
  Migrate an existing HTML/Canvas prototype, desktop app, LVGL project or other board
  firmware to a Mosaico device (网页转设备应用、移植、功能还原). Use for source mapping and parity.
  Excludes new designs from screenshots, consulting a BSP example and dependency-only
  upgrades.
---

# Port an existing application

For a separately installed copy, resolve workspace documents from the selected
Vibe root (`ESP_MOSAICO_VIBE`). See `docs/standalone-app.md` there for external
projects. Paths under `references/`, `scripts/` or `assets/` belong to this skill.

Start from a working reference and preserve its observable behavior. Stop at the
requested deliverable. A port alone does not authorize board writes or publishing.

## 1. Identify the source

- Follow [source analysis](references/source-analysis.md). Identify the reference
  revision, startup path, inputs, state transitions, resources and storage.
- Agree on what should match and which desktop-only features need alternatives.
  Reuse an approved design. Keep an unknown dependency visible in the report.
- For a web reference, see [web parity](references/web-parity-port.md).
  Capture the actual source before changing it.

## 2. Choose the target

Run workspace commands from the Vibe checkout. For an independent project use
the user's selected checkout or `ESP_MOSAICO_VIBE`. Read that checkout's
`AGENTS.md`, `projects/AGENTS.md` and `docs/hardware-integration.md`.

- For an existing target, keep its layout, engine, dependency pins and local
  changes. Confirm migrations before touching integration files.
- For a new GSP application, follow `docs/project-init.md`. Preview with
  `python mosaico.py project init my_app --dry-run`, then create the agreed
  project with `python mosaico.py project init my_app`.
- For games, follow `docs/game-development.md` and choose the appropriate
  `python mosaico.py game create` template.
- Work in the target project directly. Keep the source intact. Maintain a second
  export or standalone copy only when explicitly required.

## 3. Map and port one working path

Use the [platform mapping](references/platform-mapping.md) to separate business
logic from rendering, device services and input. Start with one end-to-end path
such as opening a page, changing a value and restoring it after restart.

Keep template integration, partition ownership and pinned dependencies intact.
Preserve the functional model on host and device. Avoid browser-only stand-ins
for a native implementation. Port the remaining paths in small increments.

## 4. Verify and report

Use the [parity checklist](references/parity-checklist.md) to compare the source
and target. Run applicable existing tests. For changed native UI, use the
workspace simulator before device checks. For GSP use the first native preview
in `docs/project-init.md` and `python mosaico.py project sim --project <path> --interactive`.
For games use `docs/game-development.md` and `python mosaico.py game sim --project <path>`.
Use `docs/simulator-preview.md` only for connection issues. Report coverage gaps.

For authorized device work, follow the selected workspace's `docs/mosaico-cli.md`
and `docs/project-gateway.md`. Use only `python mosaico.py` for device operations.
Record observed results separately from simulated ones. Return the target path,
changed features, verified behavior, differences and remaining limitations.
