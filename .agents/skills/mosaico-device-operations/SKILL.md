---
name: mosaico-device-operations
description: >
  Inspect live Mosaico state, logs or screenshots and perform requested installation or
  recovery through mosaico.py (烧录、刷机、下载到开发板、真机日志、恢复设备). Excludes offline configuration
  review, implementation and PC previews.
---

# Mosaico Device Operations

Before running workspace commands, check the selected root and `docs/project-init.md`.
Prepare only missing pinned dependencies for the requested stage, preserve local
edits, and resume the original task. Offline, report gaps and use verified local inputs.

Resolve the selected Vibe root from the workspace or `ESP_MOSAICO_VIBE`.
Read `docs/device-operations.md` or `docs/device-operations_CN.md` there.
Follow the workspace AGENTS.md and use only `python mosaico.py` for device work.

For file retrieval alone, follow the workspace device guide. Avoid all device
discovery, including `recover --dry-run`. Resolve an ambiguous destination first.

## Establish scope and target

1. Confirm the requested scope, project and device. Check `iris status --all --json`
   and `iris list --details --json`. Coordinate with other owners before connecting.
   Never take a device from another project without authorization.
2. Obtain live identity and firmware mode. Offline status alone cannot establish ROM mode.
   Use CLI logs, operation records and saved screenshots for evidence.
   Stop after a read-only request. Do not reboot, flash or change settings for logs.

## Install or update an application

1. Identify the intended project/version and whether code, partition layout or external
   resources changed. Use `docs/mosaico-cli.md`:
   `iris system-update` for new apps/layouts/resources; `iris app-update` only for
   code-only changes with an identical full partition table. Keep the intended layout.
2. Confirm affected simulator validation is complete for UI/game delivery before installation;
   retain the documented exceptions for hardware-dependent issues or missing coverage.
   Use the pinned build environment required by AGENTS.md.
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

Use the device guide for physical entry. `iris test enter-recovery` enters
existing Vibe Mode. `recover` writes base firmware and requires authorization.
Preserve accessible evidence. Follow CLI prompts for manual ROM entry only
when necessary. Verify the board and Vibe Mode after recovery. Report application
installation separately. Never substitute direct flashing or whole-flash erase.

## Close the operation

Report the verified Device ID/Boot ID and firmware state when available, what was done,
the operation/takeover ID if present, evidence/log paths, and remaining validation gaps.
If blocked by ambiguity, ownership, physical actions or an unresolved write, name that
condition without guessing success or repeatedly starting recovery. Finish only this
task's monitoring client; do not release a shared device still needed by another client.
