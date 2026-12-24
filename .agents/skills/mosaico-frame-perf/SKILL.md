---
name: mosaico-frame-perf
description: >
  Optimize ESP-Mosaico / ESP32-S31 GSP frame rate, worst-frame stutter, and SRAM/PSRAM usage with
  pixel-identical output: soft-float/ROM traps, dirty rects, dual-core producer pipelines, XIP/JPEG
  assets, RGB565 dithering, PIE SIMD, and same-boot A/B verification.
---

# Frame Rate & Stutter on ESP-Mosaico (ESP32-S31 GSP)

Optimize any C-rendered GSP Canvas app (draw callback + GSP timer tick) — pets, clocks, games, visualizers — without changing output pixels or dropping features.

## Ground Rules

- **Output-identical by default.** Prove every change produces identical pixels and state trajectory (see *Proving Output Identity*). When exactness is impossible (fixed-point, JPEG, dithering), measure final RGB565 diffs and get owner approval before re-blessing references.
- **Never cut features for speed** (AA, shadows, effects, animations, resolution) unless approved; keep old behavior default-on behind a switch for host gates.
- **Worst frame matters as much as mean.** A 20 fps app with a 600 ms freeze drops active touches. Always report `interval max` (and `step_gap_ms` when adding frames) next to fps.
- **One measurable change at a time**, validated with a same-boot A/B on the board. Keep a scalar/legacy fallback for every hardware-specific path.
- **Keep the profiler opt-in** (e.g. `-DAPP_STAGE_PROF=1`). Left enabled, it costs ~3%; remove probes/A-B hooks before tagging a release.
- **Report measured numbers, and state what is unverified** (flicker, tearing, and physical panel dithering require eyes on hardware).

```text
measure on board -> locate hotspot -> change + prove identical on host -> same-boot A/B -> record round -> tag checkpoint
```

## ESP32-S31 Hardware Facts (Decide Most Choices)

Host timings never transfer; measure on the board.

- **RISC-V dual core with single-precision FPU (`double` is software, ~100 cycles/op):**
  - `fminf`/`fmaxf` far-call `__issignalingf`; `lround`/`lroundf` go through `double`; `floorf`/`ceilf` are out-of-line.
  - `(float)int64`, and `sinf`/`cosf`/`tanf` above π/4, call ROM `__floatdisf`/`__fixsfdi` in software double (~9 µs per sine).
  - Integer divide is 20–35 cycles.
  - Single-precision FPU (picolibc fdlibm): `add` 4, `mul` 5, `div` 9, `sqrt` 23, `atan2f` 52, `sinf` (<π/4) 88, `hypotf` 103, `expf` 125 cycles.
- **Memory hierarchy:**
  - Single shared 64 KB L1 data cache across both cores; 16 KB I-cache (XIP from PSRAM).
  - Octal PSRAM is shared by CPU fills and DMA (display, PPA, JPEG). Two cores streaming PSRAM slow each other ~1.6×/core (bandwidth contention).
  - Internal SRAM is scarce (~130–160 KB free after an app; largest contiguous block often 30–80 KB).
  - With `CONFIG_SPIRAM_XIP_FROM_PSRAM=y` (default), **code, rodata, and embedded assets are copied into PSRAM at boot**.
- **PIE SIMD exists only on core 1** (requires multi-core FreeRTOS; core-0 tasks executing PIE get migrated, and ISR/critical sections panic).
- **Display path (CO5300 QSPI GRAM + TE):**
  - **4-pixel partial-refresh alignment (hardware constraint):** CO5300 QSPI partial updates require both `x` start and `width` to be **4-pixel aligned**. The official `hello_world` `app_display` adapter configures `render_alignment = {.x_pixels = 4, .width_pixels = 4}`; if you customize the display/presenter path or submit dirty rectangles directly, preserve 4-pixel alignment on `x` and `width` (including right-edge/corner rects) to avoid panel corruption.
  - **Full-frame bus math vs measured cadence:** A 480×480 RGB565 frame is 460,800 B (~23.0 ms raw wire time at 40 MHz 4-bit QSPI, ~43.4 fps theoretical bus ceiling). Under 60 Hz `TE_SYNC` full-frame transfers, one full transfer exceeds a single 16.7 ms TE period and render blocks in present, so fps snaps to integer TE multiples (e.g. 60/2 = 30 or 60/3 = 20 fps depending on TE policy, compose buffers, PSRAM/DMA path, partial refresh, and CPU clock — treat specific app fps numbers as measured baselines, not fixed platform ceilings).
  - **DFS + DMA interaction:** When combining rendering optimization with DFS or Light Sleep, pair with `mosaico-power` (`references/dfs-display.md`) — verify PSRAM direct DMA vs SRAM staging, TE on/off, 4-pixel aligned partial updates, and full async-build + LCD DMA drain before sleep.
- **GSP:** Tick and Canvas draw callback share one render task (prio 4, stack `CONFIG_ESP_GSP_RENDER_TASK_STACK_SIZE`). Its core is **not guaranteed** (pin one helper per core and dispatch to `xPortGetCoreID() ^ 1`). Draw callbacks must never block. GSP timers are quantized to the 100 Hz FreeRTOS tick (10 ms); semaphores wake immediately.
- **Hardware engines:** JPEG codec is great for assets/photos (~14 ms decode, ~6.6 ms encode), not per-frame; PPA/2D-DMA is unsafe across soft resets; CORDIC is unusable here.

## Optimization Levers (Roughly Ordered by ROI)

### A. Arithmetic Traps (Check First)

1. **Eliminate soft-float in pixel loops** (up to 4–5×). Run `riscv32-esp-elf-nm -u` on hot `.o` files; fix any `__adddf3`/`__muldf3`/`__divdf3`/`__extendsfdf2` (check literals like `.5` and `.inc` files). Inline exact `fminf`/`fmaxf`/`lroundf`/`floorf` (NaN/signed-zero safe). Keep behavior-bearing logic (IMU, thresholds, timestamps) in `double` unless proven equivalent. Snap decaying subnormals. (`references/memory-and-float.md` §1)
2. **Wrap ROM `int64 <-> float` helpers** (+4–15%; `sinf` > π/4 drops 9.0 → 1.3 µs). Link `-Wl,--wrap=__floatdisf -Wl,--wrap=__fixsfdi` and `-Wl,-u,__wrap_...` (CMake deduplicates bare `"-u"`). Implement integer-only, forward NaN/inf/out-of-range to `__real_`, and self-check at boot with permanent fallback.
3. **Remove integer divides in pixel loops** (+4%). Use exact LUTs or verified identities: `(v+1+(v>>8))>>8 == v/255` (`v <= 65534`), `(x*32897)>>23 == x/255` (`x <= 66298`).
4. **Count libm calls & per-band geometry rebuilds** (+5–6%). Wrap with `-include` on host per call site. Cache `sinf`/`cosf` tables keyed on bit patterns **per context with LRU eviction** (put static arrays in PSRAM; e.g. 16 entries/target). Skip *building* paths whose conservative row range misses the band. Prove culling with a verify mode that draws culled paths anyway.
5. **Hoist 1D-dependent terms** out of 2D pixel loops into per-row / per-column tables (bit-exact).

### B. Skip Unchanged Work

6. **Damage-limited rendering & exact caches** keyed bitwise on every input that affects output. Decode immutable assets once.
7. **Bump generation counters only on visual changes** (e.g. do not bump on quiet 100 Hz IMU samples).
8. **Damage UI elements only when their inputs change**; opaque hard-edged cards can redraw independently.
9. **Clear/scan only dirty rectangles** per scratch target; fall back to full plane on unknown state. (`references/memory-and-float.md` §4)
10. **Copy backdrop only into damaged tiles** (prove with damage-sufficiency harness).
11. **Expand RGB565 → RGBA lazily** via a clipped `ensure(x0, x1)` range (valid only when expand→pack is identity and no neighbor reads occur).
12. **Delete redundant pixel hops** (render from backdrop directly instead of restore→expand→repack).

### C. Cores & Pipeline

13. **Two cores on the dominant stage.** One pinned worker per core, private scratch, interleaved bands (not screen halves), adaptive split with dead band. Verify the worker actually fires (`row_count >= threshold`). (`references/pipeline.md` §6)
14. **Move frame production off the render task** (+20%). Split into *build* (never touches what draw reads) and *commit* (writes displayed plane). Block in tick on the producer's semaphore (≤ 40 ms) instead of polling (+8–14%). (`references/pipeline.md` §2–5, `assets/producer_runner.c`, `assets/gsp_producer_adapter.c`)
15. **Place producer & commit on the idle core.** Dispatch band work to `xPortGetCoreID() ^ 1`; use a **frame timeline** (timestamps relative to build start) to spot hidden waits.
16. **Re-check every parallel split after a big speed-up** (time caller half and join separately).
17. **Cross-frame pipelining helps only when compute-bound** — if two-core work is already ~1.6× slower/core, you are PSRAM-bandwidth-bound. (`references/pipeline.md` §8)

### D. Memory Placement

18. **Put hottest scratch in internal SRAM** for every core that uses it. Allocate first at boot, keep ≥ 64 KB free for radio/USB/RPC, and log `free`, `largest`, and actual placement. (`references/memory-and-float.md` §5)
19. **Watch fragmentation & new statics.** A sudden fps drop with unchanged work points to a scratch spilling to PSRAM (`allocation failed ... caps=0x804`). Don't trade SRAM for IRAM code (16 KB I-cache usually holds a band loop).
20. **Drop duplicate planes.** Once drawing via an SRAM strip, drop unused full-screen PSRAM buffers. Serve captures from the producer's published plane instead of `iris_screen_mirror`'s 460 KB shadow (+10%).
21. **Trim embedded assets (they consume PSRAM under XIP).** Delete unread assets; store text as alpha masks + draw-time shadow; store photos as JPEG decoded on demand (mind hardware decoder limited-range RGB and `Cr,Cb,Y` byte order). (`references/assets-and-rgb565.md`)

### E. Display Path

22. **Right-size compose buffers:** `drawbuf.te_compose_buffers = 1` when build is longer (saves 460 KB PSRAM); `= 2` when render/present is longer (`render_side ≈ 3` TE periods while build is shorter, up to +19%).
23. **Detect when the display paces the frame** (fps piles on one 60/N bucket; `frame - build` grows as build shrinks). Confirm by artificially shortening build in an A/B; past that point CPU wins only buy slip margin.
24. **Region-drawn Canvas apps** (frame-level meshes, culling boxes, taller presenter partitions, row-span rasterization, channel-first fetches, fast vector gradients): `references/region-apps.md`.

### F. Hardware Engines (Last, Measured, with Fallbacks)

25. **PIE SIMD (core 1, compute-bound integer loops only, ~+3%/kernel).** Scalar-probe first, add first-block self-check + permanent scalar fallback + block/mismatch counters + all-block verify build, then run same-boot A/B. Memory-bound copies lose under PIE. (`references/pie-simd.md`, `assets/pie_*.S`)
26. **PPA / 2D-DMA (leave OFF in production).** A soft reset mid-transfer hangs the 2D-DMA engine until full power-off (`DMA2D transfer timeout`, breaking the display presenter).
27. **CORDIC (do not use).** ~94 ns register access, 2 ms timeout rounds to 0 ticks at 100 Hz, Q31 diverges from libm.
28. **Hardware JPEG codec.** Asset/photo tool only (~14 ms decode, ~6.6 ms encode @ 480×480 q90, ~34 KB). Keep big aligned buffers once allocated. (`references/assets-and-rgb565.md` §2–3)

### What Did Not Pay (Measure Before Trying)

- Shadow frame to shrink bus transfers (`TE_SYNC` pushes full frames).
- PIE on memory-bound copies; SWAR bilinear; halving work by screen halves.
- DMA2D for RGB565→RGBA (unsupported).
- Hot band code or libm in IRAM while scratches are tight.
- Caching inputs that change every frame (probe hit rate first).
- Cross-frame pipelining on bandwidth-bound frames; copying small flash textures into PSRAM.
- Raising a shared-core helper priority above the render task (slips present).
- Over-splitting dirty rects when drawing dominates over planning.

## Hitches (Worst Frame)

A frame exceeding the stall threshold (e.g. 500 ms) cancels active touches:

- **Periodic rebuilds** (sky, clock face, weather): first optimize exact math (hoist 1D terms, divide-free `/255`, bbox circles), then spread rows across frames into a second buffer and swap whole (gate: *lags only*, never half-swapped).
- **Landing frame of a spread stage:** Do not give it an extra frame (costs a TE present). If unioning two distant dirty rects wastes ≥ 16 kpx, repaint two rects in the same frame and repair the double-buffered mirror as `prev_rects - curr_rects` (test against a simulated double-buffered mirror, not only the panel).
- **Screenshots:** Hold the published plane with a `held_until` deadline to prevent torn captures, and exclude capture windows from fps.
- **Touch stall rule:** Keep cancel timeout above the slowest legitimate frame (e.g. > 500 ms when page opens take 200–350 ms); clamp app step separately (e.g. 250 ms).

## Measuring & Proving Output Identity

- **Profiler:** Per-core accumulating timers (`P0`/`P1`), printed once per 5 s window alongside heap (internal/PSRAM free & largest) and **app state** line. Parse newest boot only with `scripts/perf_windows.py` (accepts plain-text `mosaico.py iris logs --snapshot` or Gateway JSON; set `TAG_PREFIX` if not `app`).
- **Same-boot A/B:** Compile both variants, alternate every 20 s between frames, reset counters, drop the first window after each switch, and group by app state. Busy scenes can swing ±2 fps across boots.
- **Host gates (`ctest --no-tests=error`, check build exit code first):** output hashes (idle + heavy), reference fuzz, sub-rect vs full, damage sufficiency, parallel == serial (fake clock), trajectory hashes, exhaustive checks on small domains (all 2³² floats for fast `floorf`/`fmaxf`).
- **Negative control for every gate:** Break the change on purpose (drop a cache-key field, skip a dirty write) and confirm the gate fails.
- **Races:** macOS TSan can miss heap races. Enforce "producer never writes what draw reads" by `mprotect`ing the displayed plane read-only during builds (`assets/producer_contract_test.c`).
- **FP contraction & skip bounds:** Pin `-ffp-contract=off` in host gates (device GCC emits `fmadd.s`). For approximate skip predicates against tiny thresholds, add absolute rounding slack (`~128 ε·S`, `S` = max coordinate) on top of relative margin, verified with an audit build and a zero-slack negative control.
- **Device-only code in shared paths** must land in its host twin, driven by repeated-DOWN panel polls.

## Freeing Internal SRAM Without Losing Frames

1. **Attribute first:** Separate build dir with frame pointers + heap tracing (depth 8) + `esp_idf_size`/`nm`.
2. **Make placements runtime-switchable** (NVS bitmask) to separate free moves (stacks, state: ~0%) from expensive ones (hot band scratches: −16%; draw buffer: −5%).
3. **Stacks:** Compute-only and band-worker stacks go to PSRAM safely (redirect third-party tasks via `-Wl,--wrap=xTaskCreatePinnedToCore`). Keep flash/NVS-writing tasks (`esp_mmu_map`) on internal stacks (or proxy NVS saves to a lazy internal-stack task) and keep call-heavy producer stacks / hot render-target structs internal. Size stacks from runs that exercise every path (e.g. Opus audio), not idle.
4. **PSRAM & allocator:** Try `SPIRAM_MALLOC_ALWAYSINTERNAL=0` (often frees ~50 KB internal at ~0 fps cost). Convert full-screen render scratch to row-chunk strips (spill rare huge masks to heap). Move software FIFOs/log rings/tables to PSRAM; keep DMA buffers internal.

## Device Operations & Checkpoints

Use the workspace's `mosaico.py iris` CLI (see `references/device-ops.md` and workspace `docs/project-gateway.md`):
- Omit `--skip-build` after edits; confirm `firmware_sha256 == shasum -a 256 build/<app>.elf`.
- Record each round (what was measured, change, gates + negative controls, same-boot A/B fps & `interval max`, failures) and archive `build/sdkconfig` with each checkpoint tag.

## Reference Files & Assets

- `references/pipeline.md` — build/commit split, producer task, blocking hand-off, dual-core bands, compose buffers, spread rebuilds.
- `references/memory-and-float.md` — soft-float, ROM/libm traps, cache/PSRAM numbers, dirty rects, internal SRAM placement.
- `references/assets-and-rgb565.md` — XIP asset budget, hardware JPEG decode/encode quirks, blue-noise dithering.
- `references/region-apps.md` — region-drawn Canvas apps, mirrors, textured meshes, transitions, vector fills.
- `references/pie-simd.md` — ESP32-S31 PIE ISA facts, self-check and verify patterns.
- `references/measurement-and-gates.md` — profiler, log format, A/B switch, gate list, negative controls, `mprotect` guard.
- `references/device-ops.md` — `mosaico.py iris` build/flash/measure loop and shell traps.
- `scripts/perf_windows.py` — parse newest-boot perf windows and A/B summaries from `iris logs --snapshot` or Gateway JSON.
- `assets/` — `producer_runner.c`, `gsp_producer_adapter.c`, `producer_contract_test.c`, `pie_expand565.S`, `pie_repack565.S`.
