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
| [`mosaico-ui`](mosaico-ui/SKILL.md) | Implement native screens, interactions and in-app language switching, including device targets of web ports. |
| [`espressif-env-setup`](espressif-env-setup/SKILL.md) | Install a fresh ESP-IDF, ESP-AT, or ESP-ADF environment and verify the first build. |
| [`idf-low-noise-build`](idf-low-noise-build/SKILL.md) | Run low-noise ESP-IDF builds with complete logs and focused failure diagnostics. |
| [`mosaico-device-operations`](mosaico-device-operations/SKILL.md) | Diagnose live devices, install/update applications, or recover through mosaico.py with identity and outcome verification. |
| [`gsp-sim`](gsp-sim/SKILL.md) | Preview GSP apps on PC with the pinned sim_bridge by default. |
| [`mosaico-hardware`](mosaico-hardware/SKILL.md) | Identify peripherals and module requirements, map to BSP examples and verify input/output. |
| [`mosaico-power`](mosaico-power/SKILL.md) | Adapt and measure device power: DFS, display transfers, OLED colors/brightness, light sleep and wake behavior. |
| [`mosaico-game-development`](mosaico-game-development/SKILL.md) | Prefer Raylib Lite Engine for games; validate visuals and gameplay in the simulator before device validation. |
| [`mosaico-demo-port`](mosaico-demo-port/SKILL.md) | Port an existing demo while preserving behavior and matching workspace integration rules. |
| [`mosaico-frame-perf`](mosaico-frame-perf/SKILL.md) | Profile GSP Canvas frame time, rendering and memory use with comparable measurements. |
| [`mosaico-idea-icons`](mosaico-idea-icons/SKILL.md) | Design launcher artwork and export editable and raster assets. |
| [`mosaico-idea-review`](mosaico-idea-review/SKILL.md) | Review an existing application and report functional gaps. Repair only on request. |
| [`mosaico-ideas-release`](mosaico-ideas-release/SKILL.md) | Validate an existing build, package offline and manage authorized draft submissions. |

## Independent repositories

For external paths, prerequisites and handoff see [independent applications](../../docs/standalone-app.md).

The workspace reads this directory directly. For apps opened separately, run
`bash install_skills.sh --dry-run` from the Vibe root, then `bash install_skills.sh`.
The optional pack includes the five application skills at the end of the table.
Use `--core-only` to omit icons or `--copy` where symlinks are unavailable.
Use `--check` to inspect versions. `--update` replaces only outdated copies whose
contents still match a recorded installation. Back up changed or unrecorded
entries before using `--force`, which replaces all selected entries.
Review any installed legacy review-and-release workflow before retiring it.
Restart the client after installation. Set `ESP_MOSAICO_VIBE` to an absolute
workspace path for external projects that need the pinned CLI and dependencies.
