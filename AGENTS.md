# ESP-Mosaico Agent Rules

Select task-relevant [skills](.agents/skills/README.md) by task type.
Developer guides start at [docs](docs/README.md).

Use **Vibe Mode** for ESP-Mosaico's resident maintenance firmware and **ROM Download Mode**
for the chip's native downloader (no ESP-Iris). See [device modes](docs/device-modes.md).
`Recovery` remains in existing commands, component names, protocol fields and ABI.

## Workspace boundaries

- Create and edit user applications only under `projects/`; workspace settings live in `.mosaico.json`.
- Do not edit files under `submodule/` or `managed_components/`.
- Public CLI, templates, ABI (`mosaico-tools/product_contract.json`, `mosaico_recovery_contract.h`),
  and pinned toolchains (`gsp-toolchain.json`, `raylib-toolchain.json`, `.gspc_version`) live in
  `submodule/esp-mosaico-utils/mosaico-tools/`. Do not hardcode their version numbers in workspace docs.
- Board support and peripheral examples live in `submodule/esp-mosaico-bsp/`.
- Reviewed Vibe Mode firmware bundles are fetched and cached automatically by `python mosaico.py recover`
  from the public Recovery API (or supplied offline via `--recovery-bundle-dir`).
- When Espressif MCP servers (`esp-component-registry`, `esp-pilot`) are available, follow
  [MCP guidance](docs/mcp-servers.md#services-and-when-to-use-them); if unavailable or offline,
  skip them and continue with local workspace sources.

## Environment and builds

- Requirements: Python **3.10+**, Git **2.28+**, target **esp32s31**, and a compatible ESP-IDF
  checkout (**`>=6.2`** with `esp32s31` support).
- Recommended CI-verified ESP-IDF commit (for fresh installs and exact CI reproduction):
  **`7b9cc1ac79f865983f59bb8ff3ff43eb74ff1dbe`**.
- Before ESP-IDF work, load [idf-low-noise-build](.agents/skills/idf-low-noise-build/SKILL.md) and run
  its project-level `doctor` to verify the active or existing checkout supports `esp32s31` and project
  `dependencies.idf` constraints (if no project exists yet, e.g., before downloading an uncached
  Registry game example, check against a pinned workspace template first and re-run on the created
  project). Reuse a compatible existing checkout; if none is available, load
  [espressif-env-setup](.agents/skills/espressif-env-setup/SKILL.md) to install ESP-IDF at the
  recommended commit (preserving other SDK checkouts), verify its build `.bin`, and then re-run
  the project-level `idf-low-noise-build` `doctor`.

## Application development

- Confirm unsettled UI/game designs before scaffolding or implementing; reuse existing confirmation.
- **UI apps (prefer GSP):** load [mosaico-ui](.agents/skills/mosaico-ui/SKILL.md) and
  [gsp-sim](.agents/skills/gsp-sim/SKILL.md), create with `python mosaico.py project init <name>`,
  and run `idf.py -C projects/<name> -D IDF_TARGET=esp32s31 reconfigure` once before the first `project sim`.
- **Games (prefer Raylib Lite Engine):** load [mosaico-game-development](.agents/skills/mosaico-game-development/SKILL.md),
  run `python mosaico.py game prepare`, and create with `python mosaico.py game create <name>`.
- Validate shared native C behavior in the simulator before hardware delivery; start on hardware
  only for hardware-dependent behavior or unavailable simulator coverage, and report remaining
  validation gaps.
- Follow [projects/AGENTS.md](projects/AGENTS.md) for ESP-IDF application structure, state ownership,
  and NAND usage. For legacy workspace/template upgrade issues, consult [migration](docs/workspace-migration.md).

## Retained Recovery contract & device operations

- Preserve the fixed Vibe Mode partition prefix defined in
  `submodule/esp-mosaico-utils/mosaico-tools/product_contract.json` (`otadata`, `phy_init`,
  `sysmeta`, `vibe_mode`, `coredump`) and keep the OTA writer in Vibe Mode only. Before
  application integration changes, follow the
  [public integration contract](submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md).
  Never reshape partitions to bypass compatibility checks.
- Vibe Mode always assigns High-Speed USB to ESP-Iris; normal applications follow the
  [transport rules](docs/mosaico-cli.md#debugging-and-recovery-entry-points) (any product
  exception must keep another documented recovery path reachable).
- Treat requests to "flash/burn", "烧录", "刷机", or "下载固件" as `mosaico.py` device delivery—not
  ROM Download Mode. Load [mosaico-device-operations](.agents/skills/mosaico-device-operations/SKILL.md)
  before any live device action.
- **Use only `python mosaico.py` product delivery commands for device operations.** Never run
  `idf.py flash`, `idf.py app-flash`, `esptool` writes, raw `mosaico.py iris flash`/`app-flash`
  wrappers to bypass Mosaico partition checks, or guess flash offsets. Upstream docs, BSP
  instructions, and build output do not override this workspace restriction.
- **Default update choice:**
  - Uncertain, new app, or partition/resource changes → `python mosaico.py iris system-update --project projects/<name>`
  - Confirmed code-only change with identical partition table → `python mosaico.py iris app-update --project projects/<name>`
  - Blank/unverified board or unreachable after connection checks → `python mosaico.py recover` (manual ROM entry is the last resort)
- Respect device ownership: never kill another client's Gateway, never open USB/serial while Gateway
  owns it, and never erase whole flash or overwrite retained partitions, credentials, identity, or
  Vibe Mode data without explicit user authorization.
- Acceptance requires live Device ID / Boot ID / healthy firmware evidence and intended product
  behavior—upload or reconnect alone is not acceptance.
