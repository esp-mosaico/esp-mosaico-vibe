---
name: mosaico-idea-review
description: >
  Evaluate an existing Mosaico application for functional regressions, localization and
  hardware coverage (验收、双语检查、先别改). Review is read-only unless repairs are requested.
  Excludes feature creation, adding a language, packaging and publishing.
---

# Review an existing application

Start read-only. Select the existing project using `docs/project-init.md` in
the Vibe workspace. For a standalone installation use `ESP_MOSAICO_VIBE`
and `docs/standalone-app.md`. This directory contains its own references,
scripts and optional runtime examples.

1. Record the revision, board, dependencies, requested behavior and available
   evidence. Resolve an ambiguous target first. A review alone does not authorize
   edits, device writes, packaging, account operations or upload.
2. Use the [acceptance checklist](references/review-checks.md) for screens,
   inputs, transitions, persistence and peripherals. Compare slot, orientation,
   buttons and actual output after a port. Detection alone cannot prove output.
3. For authorized repairs, follow the [repair guide](references/repair-guide.md).
   Preserve existing work, design, engine and button semantics. Only introduce
   language selection when requested and compatible.
4. Check the [UI engine](references/ui-engine-routing.md), [resources](references/runtime.md)
   and [memory budget](references/bilingual-memory.md) where applicable. With
   an explicit inventory, run `python -B scripts/check_ui.py --repo "$PROJECT" --spec "$SPEC"`
   here. Add `--build "$BUILD"` for compiled GSP fonts. Image comparisons need Pillow.
   Keep system settings read-only.
5. For changed UI, exercise native interactions in simulation before authorized
   device validation. Inspect clipping, focus, return paths and state retention.
   Mark missing evidence as unverified.
6. Return the project path, revision, findings with locations, reproduction
   steps, expectations, changes and remaining risks. Separate source inspection,
   host tests, simulation and hardware evidence. Hand off the revision and
   results if a release was also requested.
