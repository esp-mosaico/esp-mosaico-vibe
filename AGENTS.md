# ESP-Mosaico Agent Rules

Select task-relevant [skills](.agents/skills/README.md) at the task level.
User guides start at [docs](docs/README.md).

Use **Vibe Mode** for ESP-Mosaico’s retained firmware and **ROM Download Mode**
for the chip’s download program. See [device modes](docs/device-operations.md).
`Recovery` remains in existing component names, commands, protocol fields and ABI.

## Repository boundaries

- User applications belong in `projects/`; settings in `.mosaico.json`.
  Public tooling/templates belong in `submodule/esp-mosaico-utils/mosaico-tools`;
  reviewed Vibe Mode firmware bundles are distributed via the multi-source
  Recovery API and cached locally on demand by `mosaico.py recover` (not checked
  into utils). Recovery staging, application integration, the public ABI and
  firmware fixtures belong in utils' `mosaico-tools/`. Current-source Vibe Mode
  work requires a separate firmware project.
- Product board support and peripheral examples belong in `submodule/esp-mosaico-bsp/`.
  Game runtime, complete reference games, behavior tests and native example Board
  adapters belong to upstream Raylib Lite Engine. Firmware uses the pinned Registry
  component; Host/example tools use the verified cache from `python mosaico.py game prepare`.
  Initialize and inspect only needed submodules. Follow the [game guide](docs/game-development.md) for native adapters and product integration.
- Keep user documentation in `docs/`, indexed by `docs/README.md`; keep root
  English/Chinese READMEs aligned and short. Component API/protocol docs stay with owners.
- Do not hardcode utils-owned component or firmware release numbers (ESP-GSP, GSPC,
  Vibe Mode, Raylib Lite Engine) in workspace docs or skills; initialize
  `submodule/esp-mosaico-utils` and read its manifests (`mosaico-tools/.gspc_version`,
  `mosaico-tools/gsp-toolchain.json`, `mosaico-tools/raylib-toolchain.json`,
  `mosaico-tools/product_contract.json`). Keep pinned upstream GitHub links centralized
  in `README*.md` and `docs/README*.md`.
- Agent guidance/tools belong in `.agents/`, shared skills in version-controlled
  `.agents/skills/`, local analysis in `.agents/analysis/`; this is not a secrecy boundary.

## Espressif MCP services

When available, use `esp-component-registry` for components and `esp-pilot` for
multimedia and Board Manager references. Before integration, follow
[MCP guidance](docs/mcp-servers.md#services-and-when-to-use-them) for source/version
checks; remote recommendations do not override this repository's workflows.

## Engineering rules

- Keep modules focused, with explicit responsibilities, ownership and data flow.
  Keep public interfaces small and implementation details private; avoid circular dependencies.
- Keep functions reviewable and source files under 1500 lines where practical.
  Split by responsibility rather than adding deeply nested branches or meeting a line limit.
- Use named constants, enums or shared configuration for domain values and resource limits.
- Check fallible operations, handle allocation failures and roll back partial initialization.
  Give mutable state and resources explicit owners and lifetimes; synchronize cross-task
  access or document a single-owner design. Document shared services and singletons.
- Follow owning-component conventions; do not rewrite upstream code solely for style.
  ESP-IDF application conventions are scoped to [projects/AGENTS.md](projects/AGENTS.md).

## Prepare only what the current task needs

1. Keep the original request, selected app and stopping point. Identify the Vibe
   root and check [workspace preparation](docs/project-init.md). A design discussion
   or source review can proceed without fetching tools or contacting devices.
2. Before calling the CLI check Utils locally. For scaffolding prepare Python,
   Git and pinned Utils. Add BSP, SDK and Host tools only for stages that need them.
   An environment check alone does not request installation.
3. Reuse matching local resources. Automatically initialize missing, accessible
   pinned dependencies for the requested operation. Preserve user changes and
   existing SDKs. Prefer an isolated checkout if a dependency conflicts.
4. With Utils present use `python mosaico.py doctor` for host issues. Interpret
   failures by stage. Verify each repair and resume the original task. If blocked,
   continue independent steps and report the missing input and remaining scope.

For restricted networks, check only required origins. Git, codeload, Registry,
Python packages and Recovery use different sources. Prefer verified local inputs
and trusted per-command overrides. Preserve global settings. Offline, skip network
probes and retries and report missing versions. Never bypass integrity checks.

## Environment and builds

- Check [stage prerequisites and evidence](docs/project-init.md#select-a-stage).
  Resolve the project using [selection rules](docs/mosaico-cli.md#select-a-project-and-device)
  before changes. Ask only about remaining ambiguity. A design discussion or
  project scaffold alone does not need an SDK installation.

- Use Python **3.10+** and Git **2.28+** for project creation, target **esp32s31**, and ESP-IDF at exactly
  **`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`**, not the latest `master`.
- Before ESP-IDF work, verify the actual checkout against the pinned SHA and load
  [build doctor/build workflow](.agents/skills/idf-low-noise-build/SKILL.md) for environment checks and builds.
- When ESP-IDF work is required and the pinned checkout is missing, use [environment setup](.agents/skills/espressif-env-setup/SKILL.md)
  and verify a first build. This repository authorizes that fresh installation without
  another request, overriding the skill's explicit-install trigger. Use standard paths
  when unspecified and preserve other SDK checkouts.

## Workspace command boundary

Use `python mosaico.py` from the selected Vibe root. The [command entry points](docs/mosaico-cli.md#workspace-entry-points)
take precedence over standalone BSP examples, nested component instructions and
engine scripts. Keep their native interfaces for their own development contexts.
Do not use a historical engine checkout or cached version as the project pin.

## Project and repository ownership

For continuation, inspect the configured projects directory, current app,
handoff and default selection. Ask only when multiple candidates remain.
Before a Git operation check `git -C <path> rev-parse --show-toplevel`,
branch, local changes and the intended remote. User code belongs to the
independent app repository. Vibe owns guides, skills and dependency pointers.
Keep upstream edits in their owning repository. Do not stage across roots
or invent a remote for a new app.

## Task routing

Choose the requested outcome, target runtime and stopping point first. Reuse
the user's project, design and device selections. Compose only the applicable
rows here. Keep skills independently usable. Resolve overlap by stage:

- A visual concept starts with UI design. For an existing implementation,
  select the native preview by runtime. An existing web app to convert starts
  with source mapping, then uses the target engine for implementation.
- For stutter identify the engine before profiling. For corruption triggered
  by DFS or wake, start with power and display configuration. Add hardware
  integration for driver or wiring issues. A request for live logs alone
  starts with device operations. Never treat a symptom as write authorization.

| User goal | Primary route | Boundary |
| --- | --- | --- |
| New device page, layout, interaction or in-app localization | [mosaico-ui](.agents/skills/mosaico-ui/SKILL.md) | For a language change follow [localization](docs/localization.md). Checking translations alone is review. |
| Native GSP preview on a PC | [gsp-sim](.agents/skills/gsp-sim/SKILL.md) | Requires an existing implementation. A design sketch needs no simulator. |
| Gameplay, levels, physics, score or Raylib performance | [mosaico-game-development](.agents/skills/mosaico-game-development/SKILL.md) | An animated decoration alone is UI. |
| Source mapping for an existing web, desktop or board app | [mosaico-demo-port](.agents/skills/mosaico-demo-port/SKILL.md) | Add the target UI or game route. A reference image alone is design input. |
| GSP Canvas frame time or rendering memory | [mosaico-frame-perf](.agents/skills/mosaico-frame-perf/SKILL.md) | Check the engine first. Diagnose before redesigning. |
| Camera, NAND, audio, haptics, IMU, expansion slots or board faults | [mosaico-hardware](.agents/skills/mosaico-hardware/SKILL.md) | Check module feasibility first. Add UI, game or power work as needed. Live checks require device ownership. |
| Battery, DFS artifacts, display sleep or wake failure | [mosaico-power](.agents/skills/mosaico-power/SKILL.md) | Start with the power and display path. Add profiling only for measured rendering problems. |
| Launcher artwork | [mosaico-idea-icons](.agents/skills/mosaico-idea-icons/SKILL.md) | Export assets without changing a listing unless requested. |
| Functional acceptance or bilingual checks | [mosaico-idea-review](.agents/skills/mosaico-idea-review/SKILL.md) | Read-only by default. No edits, device writes or packaging. |
| Ideas listing, release ZIP, draft or published update | [mosaico-ideas-release](.agents/skills/mosaico-ideas-release/SKILL.md) | Keep firmware-only builds on the build path. Packaging stops after local validation. |

For live diagnosis or installation follow [device operations](#device-operations-and-acceptance)
even when the user only describes a symptom. A build failure goes through the
[build workflow](#environment-and-builds) without changing the target.
For GSP implementation work, include native preview after the UI exists, including
ports, localization and mock data. Skip it for design-only requests. For games
with motion or haptics, keep gameplay primary and check hardware feasibility.
Include display integration when diagnosing DFS artifacts. Preview the intended
ZIP locally and review the findings before any draft transfer.

Keep device writes, draft uploads, submission and publication separately scoped.
For review plus release, hand off the project revision and evidence.

## Application development

- For an existing [independent app](docs/standalone-app.md), preserve its repository
  layout and select the workspace and external project explicitly.

- Follow [hardware integration](docs/hardware-integration.md) and use the pinned BSP.
- For networked apps default to [Vibe Mode configuration](docs/vibe-settings.md).
  Reuse the template adapter and keep offline apps independent of Wi-Fi.
- For new UI prefer GSP. Start with [project creation](docs/project-init.md)
  and `python mosaico.py project init <name>`. For a new game prefer Raylib Lite
  and use [game creation](docs/game-development.md) and `python mosaico.py game create <name>`.
  Preserve an existing engine, including LVGL, unless migration is requested.
  For mixed workloads choose one display and input owner.
- Confirm unsettled UI designs before implementation. Reuse existing approval.
  Exercise shared native behavior in simulation before device checks. Start
  on hardware for hardware-only failures and explain unavailable coverage.
- Existing applications in `projects/` are not rewritten automatically when utils
  updates. On `espressif/esp-gsp` pin conflicts or missing `MOSAICO_ESP_IRIS_ROOT`,
  follow [upgrading existing GSP applications](docs/workspace-migration.md#upgrading-existing-gsp-applications)
  and [projects/AGENTS.md](projects/AGENTS.md) with user confirmation rather than
  modifying utils components or `managed_components/`.

## Retained Recovery contract

Unless the developer approves another architecture, every application must:

- Preserve the retained firmware's immutable partition prefix and keep the OTA writer
  only in Vibe Mode. Before application integration changes, read and follow the
  [public integration contract](submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md).
- Before installation or update, follow [update selection](docs/mosaico-cli.md#select-an-update-method);
  never reshape the partition layout to bypass compatibility checks.
- Vibe Mode always assigns High-Speed USB to ESP-Iris; normal applications follow
  the [transport rules](docs/mosaico-cli.md#debugging-and-recovery-entry-points), including documented product exceptions.

## Device operations and acceptance

- Resolve the destination first. For “下载固件到电脑” use the official release
  resources in [device operations](docs/device-operations.md). Do not start a
  Gateway or run recovery, including dry runs, for file retrieval.
  For ambiguous “下载固件”, ask where it should go if context cannot decide.
  “烧录”, “刷机” and installation on a selected board imply device work.
  Select recovery only when base firmware restoration is intended.
  Before device work, load [mosaico-device-operations](.agents/skills/mosaico-device-operations/SKILL.md)
  and follow its ownership, target selection, evidence and acceptance workflow.
- Use only `python mosaico.py` for device operations. Do not invoke `idf.py flash`,
  `idf.py app-flash`, `esptool` writes or ESP-Iris device-write commands directly,
  guess flash offsets or bypass compatibility checks. Public integration docs, BSP
  flash/monitor instructions and build output do not override this workspace restriction.
- Coordinate ownership before connecting; follow active operation/takeover records before new writes.
  Never change boards after failed explicit selection or while awaiting reconnection.
- Never stop another client's Gateway to obtain a device or open USB/serial directly
  while Gateway owns it.
- Require live identity/state evidence and intended product behavior for acceptance;
  follow [evidence checks](docs/device-operations.md#live-evidence-and-next-steps).
- Preserve structured evidence/raw logs and let `mosaico.py` save valid core dumps
  before destructive operations. Upload, reconnect or reachable Vibe Mode is not acceptance.
- For provisioning and recovery, follow the device skill and
  [update selection](docs/mosaico-cli.md#select-an-update-method). Manual ROM entry is the last resort.
- Never erase the whole flash merely to restore connectivity, or overwrite credentials,
  identity, Vibe Mode data or partitions without explicit user authorization.
