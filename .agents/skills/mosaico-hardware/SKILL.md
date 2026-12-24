---
name: mosaico-hardware
description: >
  Identify and integrate Mosaico board peripherals and expansion modules. Use for
  camera capture, NAND storage, IMU, buttons, audio, vibration, slot discovery
  and peripheral faults (拍照、相册、存文件、扩展板、传感器、麦克风、振动).
  Excludes visual-only mockups, game rules and installation-only requests.
---

# Mosaico hardware integration

1. Identify the app, physical function and expected input and output. Resolve
   the Vibe root from the current workspace or `ESP_MOSAICO_VIBE`. Read
   `docs/hardware-integration.md` or `docs/hardware-integration_CN.md` there.
2. Check `submodule/esp-mosaico-bsp/README.md`, the matching component and
   example at the pinned revision. Distinguish onboard capabilities from
   modules. Reuse known board revision, slot and model information. Ask only
   when missing details change the implementation or device operation.
3. Check bus, pin, power, transport and slot ownership before enabling drivers.
   For camera capture, check the left slot, USB Serial/JTAG conflicts and frame
   return path. Use the BSP NAND storage component and never format on failure.
   A sensor reading does not prove an actuator works.
4. For implementation, put driver lifetime and cleanup in the board adapter.
   Send bounded events to the app model. Keep slow I/O off the UI thread.
   Preserve the application partition contract and shared settings. Do not
   modify the BSP to make a single application work.
5. Without hardware, exercise success, missing-module, timeout and retry paths
   with fixtures. For authorized device checks use only `python mosaico.py`,
   following `docs/mosaico-cli.md` and `docs/project-gateway.md`. Verify the
   intended board, observe real input and output, then check resource release.

Return the capability, required parts, BSP references, conflicts, evidence and
unverified items. For feasibility questions stop at the assessment.
