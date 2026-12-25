/* SPDX-License-Identifier: MIT
 * ESP32-S31 PIE: RGB565 -> RGBA8888 band expand, 16 pixels per block.
 *
 * Exactly the scalar loop in render_shaded():
 *     r = p >> 11;  g = (p >> 5) & 63;  b = p & 31;
 *     d[0] = (r << 3) | (r >> 2);   d[1] = (g << 2) | (g >> 4);
 *     d[2] = (b << 3) | (b >> 2);   d[3] = 255;
 * Both channel expansions are one exact multiply. For r < 32 the OR has no
 * overlapping bits, so (r << 3) | (r >> 2) = 8r + floor(r/4) = floor(33r/4)
 * because 32r is a multiple of 4; for g < 64 likewise
 * (g << 2) | (g >> 4) = 4g + floor(g/16) = floor(65g/16). VMUL.U16 multiplies
 * and shifts right by SAR, so each is one instruction: 33r <= 1023 and
 * 65g <= 4095 stay far inside the u16 lane, and the results are <= 255.
 * The extractions use the same instruction: VMUL.U16 by 1 with SAR = n is a
 * LOGICAL right shift, which VSLD.16 (arithmetic) cannot do for a pixel whose
 * bit 15 is set.
 *
 * Byte order: RGB565 pixels read as u16 lanes give one lane per pixel.
 * VUNZIP.8 qx,qy splits the 32 bytes (qx||qy) into even bytes (-> qx) and odd
 * bytes (-> qy), so unzipping a channel's two halves leaves its 16 values --
 * the low bytes -- in one register. VZIP.8/16 interleave back: measured on the
 * board, VZIP.8 q0,q1 leaves a0 b0 a1 b1 ... in q0 and the rest in q1.
 *
 * The PIE exists only on core 1, and CFG stays 0 (force-aligned access), so the
 * caller passes 16-byte aligned pointers and whole 16-pixel blocks.
 */
#include "sdkconfig.h"
#if CONFIG_IDF_TARGET_ESP32S31
.text
.balign 4
.option push
.option norvc

/* void app_expand565_pie(const uint16_t *src, uint8_t *dst, unsigned blocks); */
.global app_expand565_pie
.type app_expand565_pie, @function
app_expand565_pie:
    beqz a2, .Ldone
    esp.movx.r.sar t4
    esp.movx.r.cfg t5
    li t3, 0
    esp.movx.w.cfg t3
.Lblock:
    esp.vld.128.ip q0, a0, 16          /* 8 pixels */
    esp.vld.128.ip q1, a0, 16          /* 8 more   */

    /* red: p >> 11, then floor(33r/4) */
    li t3, 11
    esp.movx.w.sar t3
    la t6, .Lone
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q2, q0, q4
    esp.vmul.u16 q3, q1, q4
    li t3, 2
    esp.movx.w.sar t3
    la t6, .L33
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q2, q2, q4
    esp.vmul.u16 q3, q3, q4
    esp.vunzip.8 q2, q3                /* q2 = 16 red bytes */

    /* green: (p >> 5) & 63, then floor(65g/16) */
    li t3, 5
    esp.movx.w.sar t3
    la t6, .Lone
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q3, q0, q4
    esp.vmul.u16 q5, q1, q4
    la t6, .Lmask63
    esp.vldbc.16.ip q4, t6, 0
    esp.andq q3, q3, q4
    esp.andq q5, q5, q4
    li t3, 4
    esp.movx.w.sar t3
    la t6, .L65
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q3, q3, q4
    esp.vmul.u16 q5, q5, q4
    esp.vunzip.8 q3, q5                /* q3 = 16 green bytes */

    /* blue: p & 31, then floor(33b/4) */
    la t6, .Lmask31
    esp.vldbc.16.ip q4, t6, 0
    esp.andq q5, q0, q4
    esp.andq q6, q1, q4
    li t3, 2
    esp.movx.w.sar t3
    la t6, .L33
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q5, q5, q4
    esp.vmul.u16 q6, q6, q4
    esp.vunzip.8 q5, q6                /* q5 = 16 blue bytes */

    /* alpha, then interleave to RGBA */
    la t6, .Lopaque
    esp.vldbc.8.ip q6, t6, 0           /* q6 = 16 x 0xff */
    esp.vzip.8 q2, q3                  /* q2 = R,G px0-7   q3 = R,G px8-15 */
    esp.vzip.8 q5, q6                  /* q5 = B,A px0-7   q6 = B,A px8-15 */
    esp.vzip.16 q2, q5                 /* q2 = px0-3       q5 = px4-7 */
    esp.vzip.16 q3, q6                 /* q3 = px8-11      q6 = px12-15 */
    esp.vst.128.ip q2, a1, 16
    esp.vst.128.ip q5, a1, 16
    esp.vst.128.ip q3, a1, 16
    esp.vst.128.ip q6, a1, 16

    addi a2, a2, -1
    bnez a2, .Lblock
    esp.movx.w.sar t4
    esp.movx.w.cfg t5
.Ldone:
    ret
.size app_expand565_pie, .-app_expand565_pie

.option pop
.section .rodata
.balign 16
.Lone:    .short 1
.L33:     .short 33
.L65:     .short 65
.Lmask63: .short 63
.Lmask31: .short 31
.Lopaque: .byte 0xff
#endif
