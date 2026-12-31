# ESP-Mosaico Agent Rules

Select task-relevant [skills](.agents/skills/README.md) by task type.
Developer guides start at [docs](docs/README.md).

Use **Vibe Mode** for ESP-Mosaico's retained maintenance firmware and **ROM Download Mode**
for the chip's native download program (no ESP-Iris). See [device modes](docs/device-operations.md).
`Recovery` remains in existing component names, commands, protocol fields and ABI.

Before implementation, read the primary SKILL.md from [Task routing](#task-routing).
For a generated GSP app, test the actual project even without IDF.
Use [host behavior checks](docs/project-init.md#host-behavior-checks) for
startup failures and task-specific transitions. Preserve low-charge protection
when display setup fails. For a new GSP app with phone-entered service keys, select
`python mosaico.py project init <name> --phone-setup` at creation. Preserve
the generated setup overlay and device confirmation. Exercise the [working example](docs/vibe-settings.md#phone-enrollment-example)
before adapting it. Report a mockup, tested callbacks, a running portal and
a device save separately. Do not stop at a mockup when implementation is authorized.

## Workspace boundaries

- Create and edit user applications only under `projects/`; workspace settings live in `.mosaico.json`.
- Do not edit files under `submodule/` or `managed_components/`.
- Public CLI, templates, ABI (`mosaico-tools/product_contract.json`, `mosaico_recovery_contract.h`),
  and pinned toolchains (`gsp-toolchain.json`, `raylib-toolchain.json`, `.gspc_version`) live in
  `submodule/esp-mosaico-utils/mosaico-tools/`. Do not hardcode their version numbers in workspace docs.
- Board support and peripheral examples live in `submodule/esp-mosaico-bsp/`.
  Game runtime, reference games, and native Board adapters belong to upstream
  Raylib Lite Engine (pinned Registry component; Host/example cache via `python mosaico.py game prepare`).
- Write workspace guides in English in `docs/` (indexed by `docs/README.md`), keep root English/Chinese
  READMEs aligned, and keep pinned upstream GitHub links centralized in `README*.md` and `docs/README.md`.
- Reviewed Vibe Mode firmware bundles are fetched and cached automatically by `python mosaico.py recover`
  from the public Recovery API (or supplied offline via `--recovery-bundle-dir`).
- When Espressif MCP servers (`esp-component-registry`, `esp-pilot`) are available, follow
  [MCP guidance](docs/mcp-servers.md#services-and-when-to-use-them); if unavailable or offline,
  skip them and continue with local workspace sources.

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
- Requirements: Python **3.10+**, Git **2.28+**, target **esp32s31**, and a compatible ESP-IDF
  checkout (**`>=6.2`** with `esp32s31` support).
- Recommended CI-verified ESP-IDF commit (for fresh installs and exact CI reproduction):
  **`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`**.
- Before ESP-IDF work, load [idf-low-noise-build](.agents/skills/idf-low-noise-build/SKILL.md) and run
  its project-level `doctor` to verify the active or existing checkout supports `esp32s31` and project
  `dependencies.idf` constraints (if no project exists yet, e.g., before downloading an uncached
  Registry game example, check against a pinned workspace template first and re-run on the created
  project). Reuse a compatible existing checkout; if none is available, use
  [espressif-env-setup](.agents/skills/espressif-env-setup/SKILL.md) to install ESP-IDF at the
  recommended commit without another request (overriding the skill's explicit-install trigger),
  preserving other SDK checkouts, verify a first build `.bin`, and then re-run the project-level
  `idf-low-noise-build` `doctor`.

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
| New device page, layout, interaction or in-app localization | [mosaico-ui](.agents/skills/mosaico-ui/SKILL.md) | Use UI alone for layout-only changes. Add application settings for changes to Wi-Fi management, shared persistence or enrollment. For a language change follow [localization](docs/localization.md). |
| Setting ownership, shared preferences, phone setup and credential lifecycle | [mosaico-app-settings](.agents/skills/mosaico-app-settings/SKILL.md) | Lead for configuration behavior and capability questions. For a new screen or game, support the primary route only when those behaviors are in scope. Leave styling and read-only audits to their own routes. |
| Native GSP preview on a PC | [gsp-sim](.agents/skills/gsp-sim/SKILL.md) | Requires an existing implementation. A design sketch needs no simulator. |
| Gameplay, levels, physics, score or Raylib performance | [mosaico-game-development](.agents/skills/mosaico-game-development/SKILL.md) | An animated decoration alone is UI. |
| Source mapping for an existing web, desktop or board app | [mosaico-demo-port](.agents/skills/mosaico-demo-port/SKILL.md) | Add the target UI or game route. A reference image alone is design input. |
| GSP Canvas frame time or rendering memory | [mosaico-frame-perf](.agents/skills/mosaico-frame-perf/SKILL.md) | Check the engine first. Diagnose before redesigning. |
| Camera, NAND, audio, haptics, IMU, expansion slots or board faults | [mosaico-hardware](.agents/skills/mosaico-hardware/SKILL.md) | Check module feasibility first. Add UI, game or power work as needed. Live checks require device ownership. |
| Battery, DFS artifacts, display sleep or wake failure | [mosaico-power](.agents/skills/mosaico-power/SKILL.md) | Start with the power and display path. Add profiling only for measured rendering problems. |
| Launcher artwork | [mosaico-idea-icons](.agents/skills/mosaico-idea-icons/SKILL.md) | Export assets without changing a listing unless requested. |
| Read-only acceptance, settings review, credential audits or bilingual checks | [mosaico-idea-review](.agents/skills/mosaico-idea-review/SKILL.md) | Review alone covers these checks, including shared-setting evidence. No edits, device writes or packaging. |
| Project README pair with localized screenshots, website cover design or review, Ideas listing, release ZIP, draft or published update | [mosaico-ideas-release](.agents/skills/mosaico-ideas-release/SKILL.md) | Project README work stops after the bilingual docs and image checks. Cover-only requests stop at artwork or layout review. Keep launcher icons separate and firmware-only builds on the build path. Packaging stops after local validation. |

For live diagnosis or installation follow [device operations](#device-operations-and-acceptance)
even when the user only describes a symptom. A build failure goes through the
[build workflow](#environment-and-builds) without changing the target.
For GSP implementation work, include native preview after the UI exists, including
ports, localization and mock data. Skip it for design-only requests. For a new
app or game keep UI or gameplay primary. Include application settings for
account enrollment, credentials, invite codes, certificates, isolated-network
setup or shared setting changes before proposing the first screen. Ordinary
read-only reuse of an existing Wi-Fi connection needs no extra setup route.
Keep installation commands out of end-user onboarding. For games
with motion or haptics, keep gameplay primary and check hardware feasibility.
Include display integration when diagnosing DFS artifacts. For project release preparation use
`python mosaico.py project release-check --project projects/<name> --output dist --json`.
Fix actionable authoring errors and rerun. Never invent missing inputs.
Preview the intended ZIP locally before any draft transfer.

Keep device writes, draft uploads, submission and publication separately scoped.
For review plus release, hand off the project revision and evidence.

## Application development

- For an existing [independent app](docs/standalone-app.md), preserve its repository
  layout and select the workspace and external project explicitly.
- Confirm unsettled UI/game designs before implementing; reuse existing confirmation.
- New text-bearing Ideas, ports, full rebuilds and UI redesigns default to
  Simplified Chinese and English **plus all original UI languages**. Inventory
  source and target before editing. Honor explicit user language choices.
  For a minor change, added page or release-only task, keep the app languages,
  default and fallback unchanged. Do not infer scope from the release version.
  For new designs, agree on UI languages, initial language, fallback, mockup,
  listing text and media languages once in the brief. Save the approved
  `mosaico-locales.json` for implementation and release. Follow
  [localization](docs/localization.md) for scoped acceptance. Never infer
  UI support from the launcher, website or a language getter.
- Follow [hardware integration](docs/hardware-integration.md) and use the pinned BSP.
- Every battery-powered Idea must handle low charge and protective shutdown
  in its own firmware. Preserve the template guard and UI when replacing demo
  code. Check [battery protection](docs/hardware-integration.md#battery-protection)
  even for offline games and apps without a battery indicator.
- For networked apps default to [Vibe Mode configuration](docs/vibe-settings.md).
  Reuse the template adapter and keep offline apps independent of Wi-Fi.
- Include the [settings entry](docs/vibe-settings.md#settings-entry-for-the-design-brief)
  in the first design brief. Reuse established navigation, put new language
  controls in Settings and omit empty menus. Keep UI or game design primary.
- Apply the [settings screen checklist](docs/vibe-settings.md#settings-screen-checklist)
  when designing, implementing or reviewing settings. Use the routing table
  above to distinguish layout, behavior and review.
- **UI apps (prefer GSP):** start with [project creation](docs/project-init.md),
  create with `python mosaico.py project init <name>`, and run
  `idf.py -C projects/<name> --preview -D IDF_TARGET=esp32s31 reconfigure` once before the first `project sim`.
- **Games (prefer Raylib Lite Engine):** follow [game creation](docs/game-development.md),
  run `python mosaico.py game prepare`, and create with `python mosaico.py game create <name>`.
- Preserve an existing engine, including LVGL, unless migration is requested.
  For mixed workloads choose one display and input owner.
- Exercise shared native C behavior in simulation before device checks. Start
  on hardware only for hardware-dependent behavior or unavailable simulator coverage,
  and report remaining validation gaps.
- Follow [projects/AGENTS.md](projects/AGENTS.md) for ESP-IDF application structure,
  state ownership, and NAND usage.
- Existing applications in `projects/` are not rewritten automatically when utils
  updates. On `espressif/esp-gsp` pin conflicts or missing `MOSAICO_ESP_IRIS_ROOT`,
  follow [upgrading existing GSP applications](docs/workspace-migration.md#upgrading-existing-gsp-applications)
  and [projects/AGENTS.md](projects/AGENTS.md) with user confirmation rather than
  modifying utils components or `managed_components/`.

## Retained Recovery contract & device operations

- Preserve the fixed Vibe Mode partition prefix defined in
  `submodule/esp-mosaico-utils/mosaico-tools/product_contract.json` (`otadata`, `phy_init`,
  `sysmeta`, `vibe_mode`, `coredump`) and keep the OTA writer in Vibe Mode only. Before
  application integration changes, follow the
  [public integration contract](submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md).
- Before installation or update, follow [update selection](docs/mosaico-cli.md#select-an-update-method);
  never reshape the partition layout to bypass compatibility checks.
- Vibe Mode always assigns High-Speed USB to ESP-Iris; normal applications follow
  the [transport rules](docs/mosaico-cli.md#debugging-and-recovery-entry-points) (any product
  exception must keep another documented recovery path reachable).

## Device operations and acceptance

- Resolve the destination first. For “下载固件到电脑” use the official release
  resources in [device operations](docs/device-operations.md). Do not start a
  Gateway or run recovery, including dry runs, for file retrieval.
  For ambiguous “下载固件”, ask where it should go if context cannot decide.
  “烧录”, “刷机” and installation on a selected board imply device work—not ROM Download Mode.
  Select recovery only when base firmware restoration is intended.
  Managing or importing ordinary device shared settings also belongs to device
  work (offline previews or instructions alone do not connect to a device; keep
  secrets out of shared settings).
  Before device work, load [mosaico-device-operations](.agents/skills/mosaico-device-operations/SKILL.md)
  and follow its ownership, target selection, evidence and acceptance workflow.
- **Use only `python mosaico.py` product delivery commands for device operations.** Do not invoke
  `idf.py flash`, `idf.py app-flash`, `esptool` writes or ESP-Iris device-write commands directly,
  guess flash offsets or bypass compatibility checks. Public integration docs, BSP
  flash/monitor instructions and build output do not override this workspace restriction.
- **Default update choice:**
  - Uncertain, new app, or partition/resource changes → `python mosaico.py iris system-update --project projects/<name>`
  - Confirmed code-only change with identical partition table → `python mosaico.py iris app-update --project projects/<name>`
  - Blank/unverified board or unreachable after connection checks → `python mosaico.py recover` (manual ROM entry is the last resort)
- Coordinate ownership before connecting; follow active operation/takeover records before new writes.
  Never change boards after failed explicit selection or while awaiting reconnection.
- Never stop another client's Gateway to obtain a device or open USB/serial directly
  while Gateway owns it.
- Require live identity/state evidence (Device ID / Boot ID / healthy firmware) and intended
  product behavior for acceptance; follow [evidence checks](docs/device-operations.md#live-evidence-and-next-steps).
- Preserve structured evidence/raw logs and let `mosaico.py` save valid core dumps
  before destructive operations. Upload, reconnect or reachable Vibe Mode is not acceptance.
- For provisioning and recovery, follow the device skill and
  [update selection](docs/mosaico-cli.md#select-an-update-method). Manual ROM entry is the last resort.
- Never erase the whole flash merely to restore connectivity, or overwrite credentials,
  identity, Vibe Mode data or partitions without explicit user authorization.
