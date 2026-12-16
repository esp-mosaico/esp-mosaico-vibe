# Workspace and dependency migration

[简体中文](workspace-migration_CN.md) | [Documentation index](README.md)

Move or clone the whole workspace, including each user application's independent
Git repository and the pinned utils/BSP submodules. Hello World and blank projects reference
utils, BSP and cached Engine tooling relatively. New games resolve the runtime
from the Registry without a source override. Run `python mosaico.py game prepare`
after cloning; see [game migration](game-development.md#registry-runtime-and-pinned-development-tools)
for existing apps with source overrides. Build caches contain absolute paths;
configure fresh build directories after moving the workspace or changing the
integration layout. This workspace does not provide standalone application export.

Previously generated Board Manager code also records an absolute `board_path` in
`components/gen_bmgr_codes/gen_board_metadata.yaml`. Removing only `build/` is
therefore insufficient for an already-built blank/product game. Preserve the
generated component outside `components/`, then let `game build` regenerate it
against the new workspace path. Preserve any custom Board YAML as source:

```sh
# After moving the whole workspace and discarding its old build caches:
python mosaico.py game prepare
# Only when this generated directory exists and refers to the old location:
mv projects/my_game/components/gen_bmgr_codes projects/my_game/gen_bmgr_codes.before-move
python mosaico.py game build --project projects/my_game --target native
python mosaico.py game build --project projects/my_game --target iris
```

Do not edit generated paths or add an absolute Engine `override_path` to migrate a
new Registry example. Iris wrappers are generated from the current source path;
do not reuse an old wrapper's build directory or installation bundle. Existing
apps that deliberately use an Engine checkout still need the source-override
migration described in the game guide.

## Current source layout

| Owner | Path |
| --- | --- |
| Product launcher, templates and build runner | `submodule/esp-mosaico-utils/mosaico-tools/` |
| Vibe Mode firmware bundle | Multi-source Recovery API, cached under `~/.espressif/esp-mosaico/vibe-mode-firmware/` |
| Recovery staging project | `submodule/esp-mosaico-utils/mosaico-tools/recovery/` |
| Application adapter and Recovery ABI | `submodule/esp-mosaico-utils/mosaico-tools/` |
| Shared GSP acquisition and Ideas resources | `submodule/esp-mosaico-utils/shared/` |
| Product board/peripheral examples | `submodule/esp-mosaico-bsp/` |
| Game runtime | Registry `espressif2022/raylib-lite-engine` (version pinned in utils' `mosaico-tools/raylib-toolchain.json`) |
| Host and blank-game launcher/Board tools | Verified source cache reported by `game prepare --json` |
| Published games and their private launcher/Board adapters | Registry example cache reported by `game prepare --example <name> --json` |

Vibe Mode sources and precompiled binaries are not checked into utils; `mosaico.py
recover` fetches and verifies reviewed bundles from the multi-source Recovery API
on demand (or uses `--recovery-bundle-dir` for local bundles). Source builds
require an explicit external firmware project (`--source current --source-path PATH`).
Update CMake includes, component paths,
automation and fixtures to `submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md`
(or [upstream references](README.md#upstream-references)).
Recovery component names, command names, protocol fields and ABI identifiers remain.
Do not replace every occurrence of `recovery` mechanically.

## Workspace configuration and applications

The workspace `.mosaico.json` uses `schema_version: 2`. Recreate/check its paths
against the committed configuration; the CLI rejects schema 1. Template descriptors
still use schema 1, which is independent. Keep project/device selections explicit;
creation does not change the default project.

New applications initialize Git on `main` and include shared quality configuration.
Existing applications are not rewritten automatically. Preserve their local changes
and integrate the current component structure and checks deliberately. Hello World
puts its scene/Host adapter in `components/app_hello/` and display policy in
`components/app_display/`. The blank game separates model and runtime components.
Engine example copies need the Iris wrapper before product installation; see
[game development](game-development.md).

### Upgrading existing GSP applications

Applications created from an older template pin an earlier `espressif/esp-gsp`
release in `main/idf_component.yml`, which conflicts with the updated pins in
`esp_mosaico_gsp_bundle` and `esp_mosaico_gsp_iris` after updating
`submodule/esp-mosaico-utils`. Migrate existing applications deliberately rather
than modifying utils components or `managed_components/`:

1. Align `espressif/esp-gsp` in the application's `main/idf_component.yml` to
   the pinned version in `submodule/esp-mosaico-utils/mosaico-tools/gsp-toolchain.json`
   (matching `mosaico-tools/templates/hello_world/main/idf_component.yml`).
2. If the project's root `CMakeLists.txt` does not register its local Iris
   checkout before including `mosaico_idf_project.cmake`, add `MOSAICO_ESP_IRIS_ROOT`
   and append `"${MOSAICO_ESP_IRIS_ROOT}/components/esp_iris"` to
   `EXTRA_COMPONENT_DIRS` as shown in
   `submodule/esp-mosaico-utils/mosaico-tools/templates/hello_world/README.md`.
3. Check any project `.gspc_version` file, `GSPC_EXECUTABLE` environment
   variable, and stale `GSPC_EXECUTABLE` entry in the CMake cache (remove stale
   cache entries if reconfigure reports a configuration ABI mismatch), then run
   `idf.py reconfigure` and rebuild firmware and MOSGSP resources.
4. Re-verify UI rendering and interactions with `python mosaico.py project sim`,
   and install with `python mosaico.py iris system-update` (not `app-update`)
   when resource images change. See
   `submodule/esp-mosaico-utils/mosaico-tools/docs/application-integration.md`
   for full upgrade details.

## Device and Gateway compatibility

0.2 uses Gateway API 2, Iris wire version 2, Recovery ABI 2, the
`mosaico-retained-test-2m-v2` layout and `esp-iris-system-update/0.2` bundles.
The retained partition is `vibe_mode` (`app/test`); the application partition is
`main_app` (`app/ota_0`). Old bundles cannot be migrated by changing a version string.
Old 0.1 devices/Gateways require their original environment to preserve evidence
and finish operations. Host state is isolated under `esp-mosaico/0.2`; old accounts
and resumable upload state are not automatically imported.

Before base restoration, preserve logs, valid Core Dumps and required data, release
the old owner through its normal workflow, and follow [update selection](mosaico-cli.md#select-an-update-method).
Use `mosaico.py recover` for an unverified/incompatible base, then verify live identity,
Vibe Mode readiness and the intended application across reboots. Do not erase flash
or overwrite retained identity/credentials to bypass migration checks.
For existing 0.2 Gateway history, follow [project storage](project-gateway.md#project-history-and-evidence),
including independent state/credential backups before database upgrades.

The exact ESP-IDF revision and Python/target requirements remain those in
[AGENTS.md](../AGENTS.md). Source updates do not automatically replace reviewed
prebuilt firmware or update a connected device.
