# ESP-Mosaico hardware integration

[简体中文](hardware-integration_CN.md) · [Pinned BSP, templates and examples](README.md#upstream-references)

Start with the actual board revision, modules, slots and requested inputs and outputs.
For a feasibility question stop after reporting supported configurations, evidence and unknowns.

## Find a capability

1. Open the [pinned BSP index](README.md#upstream-references) (`submodule/esp-mosaico-bsp/README.md`).
   Compare candidate components, public headers and matching examples in that checkout.
   Distinguish onboard parts from optional hardware. Confirm input and output separately.
2. Check module variant, wiring, bus and pin ownership, power and debug transport conflicts.
   Never rewrite EEPROM to identify a module. Ask only for missing information that changes the plan.
3. Keep drivers in the board adapter. Bound queues, return buffers, avoid blocking the UI
   and release resources on failure, removal and shutdown. Exercise missing devices and retries.
4. Follow the [shared storage rules](../projects/AGENTS.md#nand-file-storage).
   Isolate application files under `/nand/<app_slug>/`. Preserve user files on
   errors. [Reuse device settings](vibe-settings.md) and handle offline use.
5. Follow expansion-slot rules in `submodule/esp-mosaico-bsp/components/mosaico_module_mgr/README.md`.
   Camera and Touch Expansion use the left slot only. Both slots share the
   subboard I2C bus; an active driver claims a slot exclusively. Missing or
   hot-unplugged modules must degrade to a clear UI state. Left-slot Camera pin
   conflicts with USB Serial/JTAG require UART logging and monitoring.
6. For multi-board magnetic topology, exercise portable layout and cross-screen
   swipe logic on the host first with
   `submodule/esp-mosaico-bsp/components/mosaico_wall_layout/README.md` and
   `submodule/esp-mosaico-bsp/components/mosaico_wall_touch/README.md`, then
   validate dual-BMM150 and ESP-NOW peer behavior on hardware with
   `submodule/esp-mosaico-bsp/components/mosaico_wall_link/README.md`.
7. When reusing modular USB Host, hardware JPEG/PPA, audio/DSP, or C11
   canvas/font components, check [Upstream references](README.md#upstream-references).

## Display and power

- The CO5300 panel uses SPI3 QSPI. For partial refresh, align both X origin and
  width to four pixels. Expand an exclusive interval [13, 34) to [12, 36), clip
  to the 480×480 panel and render the expanded pixels too. The Utils Hello World
  `components/app_display/app_display.c` configures GSP render alignment.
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

## Evidence

First check state and interaction with the [native GSP preview](project-init.md#first-native-preview)
or [game simulator](game-development.md#start-with-a-blank-game).
On authorized hardware, verify panel output, real inputs, persistence, radio
reconnection and repeated sleep/wake. Report firmware identity, observed
behavior and missing coverage separately. See [device ownership](device-operations.md).
