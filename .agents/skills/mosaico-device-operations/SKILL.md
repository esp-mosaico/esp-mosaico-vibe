---
name: mosaico-device-operations
description: >
  Inspect live Mosaico state, logs or screenshots, manage ordinary shared settings (管理/导入共享信息),
  or perform requested installation or recovery through mosaico.py (烧录、刷机、下载到开发板、真机日志、恢复设备).
  Excludes offline configuration review, implementation and PC previews.
---

# Mosaico Device Operations

Before running workspace commands, check the selected root and `docs/project-init.md`.
Prepare only missing pinned dependencies for the requested stage, preserve local
edits, and resume the original task. Offline, report gaps and use verified local inputs.

Resolve the selected Vibe root from the workspace or `ESP_MOSAICO_VIBE`.
Read `docs/device-operations.md` there.
Follow the workspace AGENTS.md and use only `python mosaico.py` for device work.

For file retrieval alone, follow the workspace device guide. Avoid all device
discovery, including `recover --dry-run`. Resolve an ambiguous destination first.

## Configuration scope

Follow `docs/vibe-settings.md` in the selected workspace. Check CLI and device
capabilities before managing ordinary shared text. Plan imports locally first.
Treat adding, replacing or deleting on-device
settings as device writes requiring verified board ownership and explicit user
authorization (especially replacing existing keys or deleting entries). Never
request secrets in chat or write them to shared settings. Keep Wi-Fi and
app-specific credentials in their dedicated flows. A request for instructions
or a file preview alone does not require connecting a device.

## Establish scope and target

1. Identify the requested outcome: inspect/diagnose, install/update, or recover.
   Reuse the task's project, selected device and authorization. A status/log request
   ends with evidence and diagnosis; it does not authorize reboot, update or recovery.
   A recovery request need not include installing a different application.
2. For project-scoped operations, apply the project-selection rules (`docs/mosaico-cli.md#select-a-project-and-device`).
   If the project or device is ambiguous, ask for the missing selection before
   dependent operations. Do not change configured defaults merely to run a command.
3. Inspect host ownership and discovery before connecting:

   ```sh
   python mosaico.py iris status --all --json
   python mosaico.py iris list --details --json
   ```

   `status` is passive. `list` may start/reuse the selected project Gateway but
   does not claim/connect a device; create an application first in an empty workspace.
   A discovery-only request can end here, labeling cached or unverified records as such.
4. Coordinate with other owners before connecting. Do not kill another project's
   Gateway or clear ownership to obtain access. Never take a device from another
   project without authorization. Interruption with `--force` must be within the
   authorized scope. Follow active operation/takeover records to resolution before
   starting another write; never change boards after failed explicit selection or
   during reconnect.
5. For a live operation, apply device selection (`docs/device-operations.md#device-discovery-and-selection`)
   and state evidence checks (`docs/device-operations.md#live-evidence-and-next-steps`).
   After coordinating ownership, use `iris run --project <project>` or `iris claim`
   for a handshake. Use `iris device-status --json` to confirm live identity, Boot ID
   and firmware mode; offline status alone cannot establish ROM mode or damaged firmware.

For Vibe Wi-Fi provisioning and application preference inheritance, consult
settings ownership and reuse (`docs/vibe-settings.md`); use the public
CLI for device writes and preserve stored preferences during updates.

## Inspect and diagnose

Read the CLI command reference (`docs/mosaico-cli.md#command-responsibilities`) for
`iris logs`, `iris memory` and `iris crash`; choose only evidence relevant to the issue.
Use a snapshot or bounded observation unless continuous monitoring was requested.
Read identity/state with `iris device-status --json` and existing operation records
with `iris operation-status <operation-id> --json`. For visual evidence, use
`iris screenshot <output-path> --json`, then inspect the saved device image directly.
Keep its returned identity, Boot ID, operation ID and artifact metadata with the image.
Do not obtain device data or visuals by reading or screenshotting the Gateway Web page.
Share its URL for the developer to observe when useful.

Report observed state separately from suspected causes. Preserve available logs and
core dumps; do not reboot, flash, recover or change settings merely to obtain read-only
evidence. Finish with the diagnosis, evidence paths and any necessary next action.

## Install or update an application

1. Identify the intended project/version and whether code, partition layout or external
   resources changed. Use update selection (`docs/mosaico-cli.md#select-an-update-method`):
   default to `iris system-update` for new apps, layout/resource changes, or whenever
   unsure; use `iris app-update` only for confirmed code-only changes with an identical
   full partition table. Keep the intended layout.
2. Confirm affected simulator validation is complete for UI/game delivery before installation;
   retain the documented exceptions for hardware-dependent issues or missing coverage.
   Use a verified compatible ESP-IDF build environment per AGENTS.md.
   Preserve logs and valid core dumps before
   operations that could destroy them. Blank/unverified devices need provisioning first.
3. Execute the selected update through `mosaico.py` for the selected project/device.
   Let the product command manage the Vibe Mode transition and compatibility checks.
   A layout mismatch calls for reassessing the update method, not editing partitions
   to bypass it. On disconnect or timeout, inspect the original operation record;
   do not start a competing write while its outcome is unknown.
4. Apply the linked acceptance criteria: same Device ID through normal -> Vibe Mode ->
   normal, new Boot IDs after actual reboots, ready Vibe Mode and healthy target firmware.
   A device starting in Vibe Mode/ROM first needs the corresponding readiness/identity
   evidence, then the intended normal application. Verify relevant product behavior;
   an upload or reconnect alone does not complete delivery.

## Provision or recover

Use this branch for an authorized recovery or provisioning needed for the requested
installation. First distinguish ownership/connection failures and active transitions
from evidence requiring recovery, using the state checks above.

Follow physical entry steps (`docs/device-operations.md#physical-entry`)
and history and evidence checks (`docs/device-operations.md#project-history-and-evidence`).
`iris test enter-recovery` enters existing Vibe Mode from a reachable application.
`python mosaico.py recover` writes base firmware for blank/unverified devices or when
neither normal nor Vibe Mode Iris is reachable and requires authorization. Preserve
accessible evidence before proceeding. By default (`--source reviewed`), `recover`
fetches and verifies an ABI-compatible reviewed Vibe Mode bundle from the multi-source
Recovery API and caches it locally; use `--offline`, `--recovery-version`,
`--recovery-bundle-dir` or `--recovery-api-url` for cached, pinned, local-bundle or
mirror workflows. Manual ROM entry is the last resort: when required, give the
documented physical sequence, wait for the developer to complete it, then detect and
verify the connection and resume the product command. Never substitute direct flashing
or whole-flash erase.

Verify the selected hardware identity, expected Vibe Mode version and OTA capability;
return operations to the Iris Gateway when reachable. Install and verify the intended
application if delivery is part of the task. Otherwise report Vibe Mode readiness and
the remaining application state without claiming that an application was delivered.

## Close the operation

Report the verified Device ID/Boot ID and firmware state when available, what was done,
the operation/takeover ID if present, evidence/log paths, and remaining validation gaps.
If blocked by ambiguity, ownership, physical actions or an unresolved write, name that
condition without guessing success or repeatedly starting recovery. Finish only this
task's monitoring client; do not release a shared device still needed by another client.
