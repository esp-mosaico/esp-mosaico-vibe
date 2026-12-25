# mosaico.py command reference

[简体中文](mosaico-cli_CN.md) | [Documentation index](README.md)

## Workspace entry points

Run commands from the selected Vibe checkout. Upstream examples document
their own environments. Keep product operations on the following paths.

| Goal | Workspace path |
| --- | --- |
| Native GSP preview | [First preview](project-init.md#first-native-preview) with `project sim` |
| Game tools and preview | [Game guide](game-development.md) with `game prepare` and `game sim`. Use the reported engine root. |
| Troubleshoot a running preview | [Connection diagnostics](preview-troubleshooting.md) |
| Device inspection and installation | [Gateway ownership](device-operations.md) and [update selection](#select-an-update-method). Use `iris system-update` or `iris app-update` as appropriate. |
| Ideas artifacts | [Delivery guide](ideas-release.md). Use `project package` and `project validate` locally. Only upload an authorized draft. |

Use the product CLI for device operations even when an upstream example shows direct flashing.

## Command responsibilities

Check `python mosaico.py --help` and the selected subcommand’s `--help`.
See the [Utils command guide](README.md#upstream-references) (`submodule/esp-mosaico-utils/mosaico-tools/README.md`)
and [device Wi-Fi setup](vibe-settings.md). In Vibe Mode, check `python mosaico.py iris test recovery-wifi --help` for provisioning. Keep credentials out of logs. Confirm the target and authorization before writes.

## Ideas file releases

Follow [delivery and preview](ideas-release.md).

## GSP versions

Check the app manifest and dependency lock for GSP. Follow the [Utils preview guide](README.md#upstream-references) (`submodule/esp-mosaico-utils/mosaico-tools/tools/gsp-sim/README.md`) for tooling.

## Select a project and device

`--workspace` selects the workspace; by default, the CLI searches upward for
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
| New application, partition layout changes or external resource changes | `python mosaico.py iris system-update --project projects/my_app` |
| Application code changes only, with the complete partition table matching the device | `python mosaico.py iris app-update --project projects/my_app` |

## Debugging and recovery entry points

Check ownership, connectivity and live status before selecting a [device mode](device-operations.md).
