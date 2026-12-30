# ESP-Mosaico repository skills

These shared skills are versioned with the workspace in `.agents/skills/`.
Read the [task routes](../../AGENTS.md#task-routing) for composition and stopping points.
Select each skill from the user's task and its stated scope. A task may use several
skills, but each skill must remain independent: no peer names, discovery, loading,
or links to another skill's instructions or resources. Keep its own prerequisites,
workflow and outputs explicit; reference shared docs, source and tools directly.
Developer-facing guides start at the [documentation index](../../docs/README.md).

## Skill list

| Skill | Purpose |
|-------|---------|
| [`mosaico-ui`](mosaico-ui/SKILL.md) | Design or implement native screens, interactions and in-app language switching. |
| [`mosaico-app-settings`](mosaico-app-settings/SKILL.md) | Define shared device preferences, app-owned fields, phone setup and credential lifecycle. |
| [`espressif-env-setup`](espressif-env-setup/SKILL.md) | Install a fresh ESP-IDF, ESP-AT, or ESP-ADF environment and verify the first build. |
| [`idf-low-noise-build`](idf-low-noise-build/SKILL.md) | Run low-noise ESP-IDF builds with complete logs and focused failure diagnostics. |
| [`mosaico-device-operations`](mosaico-device-operations/SKILL.md) | Inspect live devices, manage shared settings, install or recover with verified ownership. |
| [`gsp-sim`](gsp-sim/SKILL.md) | Run an existing GSP project on a PC with native callbacks. |
| [`mosaico-hardware`](mosaico-hardware/SKILL.md) | Check module feasibility, slot conflicts and BSP driver integration. |
| [`mosaico-power`](mosaico-power/SKILL.md) | Implement low battery alerts and protective shutdown. Diagnose DFS, display power, sleep and wake behavior. |
| [`mosaico-game-development`](mosaico-game-development/SKILL.md) | Build, simulate and profile Raylib Lite gameplay. |
| [`mosaico-demo-port`](mosaico-demo-port/SKILL.md) | Map existing application behavior to Mosaico and compare parity. |
| [`mosaico-frame-perf`](mosaico-frame-perf/SKILL.md) | Profile frame time, stalls and memory use in existing GSP Canvas apps. |
| [`mosaico-idea-icons`](mosaico-idea-icons/SKILL.md) | Design launcher artwork and export editable and raster assets. |
| [`mosaico-idea-review`](mosaico-idea-review/SKILL.md) | Review an existing application and report functional gaps. Repair only on request. |
| [`mosaico-ideas-release`](mosaico-ideas-release/SKILL.md) | Check website covers, prepare and validate an Ideas ZIP or manage an authorized draft. |

## Independent repositories

For external paths, prerequisites and handoff see [independent applications](../../docs/standalone-app.md).

The workspace reads this directory directly. For apps opened separately, run
`bash install_skills.sh --dry-run` from the Vibe root, then `bash install_skills.sh`.
Use `bash install_skills.sh --list` to see available names. Repeat `--skill NAME`
to select just those skills, including for `--check` and `--update`. Keep the
same `--copy` setting for checks. Switch modes with `--update`. This installs
instructions for the user account, not an SDK or a workspace.
The optional pack includes `mosaico-app-settings` plus the five application skills at the end of the table.
Use `--core-only` to omit icons or `--copy` where symlinks are unavailable.
Use `--check` to inspect versions. `--update` replaces only outdated copies whose
contents still match a recorded installation. Back up changed or unrecorded
entries before using `--force`, which replaces all selected entries.
Review any installed legacy review-and-release workflow before retiring it.
Restart the client after installation. Set `ESP_MOSAICO_VIBE` to an absolute
workspace path for external projects that need the pinned CLI and dependencies.
