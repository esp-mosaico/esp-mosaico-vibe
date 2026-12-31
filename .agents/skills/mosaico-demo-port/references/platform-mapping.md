# Platform mapping

Choose the smallest adaptation that preserves the reference's behavior.
Check hardware-dependent decisions against `docs/hardware-integration.md` in
the selected Vibe workspace. A board-only feature needs an explicit host stub
and a separate device check.

| Source dependency | Target design |
| --- | --- |
| JS timers or desktop event loop | Keep state transitions independent of frame rate. Inject a monotonic clock and define pause/resume behavior. |
| DOM, CSS or Canvas | Recreate layout and draw order with native GSP widgets or a GSP Canvas drawing surface. Map coordinates once, including cropping and rotation, and inset all corner controls/labels clear of the `480×480` `R60` (`r = 60 px`) physical rounded corners. |
| Existing multi-board ESP-IDF firmware | Add a Mosaico board adapter and preserve shared application logic and other targets. Check partitions, boot and device services against the pinned Utils `mosaico-tools/docs/application-integration.md` and `mosaico-tools/product_contract.json`. Verify the retained partition prefix and the `16 MB` Flash budget. Reuse device settings and BSP drivers. Verify the new target separately through the Vibe CLI. |
| Existing LVGL app | Keep compatible widgets and app logic. Replace the board display and input adapter after checking ownership. Avoid two display owners. Keep corner controls clear of the `480×480` `R60` (`r ≈ 60 px`) rounded corners. |
| C++, voice-avatar or custom-canvas ports | Keep the source model and map rendering to one display owner. Move caches, decoders and large buffers to PSRAM while preserving `512 KB` internal SRAM. Attach ESP-Iris screen mirroring, or callback JPEG capture for non-GSP renderers. Keep corner controls clear of the `480×480` `R60` (`r ≈ 60 px`) rounded corners. |
| Game engine | Reuse portable simulation. Map rendering, assets and controls to the chosen native engine. |
| Keyboard, hover, mouse drag | Map actions to reachable controls, preserve capture until release or cancellation and handle missing hover explicitly. |
| Board GPIO or polling | Use pinned BSP drivers and board events. Verify active levels, held keys and shared bus ownership. |
| Browser storage and local files | Reuse device Wi-Fi, language, volume, brightness, timeout and haptics through the public adapter in `docs/vibe-settings.md`. Keep app-only values in an app namespace and media under `/nand/<app_slug>/`. |
| Network requests | Use the template Wi-Fi reader and a device network worker. Preserve retry, demo and offline states so first launch never stalls on a blank screen. Keep secrets out of simulator fixtures. |
| Audio, haptics or capture | Submit work to the device owner and signal completion back to the model. Show a clear visual indicator during active microphone or camera capture, and confirm success only after the operation finishes. Keep capture, codec/DSP and network sessions off the UI thread. |
| System exit & external media | Expose a clear return path to Vibe Mode (`iris_ota_support_enter_recovery()` or documented side-key entry). When user-supplied NAND files or optional subboards are absent, show a helpful prompt or built-in sample rather than aborting. |

Retain the template's CMake integration and project-managed settings. Rebuild
generated resources when inputs change. Use the workspace migration guide for
pin conflicts rather than changing a shared dependency to make one port build.
