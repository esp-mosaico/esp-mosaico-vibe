---
name: mosaico-hardware
description: >
  Identify board capabilities, select BSP examples and integrate Mosaico peripherals
  (拍照、相册、NAND 存储、IMU、扩展板、传感器、麦克风、振动). Use for wiring, ownership and driver issues.
  Excludes live log collection alone, sleep policy and layout-only work.
---

# Mosaico hardware integration

1. Identify the app, physical function and expected input and output. Resolve
   the Vibe root from the current workspace or `ESP_MOSAICO_VIBE`. Read
   `docs/hardware-integration.md` there.
2. Check `submodule/esp-mosaico-bsp/README.md`, the matching component and
   example at the pinned revision. Distinguish onboard capabilities from
   modules. Reuse known board revision, slot and model information. Ask only
   when missing details change the implementation or device operation.
3. Check bus, pin, power, transport and slot ownership before enabling drivers.
   Check the selected driver’s transport conflicts and buffer lifetime. For Vibe
   apps use `mosaico_nand_storage` (`/nand/<app_slug>/`) and never format on
   failure—do **not** copy raw page-level `bsp_nand_flash_*` persistence from
   standalone BSP demos such as `camera_photo_app` onto a shared Vibe NAND volume.
   When copying a BSP example outside `submodule/esp-mosaico-bsp/examples/`,
   update its relative `idf_component.yml` paths to point at the pinned local BSP
   checkout rather than deleting `path:` to pull an unpinned Registry version.
   A sensor reading does not prove an actuator works.
4. For implementation, put driver lifetime and cleanup in the board adapter.
   Send bounded events to the app model. Keep slow I/O off the UI thread.
   Preserve the application partition contract and shared settings. Do not
   modify the BSP to make a single application work.
5. Without hardware, exercise success, missing-module, timeout and retry paths
   with fixtures. For authorized device checks use only `python mosaico.py`,
   following `docs/mosaico-cli.md` and `docs/device-operations.md`. Verify the
   intended board, observe real input and output, then check resource release.

Return the capability, required parts, BSP references, conflicts, evidence and
unverified items. For feasibility questions stop at the assessment.

## Example: check feasibility before implementation

“Can I press any key on a 3×3 pad and light only that key?”

- Look up the actual module variant in the pinned BSP. Check for nine physical
  inputs and independently addressable lights separately. A grid of lights
  alone does not establish key input or a one-to-one mapping.
- Trace a key event to a light index in the matching driver and example.
  Check orientation, shared pins, power and conflicts with attached modules.
- Report whether the requested arrangement works, cite the checked sources,
  and mark any unverified mapping or hardware assumptions. If variants differ,
  ask for the identifying detail that changes the answer. Stop before coding.
