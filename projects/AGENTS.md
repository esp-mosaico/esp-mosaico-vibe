# ESP-Mosaico application rules

These rules supplement the [repository rules](../AGENTS.md) for applications in
`projects/`. Apply them to application-owned ESP-IDF modules while preserving
public API compatibility and dependency-owned code conventions.

For display, input, power and peripheral changes, follow the
[hardware integration guide](../docs/hardware-integration.md).

Read the [workspace routing table](../AGENTS.md#task-routing) and the applicable
SKILL.md first. Run the [host behavior checks](../docs/project-init.md#host-behavior-checks)
on the changed application. A display error must still start battery protection.
For a new GSP app with a phone-entered service key, use
`python mosaico.py project init <name> --phone-setup` and the [phone example](../docs/vibe-settings.md#phone-enrollment-example)
and test confirmation, rejection and removal before calling the flow complete.

## Shared device configuration

For networked apps, reuse Vibe Mode Wi-Fi via the template's `app_config_load_wifi()`
or the public `mosaico_shared_get()` reader. Follow the [settings screen checklist](../docs/vibe-settings.md#settings-screen-checklist) for new and existing apps.
Use RAM-only Wi-Fi driver storage. Never write raw system keys. Use typed Utils
APIs for explicit device-wide edits. Only direct users to a verified editor for
that field. Without either, omit the control or keep changes temporary. Keep only
app-specific fields in app NVS. Never log credentials. Verify changing the
network in Vibe Mode takes effect on next launch without provisioning the app again.

For time sync, service credentials and task ownership see
[application services](../docs/application-services.md).

## Development Guidelines

1. **Organize components by responsibility and keep `app_main()` minimal.** `app_main()` handles initialization, dependency wiring, and startup sequencing only. Keep component dependencies acyclic.
2. **Define clear public interfaces.** Put public headers in `include/` and internal headers in private include paths; never include another component's private headers. Keep component READMEs concise and explicit: responsibilities, dependencies, public API contracts (ownership, lifecycle, calling context, thread safety, timeouts, errors, units/ranges), and minimal usage.
3. **Separate application and third-party components.** Place app modules under `components/app_*`. Never modify `managed_components/` or `submodule/` directly.
4. **Encapsulate module state.** Use private contexts instead of cross-module `extern` globals. Prefer composition and keep source files focused and reviewable (generally under 1500 lines).
5. **Handle failures explicitly.** Check fallible calls, handle allocation failures, and roll back partial initialization. Document resource ownership, lifetimes, and synchronization for shared state.
6. **Keep Git workflow clean.** Check `git status`, current branch, and existing diffs before starting; use a separate branch per task (`feat/...`, `fix/...`) or separate worktrees under `projects/` for parallel work, and keep commits focused.

Project creation initializes an independent Git repository on `main` with `tools/quality/`
configuration (without staging, committing, or installing hooks).

## Debugging Guidelines

1. **Prefer structured CLI/RPC evidence** (`mosaico.py iris device-status`, `logs`, `memory`, `crash`) over guesswork. Save full logs/core dumps to files and read bounded excerpts.
2. **Automate repetitive checks** via simulator scripts and bounded assertions with explicit timeouts.
3. **Use screenshots purposefully** (`mosaico.py iris screenshot`) to inspect layout/rendering at key states rather than after every trivial step. Test real UI interactions instead of bypassing them with direct logic calls.

## Stack, memory, and settings

- Avoid local arrays or structs larger than 128 bytes on task stacks unless justified by the full call-chain stack budget. Prefer instance-owned buffers, pools, or ring buffers in hot paths—do not move mutable buffers to hidden globals or repeat heap allocations in latency-sensitive paths.
- To reuse Vibe Mode Wi-Fi credentials, brightness, language, or non-sensitive custom shared keys, follow [Vibe settings](../docs/vibe-settings.md) (`mosaico_shared_get()` for `sysmeta/shared`; read-only access for `sysmeta/vibe_prefs`). Never store personal API keys, tokens, passwords, or certificates in `sysmeta/shared`, and never erase `sysmeta`.

- ESP32-S31 has `512 KB` of internal SRAM and a `16 MB` NOR Flash budget. Keep
  internal SRAM free for Wi-Fi, TLS, audio DMA and RTOS stacks. Place decoded
  images, font/glyph caches, audio ring buffers and large arenas in PSRAM, and
  verify large embedded assets fit within `16 MB` NOR Flash alongside the
  retained `vibe_mode` prefix.

## NAND file storage

- Access board NAND only through the BSP's `mosaico_nand_storage` component (`CONFIG_MOSAICO_NAND_STORAGE_ENABLE`, mounted at `/nand` via `mosaico_nand_storage_mount()`) from `submodule/esp-mosaico-bsp`; any other LittleFS use must also take `joltwallet/littlefs` from that same BSP revision.
- Isolate application-owned files under `/nand/<app_slug>/` so multiple Ideas and Vibe Mode coexist without path collisions on the shared volume.
- Vibe Mode shares `/nand`. Never mount `bsp_nand_flash_init_blockdev()` or standalone registry `spi_nand_flash`/`littlefs` directly, and never auto-format NAND (`format_if_mount_failed` must stay off). Check the pinned BSP's `mosaico_nand_storage.h` for current storage lifecycle APIs (do not assume removed helpers such as reclaim exist).
- Before unmount or format, prevent new access, drain pending I/O and close all open files across tasks; if draining fails, postpone maintenance. Formatting requires explicit user confirmation. On unrecoverable mount errors, keep Recovery reachable or call `iris_ota_support_enter_recovery()` so Vibe Mode handles user-confirmed recovery.

## Legacy template dependency conflicts

If an older application under `projects/` fails after a submodule update with an `espressif/esp-gsp` pin conflict or an untrusted/missing local `esp_iris` extension (`MOSAICO_ESP_IRIS_ROOT`), do not edit `submodule/` or `managed_components/`. Explain the conflict and the target pinned version from `submodule/esp-mosaico-utils/mosaico-tools/gsp-toolchain.json` (and `submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/main/idf_component.yml`), confirm with the user before changing pins, and follow [Upgrading existing GSP applications](../docs/workspace-migration.md#upgrading-existing-gsp-applications) (clear stale `GSPC_EXECUTABLE` cache entries, re-run `idf.py reconfigure` and `project sim`, and use `iris system-update` when MOSGSP resources change).
