---
name: mosaico-power
description: >
  Handle low battery warnings and protective shutdown (低电量提醒、保护关机).
  Analyze battery use, DFS-related panel artifacts, AOD, sleep transitions and wake
  failures (续航、低功耗、降频花屏、唤醒黑屏). Start from configuration. Excludes log-only requests
  (even for wake failures), driver selection and ordinary rendering optimization.
---

# ESP-Mosaico power management

On a generated GSP project run
`python submodule/esp-mosaico-utils/mosaico-tools/tools/check_app.py --project projects/<name>`
before and after repairs, from the selected Vibe root when available.
Attempt bus/display setup when possible, then start the guard exactly once
before any display or bundle error return. Recovery may run without a UI.
Do not move display error handling ahead of guard startup. Check startup
failure injection separately from panel measurements and discharge tests.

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

## Battery protection

Require protection in every battery-powered Idea, independently of idle
power tuning. Vibe Mode does not monitor a running app. Check the selected
Utils for `mosaico-tools/components/esp_mosaico_battery_guard/README.md`.
Preserve existing equivalent protection if unavailable and report the gap.
Never assume a template version or silently update the dependency.

- Trace one checked gauge sample through startup, the UI and the BSP shutdown
  request. A red icon alone is insufficient. Never treat a read error as zero.
- On battery power warn once at 20% for five seconds. At 5% or lower, wake
  the display, pause interaction and drain critical work before a full three
  seconds of countdown. Check again before power-off. Cancel on restored
  power, invalid data or charge above 5%. Avoid repeated shutdown requests.
- Simulate 21/20/6/5/0%, invalid SOC, a busy writer, last-second charging,
  cancellation and switch failure. Include zero-current samples during
  discharge, power insertion between reads, and failures during shutdown.
  Check that taps, physical keys and automatic retries stay paused together.
- Verify confirmed edits waiting in queues as well as active writes. Check
  stopping services actually finish or time out safely. Keep the write barrier
  through the final fresh observation. Test both UI languages. Separate host
  results from measured supply and physical board shutdown.
- If supported by the selected template, set `MOSAICO_BATTERY_PREVIEW` to
  `zh:cycle` or `en:cycle` for the native Host process only. Confirm the
  warning, blocked input during countdown and recovery on simulated power.
  Verify an observable transition before crediting the test.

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

## Project languages

For additional app languages in `mosaico-locales.json`, verify overlay behavior
and disclose any English/Chinese-only battery messages separately.
