---
name: mosaico-idea-review
description: >
  Evaluate an existing Mosaico application for functional regressions, localization and
  hardware coverage (验收、双语检查、先别改). Review is read-only unless repairs are requested.
  Excludes feature creation, adding a language, packaging and publishing.
---

# Review an existing Idea

For a separately installed copy, resolve workspace documents from the selected
Vibe root (`ESP_MOSAICO_VIBE`). See `docs/standalone-app.md` there for external
projects. Paths under `references/`, `scripts/` or `assets/` belong to this skill.

Resolve the app using the selected workspace's `docs/project-init.md`.
Record the evidence for each requested stage. Report unavailable hardware
checks as unverified and keep packaging outside the review.

Start read-only. Record the app revision, target board, workspace dependencies,
requested checks and behavior that must survive. Report blockers with file paths,
reproduction steps and expected results. Keep a review request free of edits,
device writes, packaging, account actions and publication.

1. Inventory screens, inputs, state transitions, storage and outputs. Use the
   [acceptance checklist](references/review-checks.md). Compare hardware routing
   before and after any port, including slot, orientation, input index and output.
   Verify each output independently. Detection alone cannot prove correct behavior.
2. For authorized repairs, preserve the user's source and local changes. Follow
   the [repair guide](references/repair-guide.md) for the relevant requirements.
   Retain the project's UI engine, design, Boot behavior and language policy.
   Use the project’s language selector only if requested
   and compatible. Do not inject a screen or require bilingual UI in routine reviews.
3. Check the [UI engine](references/ui-engine-routing.md), [resource inventory](references/runtime.md)
   and [memory budget](references/bilingual-memory.md) as applicable. Run
   `python -B scripts/check_ui.py --repo "$PROJECT" --spec "$SPEC"` from this
   directory with an explicit inventory. Add `--build "$BUILD"` for built GSP fonts.
   Use Pillow when comparing images. Keep device settings read-only.
4. Exercise changed native behavior in the simulator before device validation.
   Check text clipping, focus, return paths and state retention. Record missing
   coverage. Require authorization for device work and follow workspace rules.
5. Return the project path, revision, findings, changes, tests and remaining risks.
   Separate source checks, simulator results and observed hardware results.
   If delivery is also requested, hand off the reviewed project and evidence.
