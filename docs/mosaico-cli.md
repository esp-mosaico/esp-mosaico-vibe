# mosaico.py command reference

[Documentation index](README.md)

## Workspace entry points

Run commands from the selected Vibe checkout. Upstream examples document
their own environments. Keep product operations on the following paths.

| Goal | Workspace path |
| --- | --- |
| Host environment check | `python mosaico.py doctor` (activate compatible ESP-IDF `>=6.2` first via `export.sh` / `IDF_PATH` for SDK checks) |
| Native GSP preview | [First preview](project-init.md#first-native-preview) with `project sim` |
| Game tools and preview | [Game guide](game-development.md) with `game prepare` and `game sim`. Use the reported engine root. |
| Troubleshoot a running preview | [Connection diagnostics](preview-troubleshooting.md) |
| Device inspection and installation | [Gateway ownership](device-operations.md) and [update selection](#select-an-update-method). Use `iris system-update` or `iris app-update` as appropriate. |
| Ideas artifacts | [Delivery guide](ideas-release.md). Use `project package` and `project validate` locally. Only upload an authorized draft. |

Use the product CLI for device operations even when an upstream example shows direct flashing.

## Command responsibilities

Check `python mosaico.py --help` and the selected subcommand’s `--help`.
See the [Utils command guide](README.md#upstream-references) (`submodule/esp-mosaico-utils/mosaico-tools/README.md`)
and [Vibe Mode settings](vibe-settings.md). In Vibe Mode, check `python mosaico.py iris test recovery-wifi --help` for provisioning. Keep credentials out of logs. Confirm the target and authorization before writes.

## Ideas file releases

Follow [delivery and preview](ideas-release.md).

## GSP versions

Check the app manifest and dependency lock for GSP. Follow the [Utils preview guide](README.md#upstream-references) (`submodule/esp-mosaico-utils/mosaico-tools/tools/gsp-sim/README.md`) for tooling.

GSP applications bootstrap the pinned standalone GSPC compiler through utils'
`shared/gsp` using `esp-gsp-tools` (installed into an isolated Python 3.10+
environment when needed). An uncached first run needs a download; offline builds
can set `GSPC_EXECUTABLE` to an absolute path to a compatible compiler without
installing the manager. Default application versions are pinned in utils
(`submodule/esp-mosaico-utils/mosaico-tools/.gspc_version`, `gsp-toolchain.json`,
and the template's `main/idf_component.yml`). CMake selects GSPC from the
project's `.gspc_version`, a matching installed component, or
`mosaico-tools/.gspc_version`; the simulator pin remains in
`mosaico-tools/gsp-toolchain.json`. Vibe Mode uses its own lightweight UI and does
not require GSP/GSPC.

## Build tool compatibility and diagnostics

`doctor` checks ESP-IDF constraints against `tools/cmake/version.cmake` first.
Its JSON identifies that version as `idf.version` and the source as
`idf.version_source`, while `idf.reported_version` keeps the Git description
from `idf.py --version`. The latter is a fallback when the source version is
unavailable or cannot be parsed. No local `v6.2-dev` tag is needed. The low-noise
build doctor uses the same rule; Python and target checks still run.

The `.mosaico.json` `build` object accepts `"configdep": "auto"` (default),
`"on"` or `"off"`. The pinned `configdep` tool maps `CONFIG_*` references in
source files to paths that can contain Windows reserved names such as `AUX`.
Auto therefore disables this optimizer on Windows and retains IDF's default on
other hosts. Auto honors an existing `IDF_CONFIGDEP_ENABLE`; explicit on/off
overrides it. This applies to application, Vibe Mode and system-update builds.
The standalone low-noise runner uses the same platform default and accepts that
environment variable for explicit overrides. Disabling configdep retains Ninja
incremental builds, but configuration changes may recompile more source files.

Build error summaries include configdep `touch_file` failures and their following
path details, falling back to `FAILED:` context when the cause is unrecognized.
Text errors go to stderr; JSON errors include `details.diagnostic`. Complete
output remains in the log named by the error.

## Select a project and device

`--workspace` (or `MOSAICO_WORKSPACE`) selects the workspace; by default, the CLI searches upward for
`.mosaico.json`. `--project` selects the application and its Gateway session;
update commands also use that application as the build target. When omitted,
selection follows the current application directory, the workspace default
application, then the sole application candidate.

Creating a project does not change the default project, so the following commands
specify `--project` explicitly:

```sh
python mosaico.py iris list --project projects/my_app
python mosaico.py iris logs --project projects/my_app --timeout 20
python mosaico.py iris memory --project projects/my_app
python mosaico.py iris crash --project projects/my_app --archive
```

You can omit selectors for the sole available USB device or, when USB discovery
finds no candidate, the sole live paired network device. With multiple devices,
use `--device-id` or `--endpoint`. Use a Device ID verified through a live
connection. Check ownership before connecting. See [Gateway device selection](device-operations.md#device-discovery-and-selection).

## Select an update method

| Scenario | Command |
| --- | --- |
| Blank or unverified device, or neither normal nor Vibe Mode is reachable after connection checks | `python mosaico.py recover` |
| New application, partition layout/resource changes, or unsure whether layout/resources changed (recommended default) | `python mosaico.py iris system-update --project projects/my_app` |
| Confirmed application code changes only, with the complete partition table matching the device | `python mosaico.py iris app-update --project projects/my_app` |

`recover` prepares the reviewed base firmware and verifies that Vibe Mode is ready.
The target application still needs to be installed and accepted afterward. It
supports only a local Gateway. By default (`--source reviewed`), it fetches an
ABI-compatible Vibe Mode bundle from the multi-source Recovery API, verifies its
SHA-256 hashes, and caches it under
`~/.espressif/esp-mosaico/vibe-mode-firmware/<target>/<version>/` (or under
`$IDF_TOOLS_PATH` when set). Use `--recovery-version` to select a specific version,
`--offline` to reuse the newest cached bundle, `--recovery-bundle-dir PATH` (or
`MOSAICO_RECOVERY_DIR` / `recovery.bundle_dir` in `.mosaico.json`) for a local
precompiled bundle, or `--recovery-api-url` (or `MOSAICO_RECOVERY_API_URLS` /
`recovery.api_urls`) to override manifest sources. The minimum allowed version is
defined by `minimum_recovery_version` in utils' `mosaico-tools/product_contract.json`;
`iris app-update` also accepts `--recovery-version` for exact-version validation.

A `system-update` bundle built from a project contains the application, partition
table and resource images declared by the project. It preserves the fixed Vibe Mode
prefix and bootloader. A reserved but unused `game_assets` partition needs no image;
applications using external resources declare their images through CMake for inclusion
in the bundle. Use `--bundle PATH` for an existing bundle. For Vibe Mode
recovery and maintenance, see `submodule/esp-mosaico-utils/mosaico-tools/docs/recovery.md`
(or [upstream references](README.md#upstream-references))
and [device modes](device-operations.md#ideas-and-firmware-maintenance).

If the partition tables differ, `app-update` returns `partition_layout_mismatch`,
the device and build SHA-256 hashes, and a `system-update` recommendation. It does
not automatically expand the write scope or modify the project's partition table.
Reassess the update method; never reshape the intended partition layout to bypass this check.
The effective build configuration, including with `--skip-build`, and the updated
application must pass role, product, board, layout contract and Recovery ABI checks.

Before updating, use the product tools to preserve valid core dumps, structured
evidence and raw logs. Acceptance requires the same Device ID to complete normal →
Vibe Mode → normal with new Boot IDs, run the target firmware, report healthy, and
exhibit the intended product behavior. For a blank device, verify Vibe Mode readiness
before installing the application. Upload completion or reconnection alone does not
establish acceptance.
## Debugging and recovery entry points

Check ownership, connectivity and live status before selecting a [device mode](device-operations.md).
