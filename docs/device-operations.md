# Device operations

[Documentation index](README.md)

**Vibe Mode** is ESP-Mosaico's built-in application installation and device
maintenance mode. It runs ESP-Iris and provides application updates, Wi-Fi setup
and **Download Ideas**. Download Ideas retrieves applications over the network;
it does not put the chip in ROM Download Mode.

| Mode | What runs | When to use it |
| --- | --- | --- |
| Normal application | Your application; ESP-Iris is available when integrated and started | Run, debug and verify your application |
| Vibe Mode | Retained firmware in the Flash `vibe_mode` partition (`app/test`), including ESP-Iris | Install/update applications and maintain the device |
| ROM Download Mode | The chip's built-in firmware download program, without ESP-Iris | Provision a blank device or restore unusable base firmware |

Agents can connect to either a normal application with ESP-Iris or Vibe Mode.
An offline device or failed handshake does not establish ROM mode or damaged
firmware. Check ownership, active operations and the connection first, following
the [live evidence rules](device-operations.md#live-evidence-and-next-steps).

## Download to a computer

For Vibe Mode base firmware select the matching complete bundle from the
[release page](https://vibe-mode.mosaico.esp-claw.com/). Verify target and release checksums.
Avoid `recover` for file retrieval. Even `--dry-run` can contact the Gateway.
Six-digit Idea codes serve device downloads. For source or ZIP files look for
author-provided assets and report missing ones. Validate existing ZIPs offline
with `python mosaico.py project validate <zip>`.

## Choose an operation

`python mosaico.py iris test enter-recovery` enters the existing Vibe Mode from
a reachable normal application without installing firmware. Application update
commands manage this transition automatically. Inside application C code (after
`iris_ota_support_start()`), an in-app exit menu or held-key handler can schedule
the switch back to retained Vibe Mode by calling `iris_ota_support_enter_recovery()`
from `iris_ota_support.h`—especially useful for full-screen or USB-OTG takeover apps.

`python mosaico.py recover` writes base firmware and then verifies Vibe Mode.
It can start from a connected device; manual ROM entry is only needed when the
workflow requests it. For provisioning conditions and application updates, follow
[update selection](mosaico-cli.md#select-an-update-method). For Wi-Fi setup, see the
[CLI reference](mosaico-cli.md#command-responsibilities).

First-time `recover` installs retained Vibe Mode for desktop updates while
preserving shared provisioning when it is intact. Official out-of-box or showcase
Ideas (such as `100000` or `100001`) remain available anytime from Vibe Mode's
**Download Ideas**.

Applications that take over High-Speed USB OTG (USB Host or USB Device) disable
USB ESP-Iris at runtime, so `iris system-update` reporting `outcome_unknown`
after the 45 s wait is expected. Verify acceptance by confirming the board stays
enumerated in its target USB class past the health window without rolling back
to Vibe Mode.

## Physical entry

- **Vibe Mode — power button (GPIO57):** with the current Mosaico bootloader
  and retained Vibe firmware, start with the device off. Press and hold Power
  to turn it on, then release when Vibe Mode appears. The bootloader samples
  the button at startup, not during normal app operation.
  Alternatively, hold AI (GPIO7) while powering on. Use this path for older
  bootloaders without power-button entry. Release when Vibe Mode appears.
  The bootloader selects `vibe_mode` (`app/test`) for this boot without changing OTA selection.
- **ROM Download Mode — Boot button (GPIO61):** only when `recover` requests
  manual entry, power off, hold Boot (to the left of the USB-C port), and power
  on while holding it. Release Boot after ROM Download Mode entry and tell the
  agent the physical steps are complete. The agent verifies the ROM connection
  and resumes `recover`; Vibe Mode and ESP-Iris do not run in this mode.

In ROM Download Mode, idle USB enumeration can drop after roughly 1–2 minutes.
Start `recover` promptly after entering ROM. If enumeration drops, re-enter ROM
rather than assuming a direct cable is a USB hub fault.

These are different buttons and startup paths. After a one-boot AI-button entry,
restarting with AI released follows the existing OTA selection, if it is valid.
Application updates select and boot the installed app; verify its identity,
health and intended behavior. After ROM restoration, verify Vibe Mode readiness
before installing the intended application.

## Ideas and firmware maintenance

Download Ideas accepts a six-digit application number, preserving leading zeros.
View the app's name, icon, description and compatible release, then confirm the
download to NAND. Downloading and selecting the boot application are separate
operations. My Ideas manages local downloads; About provides a confirmed online
Vibe Mode firmware update. The download and installation protocol is described in
`submodule/esp-mosaico-utils/mosaico-tools/docs/ideas-file-release/README.md`
(or [upstream references](README.md#upstream-references)).

## Device discovery and selection

For USB integration, check the selected firmware configuration against the pinned
ESP-Iris [CDC transport guide](README.md#upstream-references) (`submodule/esp-mosaico-utils/ESP-Iris/components/esp_iris/docs/gateway-connections.md`)
and [optional WebUSB profile](README.md#upstream-references) (`submodule/esp-mosaico-utils/ESP-Iris/components/esp_iris/docs/webusb.md`).
Keep workspace device operations on `python mosaico.py`.

Identify the project and select an explicit target when multiple boards are present.
Coordinate with an existing owner. Never kill a shared Gateway or clear ownership.
For logs alone, leave firmware, settings and boot state unchanged.

### Live evidence and next steps

Before device operations, inspect host ownership and passive discovery results:

```sh
python mosaico.py iris status --all --json
python mosaico.py iris list --details --json
```

After coordinating ownership, establish a live handshake with
`iris run --project <project>` or `iris claim`. Run
`python mosaico.py iris device-status --project <project> --json` to read live
Device ID, Boot ID, firmware mode and `stale=false`. This command rejects cached
status as live evidence. If the device is offline or the handshake failed, old
query results do not establish its current state.

Agents obtain status, logs and operation records through CLI JSON. Query an existing
operation with `python mosaico.py iris operation-status <operation-id> --project <project> --json`.
Capture device visuals with `python mosaico.py iris screenshot device.png --project <project> --json`,
inspect the saved image directly, and retain its returned identity and operation metadata.
Do not obtain device data or visuals by screenshotting the workbench page. Share the workbench URL only for human observation.


## Project history and evidence

Confirm authorization before writing. Save relevant logs and crash evidence.
Record project, device and operation IDs. After interruption inspect the original
operation before retrying. Never repeat a write with an unknown outcome.
After reboot verify the same device, a new Boot ID, firmware version, health and
target behavior. Close only your own monitoring client.

For pairing, takeover and session management see the [Utils device guide](README.md#upstream-references) (`submodule/esp-mosaico-utils/mosaico-tools/docs/device-operations.md`) · [Recovery](README.md#upstream-references) (`submodule/esp-mosaico-utils/mosaico-tools/docs/recovery.md`).
