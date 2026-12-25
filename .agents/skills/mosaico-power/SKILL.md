---
name: mosaico-power
description: >
  Analyze battery use, DFS-related panel artifacts, AOD, sleep transitions and wake
  failures (续航、低功耗、降频花屏、唤醒黑屏). Start from configuration. Excludes log-only requests
  (even for wake failures), driver selection and ordinary rendering optimization.
---

# ESP-Mosaico power management

Resolve workspace paths from the selected Vibe checkout or `ESP_MOSAICO_VIBE`.
Read bundled references and scripts relative to this skill. Keep an external
application’s path separate and pass it explicitly when using the Vibe CLI.

Check the selected project, board revision, firmware and display path first.
This guidance covers ESP32-S31, CO5300 OLED and CST9217 touch through the
BSP's CST9220 driver interface. Confirm the actual hardware before adapting it.

| Question | Reference |
| --- | --- |
| Choose fixed frequency, DFS, light or deep sleep | [Runtime modes](references/runtime-modes.md) |
| Protect display transfers while scaling clocks | [DFS and DMA](references/dfs-display.md) |
| Prepare display, touch, Wi-Fi and USB for sleep and wake | [Peripheral settings](references/sleep-peripherals.md) |
| Compare historical current, brightness and color data | [Measurements](references/measurements.md) |

Confirm which display, network and wake functions must remain available.
Use the [firmware example](references/runtime-modes.md#firmware-example) only
when its configuration applies. Restore user brightness after temporary dimming
or sleep. Skip unchanged frames and block idle tasks on events.
Follow the workspace SDK and build pins. Use only `python mosaico.py` for
authorized device operations.

## Select a workload

Agree on acceptable wake latency and display retention. Test these candidate
policies against the target application.

| Workload | Idle behavior | Before deeper sleep |
| --- | --- | --- |
| Clock | Refresh changed fields | Evaluate AOD, schedule updates at the required precision and check elapsed time |
| Pet | Reduce noninteractive animation | Keep a static pose if allowed and restore state on touch |
| Weather | Cache results and bound retries | Confirm whether disconnection is acceptable and refresh stale data after wake |
| Game | Stop redundant rendering while paused | Save progress and define timer and resume behavior |
| Gallery | Stop decoding static views | Return frames, close files and release peripherals |

For artifacts under DFS or a black screen after wake, follow the workspace's
`docs/hardware-integration.md`. Without a board, review configuration and plan
comparisons. Report actual current and panel stability only for observed hardware.
Record supply, brightness, connectivity, sample interval and firmware revision.
