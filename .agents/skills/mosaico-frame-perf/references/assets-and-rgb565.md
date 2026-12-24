# Assets are memory; RGB565 output without banding

Two things that look like "content" questions decide frame rate on the S31: how many bytes of assets the image
carries (under `CONFIG_SPIRAM_XIP_FROM_PSRAM` they are PSRAM), and how a gradient is reduced to RGB565 (the
reduction runs in the hottest loops). Distilled from ESP32-S31 asset and RGB565 dithering rounds.

## Contents
1. The asset budget under XIP_FROM_PSRAM
2. Photos as JPEG through the hardware decoder
3. The hardware JPEG encoder (photos, captures)
4. Dithering to RGB565
5. Proving a dither and measuring banding

## 1. The asset budget

With XIP_FROM_PSRAM the whole app image (code, rodata, embedded blobs) is copied into PSRAM at boot. Every
embedded byte is a byte of PSRAM, and PSRAM is also where the frame planes, the two-core workspaces and every
transient buffer live. A starved PSRAM does not fail loudly: fangya's two-core face workspace (267 KB) stopped
fitting, the app fell back to one core, and busy scenes lost 18 %.

Audit, in this order, whenever `psram free` at boot drops below ~1 MB:
- **Embedded assets nothing reads.** A 460 KB static backdrop was linked in and copied to PSRAM although the app
  passed NULL for it (the sky was always built). Grep every `.incbin`/embedded symbol for a reader; log at boot.
- **Per-pixel effects baked into stamps.** Soft shadows stored per pixel made 90 bubble stamps 1.25 MB; storing
  the text alone and drawing the CSS shadow at run time (alpha shifted 2 px, three box passes ≈ σ 4.2) gave the
  same look for a fraction.
- **Photographic images stored raw.** Three 480×480 RGB888 sky photos were 1.85 MB; as JPEG q90 4:4:4, 53 KB (§2).
- **Transient copies.** A 460 KB copy of the world plane for the photo tool: encode straight from the plane (§3).
- **Duplicate display buffers** (a screen-mirror shadow, a second compose buffer): see pipeline.md §7.

fangya after the audit: app image 11.89 → 9.77 MB, PSRAM free 75 KB → 1.25–1.48 MB, frame rate unchanged.
Log `psram free` and `largest` next to each other at boot and after the first scene change: a big free total
with a small largest block still fails large allocations (PSRAM fragments at run time).

## 2. Photos as JPEG through the hardware decoder

The S31 has a hardware JPEG codec (`esp_driver_jpeg`). A 480×480 q90 4:4:4 photo decodes in ~14 ms. Use it for
**immutable photographic assets decoded rarely** (boot, a scene change), never per frame.

Measure the product difference before proposing it, on the final RGB565 output (not on RGB888): fangya's sky at
four times of day moved by mean 0.52/255, max one RGB565 level, 22 % of pixels by a level, no visible blocks
(`reports/v39/sky_jpeg_compare_q90_444.png`). This is a look change: the user decides.

**Two decoder surprises (IDF master, 2026-09, both measured on the board):**
1. **The RGB output is BT.601 *limited* range** (16–235), whatever `conv_std` suggests. JPEG/JFIF is full range,
   so the photo came out 3–5 levels too bright (dusk mean 146.8/134.3/140.1 vs 142.0/131.1/136.5; the
   limited-range formula predicted the board's numbers). Ask for `JPEG_DECODE_OUT_FORMAT_YUV444` and convert
   yourself with libjpeg's integer tables (jdcolor.c: `SCALEBITS 16`, `FIX()`, `ONE_HALF`) — that is what Pillow
   uses, so the host bake and the board agree to the bit.
2. **The YUV444 pixel is Cr, Cb, Y in memory** (pixel (0,0) read 132 128 71 where Pillow's Y/Cb/Cr were 71/128/132).

Build-in checks that caught both: the bake records each decoded photo's mean per channel; the board logs its own
mean next to the bake's after every first decode (a swapped channel or range error shows as a difference of
several levels; correct is ≤ 0.1). Template: fangya `integration/play/fy_sky_jpeg.c` + `tools/bake_sky_jpeg39.py`.

Integration that kept every host gate valid:
- The stage reads base rows through a source interface (`fy_stage_sky_source_t {need(mask), row(base,y,out)}`);
  `need()` runs before a rebuild's first row, decodes what that rebuild reads and **frees what it does not**, so
  one photo (~0.7 MB RGB888) is resident outside a scene change.
- The host keeps the original raw assets; a host test hands the stage a source that returns the blob's own rows,
  with the blob cut where the board's is, and requires the same output every frame (`sky_source_exact`; control:
  a one-row-off source is caught).
- To drop the raw photos from the device blob without changing any offset, repack them as the blob's last
  entries (verify every output byte-identical after the repack), then truncate the device copy at the first of
  them and assert `size == tail offset` at boot.
- DMA wants cache-aligned buffers: allocate input/output with `jpeg_alloc_decoder_mem`, copy the (small) JPEG in.
- Decode happens where a hitch is tolerable (boot, the scene change) — 14 ms decode + 47 ms colour conversion.
  A scene change becomes one step instead of a cross-fade if the old photo is evicted; say so in the report.

## 3. The hardware JPEG encoder

`jpeg_encoder_process` takes RGB565 directly, so a capture encodes straight from the displayed/world plane:
480×480 q90 ≈ 32–35 KB in ~6.6 ms, no 460 KB copy. Two rules:
- **Take the output buffer once and keep it.** The encoder asks for an aligned ~192 KB output buffer; allocated per
  shot, the second shot failed once PSRAM had fragmented (largest block 196,608 B). Allocate at first use, keep.
- **Read the plane at a consistent moment** (between commits, or under the same hold a screenshot uses), and do the
  file write on a worker task; report the result back through the owner of the app state (pipeline.md §9).

## 4. Dithering to RGB565

Truncating an 8-bit gradient to RGB565 shows as layer lines ("层纹") on the CO5300. What worked:

- **A 64×64 blue-noise threshold matrix** (void-and-cluster, deterministic seed; fangya
  `tools/bake_bluenoise34.py`, Cloudling `tools/bake_bluenoise.py`). An 8×8 or 4×4 Bayer matrix removes the lines
  but reads as a regular crosshatch on this panel; blue noise removed both (board: periodic energy in a smooth patch
  197 M → 8.9 M, 22×).
- **Dither everything that becomes RGB565 from a gradient**: the live sky, the dimmed world behind a menu, full-page
  art. Keep the exact reduction for text, small stamps and the character (dither on antialiased edges only adds
  noise, and those have frozen references).
- **Static RGB565 assets baked on the host: Floyd–Steinberg** error diffusion at bake time (fangya
  `tools/dither_background34.py`: 989 → 1175 colours, the truncation's −0.16 bias gone).
- **Cheap forms.** "Add a scaled threshold, then truncate" costs a multiply-add per channel; the straightforward
  "multiply, divide by 255, compare" doubled a full-page draw (4.73 → 7.53 ms). With the add form and the exact
  shift identity for `/255` it was 5.66 ms. Exact identities (checked over every operand):
  `(v + 1 + (v >> 8)) >> 8 == v / 255` for v ≤ 65534; `(x * 32897) >> 23 == x / 255` for x ≤ 66298.
  A dimming blend `(c·a + d·(255−a) + 127) / 255` becomes a dither by replacing the rounding constant 127 with the
  pixel's threshold n from the matrix (fangya `dim_n`): with n = 127 it is bit-identical to the old dim (all 65,536 inputs), and it moves at most
  one level anywhere in the range.
  Cloudling, same boot: Bayer 26.25 fps, blue noise through per-row pointer arrays into the per-level rounding
  tables 25.72, arithmetic div255 rounding 24.83; a RAM copy of the threshold table changed nothing. Keep an RPC
  switch between forms for the A/B.
- **Frozen references keep the old reduction.** Put the dither behind a stage switch
  (`fy_stage_set_sky_dither(false)`) so frozen compositor comparisons render truncation; re-baseline the product's
  own references only by the user's decision, with before/after crops and the max/mean level change.

## 5. Proving a dither and measuring banding

- **It is a dither and nothing else**: every output within one RGB565 level of the exact value (exhaustive over
  small domains, millions of samples otherwise); with the neutral threshold it is bit-identical to the old path.
- **The negative control must be able to fail.** A weak control (threshold scaled down) passed the gates and proved
  nothing; a channel swap was flagged in all 3,706 states. If a deliberate break passes, strengthen the control
  before trusting the gate.
- **Numbers for "banding is gone"** (host and board screenshots of the same frame): longest flat colour run along
  a gradient (menu page 98 → 14 px; dimmed pet 85 → 4 px), distinct colours, and the periodic energy of a smooth
  patch (FFT outside the low-frequency core) for crosshatch. Board screenshots are display-list replays, so they
  show the dither the app produced — the panel's own look still needs the user's eyes.
