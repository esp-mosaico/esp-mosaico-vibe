# PIE SIMD on the ESP32-S31: facts, process, kernels

## Contents
1. When PIE pays
2. ISA facts measured on the board
3. Exact integer formulations
4. The process (probe → kernel → self-check → verify build → A/B)
5. Caller pattern
6. The expand/repack kernels, explained
7. Reference material

## 1. When PIE pays

PIE instructions cost ~7 ns each on core 1 against ~3 ns for scalar ones, so a kernel wins only when it
replaces many scalar operations per byte moved. Compute-bound loops win (an 11-tap blur: 9.7× in a
microbenchmark); memory-bound loops don't (a 128-bit copy was *slower* than the scalar copy). Only
core 1 has the unit, so a kernel speeds up only the work that runs there — pair it with an adaptive
work split or the gain stays on one core.

Reference calibration: exact bilinear body sampling ~1 ms/frame (runs broken every ~13 px by texel-row
changes); band expand RGB565→RGBA +0.5 fps; band repack +0.4 fps.

## 2. ISA facts measured on the board

- **Core 1 only (multi-core build required).** Guard both at compile time (`!defined(CONFIG_FREERTOS_UNICORE)`) and runtime (`esp_cpu_get_core_id()==1`, outside ISRs and critical sections). A core-0 task executing a PIE instruction is force-migrated (overriding its pinning); unicore builds cannot rely on migration, and an ISR or critical section panics. Always keep and test the scalar fallback.
- **PIE-capable scalar registers:** a0–a5, s0–s1, s8–s11, t3–t6. Post-increment immediates are
  multiples of 16 (−128..112). Save and restore SAR and CFG in every kernel (`esp.movx.r/w.sar`,
  `esp.movx.r/w.cfg`) — other kernels depend on them.
- **Right shifts:** `esp.vsld.16` by a negative amount is **arithmetic** (0x8000 >> 8 = 0xff80) and
  saturates signed results. A **logical** right shift by n is `esp.vmul.u16` by a broadcast 1 with SAR = n
  (the product is shifted right by SAR); SAR = 0 keeps the low 16 bits of a product exactly.
- **Alignment:** with CFG = 0 a misaligned `esp.vld.128` is *force-aligned* — it silently reads the 16
  bytes at the aligned address below. CFG = 3 enables hardware misaligned access at ~4 extra instructions
  per load/store. Prefer aligned data and CFG = 0; check the actual pointers.
- **Zip/unzip:** this assembler accepts only the in-place two-operand forms; the three-operand rows in
  the esp-dl reference are rejected ("illegal operands"), as is `esp.vldext.u16.ip q, a, imm`. Measured:
  - `esp.vzip.8 q0,q1`: q0 = a0 b0 a1 b1 … a7 b7, q1 = a8 b8 … a15 b15
  - `esp.vunzip.8 q0,q1`: q0 = even bytes of (q0‖q1), q1 = odd bytes
  - `.16` variants: the same by 16-bit elements
  Zipping with a zeroed register widens bytes into u16 lanes; unzipping two u16-lane registers packs
  their low bytes into one register.
- Broadcast constants from `.rodata` with `esp.vldbc.16.ip q, t6, 0` (`la t6, label` first) and
  `esp.vldbc.8.ip` for bytes. With only q0–q7, reload constants rather than pinning them.
- `esp_cpu_get_cycle_count()` counts *instructions* on this core, not time — time with `esp_timer`.

## 3. Exact integer formulations

Make the kernel exact by construction and write the proof in the file header.

- RGB565 channel expansion: `(r<<3)|(r>>2) = ⌊33r/4⌋` for r < 32 and `(g<<2)|(g>>4) = ⌊65g/16⌋` for g < 64
  (the OR has no overlapping bits; 32r and 64g are multiples of the divisor) → one `vmul.u16` each with
  SAR 2 / SAR 4. Lanes stay ≤ 4095 before the shift, ≤ 255 after.
- RGB565 packing: `((r>>3)<<11)|((g>>2)<<5)|(b>>3) = ((r&0xf8)<<8)|((g&0xfc)<<3)|(b>>3)`: multiply by 256 / 8
  (SAR 0), mask, OR; `b>>3` as multiply by 1 with SAR 3.
- Bilinear on bytes read as u16 lanes (R,B in low bytes, G,A in high): with fx, fy in 0..256,
  top = a(256−fx)+b·fx and bot = c(256−fx)+d·fx stay ≤ 65280; H = (top>>8)(256−fy)+(bot>>8)fy and
  L = (top&255)(256−fy)+(bot&255)fy stay ≤ 65280; out = (H + 128 + (L>>8)) >> 8 equals the scalar
  `(Σ w·p + 32768) >> 16`. Two 8-lane passes cover four RGBA pixels.

## 4. The process

1. **Scalar reference** exists and is the gate on the host.
2. **Hotspot confirmed on the board** with the phase profiler (per-core timers).
3. **Probe** (diagnostic, core-1 task, removed before any clean build): time the production scalar loop on
   the real buffers (PSRAM vs internal) *with the app running*, e.g. 87.8 ns/px; dump the result of any
   instruction whose semantics you haven't measured on known **16-byte aligned** inputs.
4. **One kernel**, whole blocks, aligned pointers, SAR/CFG saved.
5. **Self-check in production:** the first block is compared with the scalar result; any difference sets
   the state to 0 (off for good) and the block is rewritten by the scalar path. State −1 = checking,
   1 = verified, 0 = off. A wrong kernel can then cost speed, never pixels.
6. **Counters** exported to the status line (blocks run, mismatches). A kernel that "works" with 0 blocks
   is not running (e.g. a plane 8 bytes off alignment).
7. **Verify build** (`-DAPP_PIE_VERIFY=1`): re-check every block in scalar for a few minutes of real use
   (e.g. 72.8 M pixels per kernel, 0 mismatches), then build without it.
8. **Same-boot A/B** or a before/after on the same scene; keep only if it pays.

## 5. Caller pattern

```c
#if defined(ESP_PLATFORM) && defined(CONFIG_IDF_TARGET_ESP32S31) && !defined(CONFIG_FREERTOS_UNICORE)
void app_expand565_pie(const uint16_t*src,uint8_t*dst,unsigned blocks);
static int pie_state=-1;                       /* -1 checking, 1 verified, 0 off */
unsigned long pie_blocks,pie_bad;              /* printed by the status line */
#endif
...
 int ix=x,end=x+width;
#if defined(ESP_PLATFORM) && defined(CONFIG_IDF_TARGET_ESP32S31) && !defined(CONFIG_FREERTOS_UNICORE)
 if(pie_state&&esp_cpu_get_core_id()==1){
  int s0=ix;                                    /* first column where both pointers are 16-aligned */
  while(s0<end&&((((uintptr_t)(srow+s0))|((uintptr_t)(drow+s0*4)))&15u))s0++;
  int blocks=(end-s0)/16;
  if(blocks>0){
   if(pie_state<0){ uint8_t chk[64]; scalar16(srow+s0,chk);
     app_expand565_pie(srow+s0,drow+s0*4,blocks);
     if(memcmp(chk,drow+s0*4,64)){pie_state=0;pie_bad++;} else pie_state=1; }
   else app_expand565_pie(srow+s0,drow+s0*4,blocks);
   if(pie_state>0){ pie_blocks+=blocks; scalar(ix..s0); ix=s0+blocks*16; }
  }
 }
#endif
 scalar(ix..end);                               /* tail, or everything when PIE is off */
```

Keep special cases (a shaded/tinted variant, NULL source) on the scalar path.

## 6. The expand/repack kernels

`assets/pie_expand565.S` (16 px per block): two loads (8 px each as u16 lanes) → red `p>>11` then ⌊33r/4⌋,
green `(p>>5)&63` then ⌊65g/16⌋, blue `p&31` then ⌊33b/4⌋ → `vunzip.8` packs each channel's 16 bytes →
`vzip.8`(R,G), `vzip.8`(B,0xff) → `vzip.16` twice → four stores of RGBA.

`assets/pie_repack565.S`: four loads (16 RGBA px) → `vunzip.8` twice splits R,B / G,A, twice more splits
channels → `vzip.8` with zero widens to u16 lanes → multiply/mask/OR per half → two stores.

Both keep CFG = 0 and require 16-byte aligned pointers and whole blocks.

## 7. Further reading

- ESP32-P4 PIE SIMD ISA reference (same ISA as ESP32-S31, shipped with ESP-DL); always trust board measurements over operand forms in docs.
- Included templates in `assets/pie_expand565.S` and `assets/pie_repack565.S` show verified, exact 16-pixel kernels.
