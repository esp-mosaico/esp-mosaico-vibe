# Memory placement, bounded clears, and soft-float/libm traps

## Contents
1. Soft-float and libm: find it, fix it exactly
2. The S31 memory system in numbers
3. Two cores on PSRAM: why halves get slower
4. Clear and scan only what was dirtied (dirty-rectangle tracking)
5. Internal SRAM for the hottest scratch
6. Alignment

## 1. Soft-float and libm

The S31 toolchain is single-float ABI: every `double` operation is a libgcc call (~100 cycles). A Mac has
hardware doubles, so host profiles never show this. fangya's first device run was 2.84 s per frame
because the per-pixel samplers used `double` accumulators: converting the rendering files to float took
the frame from 2870 to 630 ms.

Find it:
```bash
riscv32-esp-elf-nm -u build/esp-idf/<component>/CMakeFiles/.../<file>.c.obj | grep -E 'df3|sfdf|dfsf|fixdf|floatsidf'
```

Convert together, or it silently promotes back to double: the types, **every literal** (`.5` is a
double — write `.5f`), and the libm calls (`sinf`, `sqrtf`, `powf`...). Grep `.inc` files too: fangya's
hottest sampler lived in an `#include`d `.inc`, so converting the `.c` that includes it gained nothing.

Do not convert behaviour-bearing code (IMU gesture classification, microsecond timestamps, physics
thresholds): float changed a gesture boundary and broke a gate. Rendering-only conversion can still
change pixels by 1 LSB — that is a product decision (show the diff, ask before re-blessing).

libm traps on riscv32-esp-elf even in float code:
- `fminf`/`fmaxf` compile to two far calls to `__issignalingf` before the `fmin.s`. Replace with an
  inline that returns exactly what C returns, NaN included:
  `static inline float fy_fminf(float a,float b){return (a<b||b!=b)?a:b;}` (and `>` for max).
- `lroundf`/`lround` go through double; `floorf`/`ceilf` are out-of-line. Exact inline versions:
  ```c
  static inline int ifloorf(float v){int i=(int)v;return i-(v<(float)i);}
  static inline int iceilf(float v){int i=(int)v;return i+(v>(float)i);}
  static inline int lroundf_i(float v){int t=(int)v;float f=v-(float)t;return f>=.5f?t+1:f<=-.5f?t-1:t;}
  ```
  (valid inside int range; prove equality over the domain actually used.)
- `(float)int64`, `(int64)float` and every `sinf/cosf/tanf` above π/4 call the **ROM's**
  `__floatdisf`/`__fixsfdi`, which use software double: ~1,750 cycles a round trip, 9 µs per sine.
  Wrap them with bit-exact integer code (SKILL.md lever 15; fangya `integration/play/fy_romfix.c`).
  Everything else in picolibc's float libm is fast (0.16–0.4 µs).
- A value damped toward zero can get stuck as a subnormal forever (`a + (b-a)*p` cannot move it), which
  both slows every multiply and defeats "exactly zero → skip" fast paths. Snap to the target within
  1e-20 (far below any visible effect) and prove trajectories are identical over minutes of motion.

Per-step libm calls dominate an app step that runs several fixed-rate physics steps per frame: precompute
sin/cos tables at reset, keep frames (rotation + translation) instead of recomputing trig per point.

## 2. The S31 memory system in numbers

From `build/sdkconfig` of a Mosaico project:
`CONFIG_CACHE_L1_DCACHE_SIZE=0x10000` (64 KB, shared by both cores), `CONFIG_CACHE_L1_ICACHE_SIZE=0x4000`,
64-byte lines, `CONFIG_SPIRAM_MODE_OCT`, `CONFIG_SPIRAM_SPEED_250M`, `CONFIG_SPIRAM_XIP_FROM_PSRAM`
(code runs from PSRAM too). Internal SRAM on the board after a GSP app with workspaces: ~130–160 KB
free, but the *largest block* is what limits a buffer (30–85 KB depending on history).

Measured costs on core 1 with the app running (probe, 384×32 band):
RGB565→RGBA expand into PSRAM 87.8 ns/px, RGBA→RGB565 repack from PSRAM 67.5 ns/px. The same loops into
internal SRAM run ~1.5× faster. A memcpy PSRAM→PSRAM of damage rectangles: ~0.036 µs/px.

## 3. Two cores on PSRAM

Splitting fangya's face render (two eyes) across both cores made each half ~1.6× slower than when drawn
alone (17 ms vs 10.75 ms per eye): both working sets (≈256 KB each: a 150 KB canvas, a 37 KB clip plane,
a 68 KB rasterizer context) compete for one 64 KB data cache and one PSRAM bus. The same happens between
the band workers and between a build and the display DMA. Remedies that worked: shrink the working set
(§4) and move the hottest scratch to internal SRAM (§5). Scheduling tricks don't help.

## 4. Clear and scan only what was dirtied

Symptom in the profile: phases that are "just setup" (canvas clear, clip-plane clear, merge, composite,
restore) costing milliseconds regardless of how much is drawn. Pattern (fangya `native/face/fy_vg.c`,
`fy_face.c`, `fy_actor.c`):

- Per target, keep the rectangle `[x0,x1)×[y0,y1)` outside which the buffer is known to be zero, plus the
  **owner** pointer it describes (and the size). A second rectangle for a clip/mask plane.
- **Every writer extends it**: the rasterizer's span loop (the path's clamped bbox), the image blitter
  (its clamped bbox), any direct writer outside the rasterizer (a cheek wash: mark the mask's non-zero box,
  computed once when the immutable mask is bound), and merges (mark the source's rectangle *before*
  copying, so a bail-out-and-redraw still clears what was partially copied).
- A clearing target zeroes only the rectangle, then empties it. A clip zeroes only the previous clip's
  rectangle, then records its own bbox (even if empty).
- **Unknown state → whole plane:** a different buffer, a different size, a non-clearing target (content
  written by someone else), or a reference build whose frozen rasterizer doesn't track — reset the
  rectangle to the full target.
- Consumers use it: merge only the second half's rectangle; composite only the face's rectangle (valid
  because `over` with source alpha 0 is a no-op); restore only last frame's composited rectangle.

Exactness: the invariant "zero outside the rectangle" makes every bounded operation equal to the full one.
Prove with the output hashes and reference fuzz, and **negative controls**: dropping the fill tracking
failed 5 suites, dropping clip tracking failed 3; dropping image tracking failed none — because every
face image is clipped inside a tracked fill, which is itself worth knowing. Gain in fangya: 12.17 → 13.03
fps; build 71 → 67 ms.

## 5. Internal SRAM for the hottest scratch

Candidates: buffers touched several times per band/tile (fangya's 480×32 RGBA band scratch is expanded,
drawn into and repacked every band), small hot tables, per-worker rasterizer state if it fits.

Procedure:
1. Log the heap at boot before and after the workspaces:
   `internal free / largest | psram free / largest` (`heap_caps_get_free_size`,
   `heap_caps_get_largest_free_block`, `heap_caps_get_minimum_free_size`).
2. Allocate the hot scratch **early** (before fragmentation) with
   `heap_caps_aligned_alloc(16, n, MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT)`, only if the largest block fits
   and at least ~64 KB stays free (radio, USB, RPC and the producer stack need room; watch the minimum-
   ever free, which can dip ~40 KB below the steady state).
3. Bind it through an API that falls back to the built-in PSRAM store (`fy_actor_bind_region` for
   context 0, `fy_actor_ctx_bind_region` for extra contexts). Output must not depend on where the
   scratch lives — prove parallel == serial with the scratch pre-filled with garbage.
4. Do it for **every** core's context: fangya had only core 0's scratch internal for weeks; moving core
   1's took 13.1 → 13.6 fps (band time 36.6 → 33.4 ms per core).
5. Re-check after every feature round. The fast path falls back silently when something else takes the room:
   - **fragmentation**: `free` 117 KB but `largest` 52 KB — a 61 KB scratch went to PSRAM (−4…7 %). Small early
     allocations carve up the one big block; allocate the big scratches first.
   - **new statics**: every `static` buffer lands in internal RAM (Cloudling: +27 KB of audio tables pushed a
     46 KB render strip out; build 32 → 35 ms). Put feature buffers in structs allocated in PSRAM when the
     feature starts, or `EXT_RAM_BSS_ATTR` for task-only tables.
   - **stacks**: new code can change GCC's inlining and grow a frame several-fold (fangya: `fy_app_advance`
     848 → 3888 B when a helper with a 3 KB snapshot got inlined; the GSP render task had 952 B headroom left).
     Compare `-fstack-usage` of the device compile against the last good build and mark such helpers
     `noinline`; log the render task's high-water mark.
   Log at boot which memory each scratch got and warn when a fast-path allocation fell back.

## 6. Alignment

- Workspaces handed to `*_init` functions that check `alignof(max_align_t)` must come from
  `heap_caps_aligned_alloc(_Alignof(max_align_t), ...)` — plain `heap_caps_malloc` returned memory the
  init rejected, which aborted boot and rolled back to Recovery (host malloc hides this).
- Planes that SIMD kernels load from must be 16-byte aligned *including their offset inside a struct*:
  declare them `__attribute__((aligned(16)))`. fangya's world plane sat 8 bytes off inside the stage
  struct, so the first PIE expand build never ran a single block (caught only by a counter).

## 64-bit integer division is a software call too (Cloudling, 2026-09-23)

`riscv32-esp-elf-nm -u` on a hot object showing `__udivdi3`/`__divdi3` means a `uint64_t` division in a pixel loop.
Cloudling's image blit did four per pixel (`(uint64_t)acc * a256 / div / 256 / 255`); the cloud bank cost 96–110 ms
per sky repaint. Exact fix: bound the operands (here ≤ 2^32 for single-tap draws) and fold nested floor divisions
into one — floor(floor(floor(x/a)/b)/c) = floor(x/(a·b·c)) for non-negative integers — so it becomes one 32-bit
division by a constant (a multiply-high). Keep the 64-bit path for inputs outside the bound, check the identity on
the full bound plus random values, and run a negative control (divisor off by one) through the render hash. −22 %.
Division by a runtime float (radial gradients' `/qa`) can take a reciprocal product only if every consumer (a table
index, a branch sign) falls back to the exact quotient within a margin of its boundary — gate it with a random test
and a control that removes the fallback (it must fail).
