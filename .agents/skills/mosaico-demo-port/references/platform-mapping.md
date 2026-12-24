# Platform mapping

Choose the smallest adaptation that preserves the reference's behavior.
Check hardware-dependent decisions against `docs/hardware-integration.md` in
the selected Vibe workspace. A board-only feature needs an explicit host stub
and a separate device check.

| Source dependency | Target design |
| --- | --- |
| JS timers or desktop event loop | Keep state transitions independent of frame rate. Inject a monotonic clock and define pause/resume behavior. |
| DOM, CSS or Canvas | Recreate layout and draw order with native widgets or a drawing surface. Map coordinates once, including cropping and rotation. |
| Existing multi-board ESP-IDF firmware | Add a Mosaico board adapter and preserve shared application logic and other targets. Check partitions, boot and device services against the pinned Utils `mosaico-tools/docs/application-integration.md` and `mosaico-tools/product_contract.json`. Reuse device settings and BSP drivers. Verify the new target separately through the Vibe CLI. |
| Existing LVGL app | Keep compatible widgets and app logic. Replace the board display and input adapter after checking ownership. Avoid two display owners. |
| Game engine | Reuse portable simulation. Map rendering, assets and controls to the chosen native engine. |
| Keyboard, hover, mouse drag | Map actions to reachable controls, preserve capture until release or cancellation and handle missing hover explicitly. |
| Board GPIO or polling | Use pinned BSP drivers and board events. Verify active levels, held keys and shared bus ownership. |
| Browser storage and local files | Separate small app settings from media. Reuse read-only Vibe preferences and put app overrides in an app-specific namespace. |
| Network requests | Use the template Wi-Fi reader and a device network worker. Preserve retry and offline states. Keep secrets out of simulator fixtures. |
| Audio, haptics or capture | Submit work to the device owner and signal completion back to the model. Confirm success only after the operation finishes. |

Retain the template's CMake integration and project-managed settings. Rebuild
generated resources when inputs change. Use the workspace migration guide for
pin conflicts rather than changing a shared dependency to make one port build.
