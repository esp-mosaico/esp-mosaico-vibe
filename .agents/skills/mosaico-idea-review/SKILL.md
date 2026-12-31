---
name: mosaico-idea-review
description: >
  Evaluate an existing Mosaico application for functional regressions, localization,
  hardware, shared settings and credential handling (设置验收、密钥泄漏、验收、双语检查、先别改).
  Review is read-only unless repairs are requested.
  Excludes feature creation, adding a language, packaging and publishing.
---

# Review an existing application

For generated apps request evidence from the selected Utils
`mosaico-tools/tools/check_app.py` or equivalent checks. Include failure
of display and UI initialization, observable callback and timer changes,
and private enrollment rejection. Inspect evidence without running untrusted
project code. Missing evidence is unverified.

Start read-only. Resolve workspace guides from the selected Vibe checkout
or `ESP_MOSAICO_VIBE`. When available, use `docs/project-init.md` for selection
and `docs/standalone-app.md` for external projects.

**Standalone fallback.** Without that checkout or checklist, use the explicitly
selected app and the bundled [acceptance checklist](references/review-checks.md).
Inspect accessible sources and evidence without connecting a device. Report
missing capabilities or versions as unverified. Never substitute another
checkout or infer shared behavior from an app-local value.

1. Record the revision, board, dependencies, requested behavior and available
   evidence. Resolve an ambiguous target first. A review alone does not authorize
   edits, device writes, packaging, account operations or upload.
2. Use the [acceptance checklist](references/review-checks.md) for screens,
   inputs, transitions, persistence and peripherals. Compare slot, orientation,
   buttons and actual output after a port. Detection alone cannot prove output.
   For new Ideas, ports, full rebuilds and UI redesigns, check Simplified
   Chinese and English plus every original language unless explicitly scoped
   otherwise. For small fixes and releases compare with the existing UI only.
   Report gaps without adding languages. Separate
   locale reads, resource coverage and observed runtime switching.
   For battery-powered Ideas trace startup, the bilingual warning, write
   coordination and actual shutdown request. Record missing protection as a
   finding and distinguish untested board behavior from a failed check.
   For settings use `docs/vibe-settings.md#settings-screen-checklist` if available.
   Report pass, fail or unverified per applicable row with supporting evidence.
3. For authorized repairs, follow the [repair guide](references/repair-guide.md).
   Preserve existing work, design, engine and button semantics. Only introduce
   language selection when requested and compatible.
4. Check the [UI engine](references/ui-engine-routing.md), [resources](references/runtime.md)
   and [memory budget](references/bilingual-memory.md) where applicable. With
   an explicit inventory, run `python -B scripts/check_ui.py --repo "$PROJECT" --spec "$SPEC"`
   here. Add `--build "$BUILD"` for compiled GSP fonts. Image comparisons need Pillow.
   Review without changing the device. Check ownership and consent for device-wide edits.
5. For changed UI, exercise native interactions in simulation before authorized
   device validation. Inspect clipping, focus, return paths and state retention.
   Mark missing evidence as unverified.
6. Return the project path, revision, findings with locations, reproduction
   steps, expectations, changes and remaining risks. Separate source inspection,
   host tests, simulation and hardware evidence. Hand off the revision and
   results if a release was also requested.

## Project languages

Read `mosaico-locales.json` and `locale-evidence.json` when present.
For planned projects run `python mosaico.py project locale-check --project PATH --json`.
For existing apps add the applicable `--scope` and repeat `--original-locale`
from the pre-edit inventory in the brief. Use `docs/localization.md` for scope rules.
Compare the recorded language with actual screens and verify state retention,
restart, missing glyphs and clipping. Compare captions with the actual UI and media_locale. A different publication_locale is permitted. Report incomplete evidence honestly.
