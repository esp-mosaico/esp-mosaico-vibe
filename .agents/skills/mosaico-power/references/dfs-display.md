# DFS and display DMA

For PSRAM framebuffers with asynchronous SPI DMA, check the driver's existing
power management first. When application protection is needed, use
`ESP_PM_CPU_FREQ_MAX`. An APB maximum lock alone does not require maximum CPU frequency.

## Transfer sequence

1. Create the lock with `esp_pm_lock_create(ESP_PM_CPU_FREQ_MAX, 0, "display", &lock)` and check the result.
2. Serialize rendering, brightness, rotation and panel mode commands through one display owner.
3. Check `esp_pm_lock_acquire(lock)` before drawing and submitting all chunks.
4. Wait for the driver's completion event or fence for the last chunk before `esp_pm_lock_release(lock)`.
5. If submission or drain fails, retain protection until outstanding transfers finish. Never free or overwrite an active DMA buffer.

Returning from `draw_bitmap()` does not prove asynchronous completion. Use the
actual driver's synchronization mechanism. Before light sleep, confirm the app
still permits sleep, no build is in flight, the last frame was presented,
LCD DMA drained and peripherals are ready.

## Compare under matching conditions

See `docs/hardware-integration.md` in the workspace. Record configuration and load.

| Comparison | Observe |
| --- | --- |
| Fixed high frequency and direct PSRAM DMA | Baseline frame intervals and artifacts |
| DFS with direct PSRAM DMA versus SRAM staging | Stability during frequency changes. See the Hello Mosaico example. |
| TE on/off with full and partial updates | Tearing, worst frame interval and four-pixel alignment of both X and width on CO5300 |
| Repeated AOD and light sleep cycles | Restored brightness, touch, Wi-Fi and complete final frame |

| Symptom | First checks |
| --- | --- |
| Stuck at high frequency | Runnable tasks, polling and unreleased locks. Inspect `esp_pm_dump_locks()` where enabled. |
| Corruption or abort after frequency drops | Restore a known good clock and check PSRAM/XIP, SRAM staging, lock scope and final transfer completion. |
| Every frequency sample reads high | The observing task is running. Use residency statistics to measure idle behavior. |
