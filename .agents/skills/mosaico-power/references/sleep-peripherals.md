# Peripheral power settings

## CO5300 OLED

Use the pinned BSP display/power APIs rather than raw panel hex commands.
Serialize with drawing and drain DMA before switching modes.

| Mode | Pinned BSP API | Notes |
| --- | --- | --- |
| Dim / brightness | `bsp_display_brightness_set()` (panel cmd `0x51`) | Restore the user's saved level after dimming or wake |
| Display off / sleep | `bsp_display_off()` (`0x28` → `0x10`) / `bsp_display_on()` (`0x11` → `0x29`) | Display off cannot retain a visible frame |
| Deep standby | `bsp_display_enter_deep_standby()` (`0x4F`) | Requires hardware reset and full panel reinitialization to resume |
| Sleep handoff | `bsp_power_prepare_sleep()` | Coordinates board power state before MCU sleep |
| AOD with retained frame | **Not implemented in pinned `esp_lcd_co5300` / BSP** | Do not blindly send unverified panel commands (`0x39`/`0x38`); add and verify driver support in BSP first |

Software dimming, panel brightness, display off, and deep standby have different
power/wake trade-offs. Stopping SPI transfers does not stop OLED emission.
Compare [full-screen colors](measurements.md#display-colors).

## Touch

The board specifies CST9217. The BSP's `onboard/display.c` uses
`esp_lcd_touch_new_i2c_cst9220()`. Use the public `esp_lcd_touch_enter_sleep()`
and `esp_lcd_touch_exit_sleep()` APIs rather than raw register writes, and
verify the installed panel and driver before assuming wake support.

| Mode | Setup | Wake impact |
| --- | --- | --- |
| Normal scanning | Keep power on and connect INT to an MCU wake source | Use for touch wake |
| Touch sleep | Driver supports `D1 05` and resume `D1 09` | Touch wake during sleep is unverified |
| Slow scanning | Obtain vendor commands and confirm scan period, INT polarity, latch, clear and exit | Never copy undocumented registers across models |

Slower MCU polling reduces I²C reads without changing controller scan rate.

## Wi-Fi

| Need | Action |
| --- | --- |
| Online power saving | After initialization try `esp_wifi_set_ps(WIFI_PS_MIN_MODEM)`, check results and latency |
| Manual sleep without connection | Stop Wi-Fi before entry, restart after wake and wait for reconnection |
| Automatic light sleep while connected | Verify tickless idle, automatic sleep, modem sleep and driver support |
| Fully disabled | Skip initialization. Disconnecting from the AP alone leaves the driver running. |

The [historical example](runtime-modes.md#firmware-example) used `MAX_MODEM`
and `listen_interval=3`. Bulk transfers temporarily selected `PS_NONE` before
restoring the original policy.

## USB

For USB wake, complete enumeration, allow the host to suspend the bus, pause
active traffic and enter light sleep. On host resume, reestablish the Iris session.
Continuous traffic or a host preventing suspend can block entry. Never change
system power policy or stop another client's Gateway to force sleep.

In the example with `CONFIG_VIBE_USB_WAKEUP=y`, only a suspended enumerated
host retains Iris/TinyUSB for wake. Without enumeration the firmware stops
Iris for sleep. Charger insertion, cable changes and USB Serial/JTAG do not
establish USB resume.

Verify actual bus suspend, unchanged Boot ID, restored communication, display
and brightness over multiple cycles. Compare current under identical conditions.
