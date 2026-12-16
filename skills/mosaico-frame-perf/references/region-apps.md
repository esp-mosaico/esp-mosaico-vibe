# Apps whose frame is drawn region by region (Cloudling: 1.8 → 27 fps, same pixels)

Cloudling (`demo/weather/projects/cloudling`, records in its `docs/device-perf-*`) draws from a Canvas callback
that GSP hands several regions per frame. Everything paid per *call* instead of per *frame* is paid once per
region. The fangya levers in SKILL.md still apply; this file holds what was specific to that shape, in the order
the passes found it.

## Contents
1. Per-call work that belongs to the frame
2. Producer with full mirrors
3. Proof habits this shape needs
4. States and transitions
5. Textured meshes on RISC-V
6. Display cadence and copies
7. Vector fills

## 1. Per-call work that belongs to the frame (1.8 → 6.5 fps)

- **Anything a layer rebuilds on every call belongs to the frame.** The cloud's 825-vertex warp mesh was rebuilt
  by the measure pass and by each region: ~34 ms a time, ~7 times a frame. Built once in the step
  (`cl_world_t.body_mesh`) and passed in: 1.8 → 3.3 fps on its own. Guard it with a revision counter the step
  bumps, and fall back to the full path when the boxes do not belong to the world being drawn.
- **Cull layers by a box the measure pass produces.** Measuring each layer separately (`measure_begin`/`end` per
  layer) gives an exact box per layer; a region skips every layer it does not touch. Exactness comes free because
  the box is measured from the same draw code. Gate: "regions composed == one full render"; negative control:
  shrink every box by 2 px.
- **Split a layer whose box spans the screen.** Header (top) and guardian card (bottom) in one layer made one box
  covering everything, so every region drew both: 55 ms per frame. Two layers: ~0.
- **Check the two-core split actually runs before tuning it.** The threshold was 48 rows and the board's regions
  were ~30, so the worker had never run. One `core=1` line in the profiler answers this; 12 rows: 3.56 → 4.7 fps.
- **Ask the presenter for taller partitions.** `drawbuf.lines`/`buffers`/`in_psram` in the display target config:
  120 rows × 2 buffers in PSRAM turned ~7.5 regions per frame into 2.2 and amortised per-region fixed costs.
- **Fetch the channel that decides first.** A bilinear tap that drops the pixel on alpha ≤ .5 can read alpha
  alone first and skip the other 12 loads (+5 %: the mesh covers the texture's transparent margins).
- **Hoist vertex-shader terms that depend on one coordinate.** Two sines use only the row y, a cosine only the
  column u: 4 `sinf` + 1 `cosf` per vertex became 2 `sinf`, mesh 38 → 12 ms. Identical inputs to the same
  function are bit-exact, so the frame hashes do not move.

## 2. Producer with full mirrors (6.5 → 7.7 fps)

When the app cannot own the displayed plane, a producer can paint into two RGB565 mirrors of the screen. Before
painting, each build copies across the rectangle the previous build painted into the other mirror, so both always
hold the whole picture; the draw callback only copies rows. +11 % at 920 KB of PSRAM. Prove it on the board: a
verify build renders every frame in full *inside the producer* and compares it with its mirror (a comparison in
the draw callback cannot pass — the world has moved on). Negative control: skip the cross-mirror copy.

Also in that pass:
- **Integer divisions in pixel loops.** An ordered-dither conversion divided by 32640 three times a pixel (`divu`
  20–35 cycles). A 64 × 256 table per channel scale filled from the same expression is exact by construction: +4 %.
  Prove on a whole random frame against the old expression; poison one entry as the control.
- **PIE needs integer lanes.** Before a kernel for a float-weighted blend, measure on the host what fixed-point
  weights change (here 5.7–10.3 % of bytes, up to 3 levels) and hand that number to the product owner.
- **Compile-time switches from the environment stick.** `if(DEFINED ENV{X})` in a component CMakeLists is read at
  configure time and stays in CMakeCache.txt; a "release" measurement was really a verify build (3.8 fps). Use a
  cache option and log it at boot. Deleting CMakeCache.txt re-resolves gspc from the user cache: pin
  `GSPC_EXECUTABLE`.

## 3. Proof habits this shape needs (7.6 → 8.3 fps)

- **Byte-identical must hold for the device's composition, not only the one-region render.** Band and region edges
  can change pixels (a clamped blur box, a fill rasterised relative to a region-clipped box). Make the band test
  zero-tolerance and sweep many cut rows — a test on the middle row missed a fill that a per-row sweep caught.
  Then boundaries may move freely and an adaptive split costs nothing.
- **Drive a verify build through real inputs.** The mirror check passed for minutes idle and failed within seconds
  of injected taps: a thread-identity flag in the shared struct instead of `__thread` let the render task mutate
  the world mid-build.
- **Dirty tracking needs a zero-tolerance oracle through the same frame path**, with every overlay opened,
  animated and closed. Hand-written overlay rects miss shadows and the frame an animation ends on. Generic rule:
  union the layer's measured box (now and last frame) whenever a rule fires or the box changes.
- **A total check beats a sampled one when the domain is small**: `cl_ffloor`/`cl_fceil` against libm over every
  finite float below 2^23 (2.5 G values, ~1 min on the host).
- **A cache's negative control must land on the frame the probe writes.** "Rebuild every other frame" passed every
  gate because the probe's last frame was a rebuilt one; the opposite parity failed loudly. If a deliberate break
  passes, suspect the control.

## 4. States and transitions (a product decision to drop low-weight effects)

- **Profile every state.** Idle ran 7.5 fps while rain, snow, storm and night ran 2 fps unmeasured. Add a
  scene/overlay cycler to the profiling build that labels its windows, and effect-level timers (shadow, blur,
  fill, text) inside the layer timers.
- **A slow scene can be a slow transition.** After a switch the hour and weather levels changed every frame, so a
  cache keyed on them repainted the full sky every frame for dozens of frames. Count repaints per field on the
  host to find the driver; throttle transitional repaints, and never patch the old cache with the new input. Look
  for near-invisible layers that cost most of a repaint (fog at < 1 % opacity was 2/3 of the sky).
- **When the user allows a look change, make it one switch** (`cl_quality.lite`): on for the board, off for host
  references; show a full-vs-lite diff per state and run the zero-tolerance gates in both modes.
- **Exactness should not cost area.** When the coordinate origin must cover the whole shape, rasterise only the
  rows the region needs: advance the edge along the same float path through the rows above.
- **Profile steady state and transition separately.** A 20 s cycle dominated by transitions hid the gains; keep
  only the last windows of 45 s phases.

## 5. Textured meshes on RISC-V (+7.6 %, mesh 57.5 → 28.7 ms)

Per-pixel edge tests and float texture coordinates cost more than the shading. Snap vertices to 1/16 px, use
integer edge functions with exact per-row spans (float estimate + integer correction, or a quotient/remainder
DDA), step texture coordinates in 16.16, anchor the stepped coordinates per triangle (so strips and regions stay
exact), cull cells per strip before setup, skip clamps for cells wholly inside the texture, and write a
word-reading span kernel specialised by constant flags (opaque cell, no tint, lighting table). Lighting that
depends on one coordinate becomes a table (v' = v·k + c per quarter pixel, built once per step on one thread).
Did not pay: SWAR bilinear, IRAM placement, the 459 KB texture copied from flash to PSRAM. A throwaway diagnostic
that pinned every tap to one texel (wrong picture, right instruction mix) showed scattered texture reads were only
17 % of the loop — pricing a texture-layout idea before building it. Stub the inner loop (shading off, triangles
skipped) to split "raster walk" from "shading" and get the ceiling.

## 6. Display cadence and copies

- **Check the cadence before optimising the build (+19 % in one line).** Log the render task's time from the
  tick's hand-off to the next tick (`render_side`) next to the producer's build. If `render_side` is ~3 TE periods
  (~50 ms) while the build is shorter, composition waits for the 23.5 ms GRAM transfer and misses the next TE
  edge: `drawbuf.te_compose_buffers = 2`. Keep one buffer only when the build is the longer side (fangya).
- **Count the render task's own copies.** vibe's `iris_screen_mirror` memcpys every presented partition into a
  460 KB shadow on the render task in case a screenshot is asked for. With a producer that keeps the published
  RGB565 plane, serve captures from that plane (copy, retry if a publish happened during the copy) and free the
  shadow: +10 %.
- **Measure a layer's box by what can paint, not by its geometry** (dirty −14 %, +6 %): a textured mesh with
  transparent margins has a box ~40 % larger than its painted pixels. Prove directly (paint the layer alone, every
  painted pixel inside the box) as well as with the stale-pixel gate — the gate alone missed a box 3 px too small.
- **Borrowing from fangya (8 → 16.5 fps on the home screen):** the ROM `__floatdisf/__fixsfdi` wrap (+15 %),
  blocking hand-off instead of polling at the tick (+14 %), re-checking every split after a big speed-up (a
  two-core mesh cost 7 ms of waiting after romfix because the worker shared a core with the render task), and
  `(x * 32897) >> 23` for an exact integer `/255` (x ≤ 65152) — a `/255` divide ate the whole gain of integer
  bilinear.

## 7. Vector fills (Cloudling round 10)

A 20 k-pixel gradient umbrella cost ~26 ms/frame. Profile *inside* the fill (rasterise / paint / stroke-coverage
slots) before changing anything — two guesses (lroundf, a PSRAM accumulator) moved nothing. What paid, exactly:
- step a linear gradient's position along the row, and fall back to the exact formula only within a band around
  each colour-table rounding boundary (prove with a random-gradient stress test: 0 index mismatches, measured
  drift well inside the band);
- tabulate the blend factor when all stops share one alpha;
- reject stroke pixels by line distance before div+sqrt.

Keep an RGB888 frame-hash gate built with the same optimisation flags as its reference (Apple clang contracts FMAs
at -O2) and a negative control. Never put a 1 KB table on a render-path stack here: with profiler locals it
corrupted the heap at boot.
