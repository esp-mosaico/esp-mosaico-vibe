# Historical current measurements

These ESP32-S31 ESP-Mosaico readings include the entire board. See the
[CO5300 and touch assumptions](sleep-peripherals.md#touch). Firmware, supply
voltage, USB/charging state and sample windows were not fully recorded.
Do not subtract rows across tables to infer individual component currents
or use the measurements as acceptance targets for a new build.

## Operating modes

| Mode | Conditions | Current |
| --- | --- | ---: |
| Fixed 320 MHz | Animation stopped, panel 80% | 102 mA |
| DFS minimum 160 MHz | Animation stopped, panel 80% | 85 mA |
| DFS minimum 40 MHz | Animation stopped, panel 80% | 72 mA |
| DFS minimum 40 MHz | Animation stopped, panel 20% | 66 mA |
| DFS minimum 40 MHz | Panel disconnected, peripheral state uncertain | 51 mA |
| Experimental DFS minimum 20 MHz | Panel 80%, insufficient synchronized residency data | 70 mA |
| Light sleep | Panel disconnected, other conditions incomplete | 2.98 mA |
| Light sleep | Display retained, other conditions incomplete | 12.3 mA |
| White cards / night theme | Brightness unrecorded | 34 / 14 mA |
| AOD | Panel 20%, MCU and supply state incomplete | About 10 mA, needs confirmation |
| Deep sleep | No comparable record | Unmeasured |

Wi-Fi used modem sleep for the DFS rows. The night theme changed color,
animation and software dimming together. The AOD reading cannot establish
savings on its own. The chip, panel, touch scan modes, Wi-Fi and USB were
not isolated for measurement.

## Display colors

Fixed 320 MHz CPU, 250 MHz PSRAM, Wi-Fi uninitialized, nominal 60% brightness,
static full screen. The exact gray RGB value was not recorded.

| Color | Board current |
| --- | ---: |
| Black | 78 mA |
| Gray | 87 mA |
| Red | 97 mA |
| Green | 108 mA |
| Yellow | 124 mA |
| Blue | 125 mA |
| Magenta | 139 mA |
| White | 160 mA |
| Cyan | Unmeasured |

## Periodic UI work

Fixed 320 MHz CPU, Wi-Fi disabled, static display. Wait for the final frame
before blocking the UI task.

| Screen | Periodic UI running | UI blocked |
| --- | ---: | ---: |
| Black | 78 mA | 73 mA |
| White | 160 mA | 157 mA |

For new records include mode, firmware, configuration, supply voltage, USB
and charging state, scene, brightness, sample window, average and range.
Leave unmeasured conditions explicit.
