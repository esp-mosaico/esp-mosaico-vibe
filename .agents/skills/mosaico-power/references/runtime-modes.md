# Runtime power modes

| Mode | Example setup | Behavior |
| --- | --- | --- |
| Fixed high frequency | Set both limits to 320 MHz in `esp_pm_configure()` | Active baseline |
| DFS | Enable `CONFIG_PM_ENABLE`, use 40–320 MHz and `light_sleep_enable=false` | Keep communication, display and input available while scaling clocks |
| Automatic light sleep | Add `CONFIG_FREERTOS_USE_TICKLESS_IDLE` and `light_sleep_enable=true` | Depends on idle time, locks and Wi-Fi/USB cooperation |
| Manual light sleep | Drain peripherals, configure wake, call `esp_light_sleep_start()` and restore | RAM and process state retained |
| Deep sleep | Persist required state, configure wake and call `esp_deep_sleep_start()` | Restarts on wake without normal RAM or tasks |

## DFS example

```c
#include "esp_pm.h"

esp_pm_config_t config = {
    .max_freq_mhz = 320,
    .min_freq_mhz = 40,
    .light_sleep_enable = false,
};
ESP_ERROR_CHECK(esp_pm_configure(&config));
```

Check [display DMA protection](dfs-display.md) before trying 40 MHz as a lower
bound. A configured minimum says nothing about time spent there. Keep 20 MHz
experimental. Allow idle tasks to block and look for long-held PM locks.

## Entering and leaving light sleep

1. Stop animations and wait for the last frame and DMA. Choose panel retention or display off.
2. Quiesce bus users. For manual sleep prepare [Wi-Fi and USB](sleep-peripherals.md).
3. Verify wake pins and inactive levels to avoid immediate wake. Test optional IMU or `esp_sleep_enable_timer_wakeup()` paths separately.
4. Check wake configuration results. Call `esp_light_sleep_start()` and restore peripherals even if entry fails.
5. Restore user brightness and the page before processing new input.

Keep wake sensors powered. Verify deep-sleep wake support separately from light
sleep GPIOs. Keep screen timeout independent of idle animation throttling.

## Firmware example (historical Vibe reference)

Current workspace app templates ship with `CONFIG_PM_ENABLE` disabled (fixed
320 MHz) and do **not** define `CONFIG_VIBE_*` Kconfig symbols. Inspect the
target app's own `sdkconfig.defaults` / `sdkconfig` first. Reviewed Vibe Mode
firmware bundles are fetched on demand from the public multi-source Recovery API;
verify specific flags, thresholds and wake support against the installed firmware
version. This table does not imply other apps inherit these policies automatically.

The historical table below applies only to firmware builds that explicitly
defined `CONFIG_VIBE_DFS_ENABLE`, `CONFIG_VIBE_LIGHT_SLEEP_ENABLE` and
`CONFIG_VIBE_USB_WAKEUP`. Other apps must implement their own `esp_pm_configure()`
and `bsp_power_prepare_sleep()` policy. A dark display does not prove MCU sleep.

| State | Conditions | Behavior |
| --- | --- | --- |
| Active DFS | DFS enabled at 40–320 MHz, automatic light sleep off | Tasks and locks determine actual frequency |
| Online idle | 15 s without input or business activity and allowed peripherals/page | Stop animations, 20% AOD, poll once per second. First touch acts, first AI press only restores the page. |
| Standby transition | Light sleep enabled, AI on home or screen timeout | About 900 ms of animation, drain final frame, keep AOD. Defer sleep while USB host is active. |
| Manual light sleep | App, storage, peripherals and wake sources ready | Stop Wi-Fi. Keep panel powered. AI, touch or supported USB resume wakes the same process and restores home, brightness and network. |

In this example the default timeout is never, with saved preferences taking
precedence and 1/2/5/10 minute options. Never still allows idle and manual sleep.
Online idle alone does not trigger hardware sleep. The idle IMU is suspended
without motion wake or periodic battery reads. Touch scans normally. Consume
wake touches and AI presses through release. See [USB conditions](sleep-peripherals.md#usb).

## Hello Mosaico application

Paths here are relative to the separate Hello Mosaico repository (`docs/README.md#upstream-references`).
Compare `components/mosaico_power/factory_power.c` with `components/app_display/`.
The app uses a 40 MHz lower bound, project maximum and manual sleep. The sleep
clock keeps panel Idle/AOD during updates and MCU sleep, updating the sparse
clock every five seconds. Measure steady display, refresh and wake separately.

That revision disables direct PSRAM transfers in a private build copy for a
specific BSP. For stripes, compare fixed frequency and DFS, full and chunked
updates, direct DMA and SRAM staging. Verify the last completion and record
the BSP revision before proposing a change. Preserve shared BSP sources.
