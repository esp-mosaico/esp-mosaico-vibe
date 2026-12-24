# ESP-Mosaico hardware integration

[简体中文](hardware-integration_CN.md) · [Pinned BSP, templates and examples](README.md#upstream-references)

Use this guide for new applications and ports. Start with the board revision,
module slots, target application and required wake sources. Record what you tested.

| Question | Check first |
| --- | --- |
| Which pins, buses and drivers apply? | The pinned BSP's `components/esp-mosaico-bsp/include/bsp/esp_mosaico.h` and module README. LCD reset/clock and I²C pins vary by board revision. |
| What can an app write? | The pinned Utils `mosaico-tools/product_contract.json`, application integration guide and [settings ownership](vibe-settings.md). |
| Which settings actually took effect? | Generated `sdkconfig`, CMake cache and build logs. Kconfig defaults and template overrides can differ. |
| What performance should I expect? | Measure the target build. Record revision, CPU and bus clock, memory path, workload and display mode. Treat example timings as observations. |

## Find a capability

Check the [pinned BSP examples](README.md#upstream-references) under
`submodule/esp-mosaico-bsp/examples/`. Read the selected example's README and
driver declarations for the actual board revision. Reuse integration patterns,
keeping workspace device operations under `mosaico.py`.

| User goal | Hardware to confirm | BSP example or API |
| --- | --- | --- |
| Touchscreen, AI or BOOT input | Onboard display, touch and buttons | `hmi_demo`, `button_led_test` |
| Tilt, flip or shake | Onboard IMU | `imu_gesture` |
| Microphone, speaker, vibration | Onboard codec and motor | `audio_loopback`, `bsp_motor_set_strength` |
| Save files or photos | Onboard NAND, left-slot camera for capture | `mosaico_nand_storage`, `camera_photo_app` |
| Live camera preview | Left-slot camera and compatible transport | `camera_lcd_preview` |
| Proximity or motion | ToF for range, Interaction module for PIR | `tof_distance`, `interaction_board_demo` |
| Thermal image or LED matrix | Corresponding expansion module | `thermal_camera`, `matrix_rgb_led` |
| Identify an unknown module | Actual slot, descriptor and driver support | `module_slot_scan` |
| Multi-board interaction | Board count, magnetic arrangement and peer link | `magnetic_interaction_demo`, `espnow_chat` |

A matrix display does not imply a keypad. Confirm rows, columns, LEDs and
input-to-output mapping separately. Never program EEPROM merely to identify
a module. With no device, record the missing part and test model behavior with
fixtures. For a camera album, test capture failure, full storage, save retry and
removal before reporting success.

## Display and power

- The CO5300 panel uses SPI3 QSPI. For partial refresh, align both X origin and
  width to four pixels. Expand an exclusive interval [13, 34) to [12, 36), clip
  to the 480×480 panel and render the expanded pixels too. The Utils Hello World
  `components/app_display/app_display.c` configures GSP render alignment.
  LVGL rounding alone does not cover a custom drawing path.
- A full RGB565 frame is 460,800 bytes. The wire time at 40 MHz on four data
  lines is about 23 ms before overhead. Check TE configuration, buffering,
  rotation and byte order. Measure actual frame intervals, including the worst.
- When diagnosing stripes, compare fixed frequency and DFS, direct PSRAM DMA
  and SRAM staging, full and partial frames, and TE on and off. Change one
  variable at a time. Keep shared BSP sources intact. See [examples](README.md#upstream-references).
- Before manual light sleep, stop accepting new builds. Finish or cancel the
  current build, commit the final view and check that all invalidations succeeded.
  Wait for presentation and the last DMA completion before releasing buffers or
  display PM locks. A queued update alone cannot prove the frame is on the panel.
  On timeout or error, postpone sleep and retry safely.
- Quiesce active peripherals, configure wake sources and recheck the current
  sleep request. On wake or failed entry restore affected devices, brightness
  and connectivity. Test the wake gesture for accidental activation. AOD can
  retain an image while the MCU sleeps. Verify sleep and current independently.

## Input, extensions and feedback

- Use BSP touch and button APIs. Apply orientation once to both rendering and
  hit testing. Check corners, drag cancellation, held keys at startup and
  release after navigation. Preserve system functions of AI and BOOT.
- Confirm the slot and module identity before acquiring a driver. Slots share
  I²C and multiplexed resources. Respect exclusive claims. Test unplug, missing
  hardware and retry. Recalibrate IMU or magnetic thresholds on the assembled unit.
- Keep codec, motor and LEDC ownership in the board adapter. Use `bsp_motor_init()`
  and `bsp_motor_set_strength()` where supported. Check PWM configuration and timer
  conflicts. Coalesce rapid feedback, stop the motor at teardown, and test that
  vibration does not retrigger gesture detection. Respect mute and haptics separately.
- Measure internal and PSRAM free space, largest blocks and task stack headroom
  with display, radios and audio active together. Check the configured Iris service
  stack and RPC body limit before choosing a chunk size. Offload blocking work.

## Camera, storage and network

- The current BSP supports camera modules in the left slot. Follow its
  `mosaico_module_camera` lifecycle. Return every acquired frame before restart,
  stop or close. Copy or encode data before returning its buffer. Some signals
  conflict with USB Serial/JTAG. Confirm a supported [device transport](mosaico-cli.md)
  before enabling capture. Keep device operations under `mosaico.py`.
- NAND uses SPI2. Use [the application storage rules](../projects/AGENTS.md#nand-file-storage)
  and the BSP storage component. Close files before reclaiming space. On write
  failure, report the failure and keep recovery available. Never auto-format.
- [Reuse Vibe Mode Wi-Fi](vibe-settings.md) for connected apps. Check missing
  credentials, changes and offline recovery. Keep application overrides in
  their own default NVS namespace.

## Evidence

First check state and interaction with the [native GSP preview](project-init.md#first-native-preview)
or [game simulator](game-development.md#start-with-a-blank-game).
On authorized hardware, verify panel output, real inputs, persistence, radio
reconnection and repeated sleep/wake. Report firmware identity, observed
behavior and missing coverage separately. See [device ownership](project-gateway.md).
