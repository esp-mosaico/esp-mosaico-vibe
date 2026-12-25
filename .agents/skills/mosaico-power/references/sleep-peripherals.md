# Peripheral power settings

## CO5300 OLED

Prefer the panel driver or BSP. These hexadecimal sequences describe this
module. Serialize with drawing and drain DMA before switching modes.

| Mode | Enter | Restore |
| --- | --- | --- |
| Dim | Page 0, `51 xx` for brightness | Restore the user's level |
| AOD with retained frame | `FE 00 → 51 xx → 39` with `xx=33` for 20% on this module | `FE 00 → 38` and restore brightness |
| Display off and sleep | `28 → 10` | Sleep out `11`, observe driver delay, display on `29` |

Check text and gradients under AOD. Display off cannot retain a visible frame.
Deep standby may require reset and reinitialization. Software dimming, panel
brightness and AOD have different effects. Stopping SPI transfers does not
stop OLED emission. Compare [full-screen colors](measurements.md#display-colors).

## Touch

The board specifies CST9217. The BSP's `onboard/display.c` uses
`esp_lcd_touch_new_i2c_cst9220()`. Verify the installed panel and driver
before using these commands or assuming wake support.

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
