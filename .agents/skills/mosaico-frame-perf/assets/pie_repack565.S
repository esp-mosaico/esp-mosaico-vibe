/* SPDX-License-Identifier: MIT
 * ESP32-S31 PIE: RGBA8888 -> RGB565 band repack, 16 pixels per block.
 *
 * Exactly the unshaded scalar loop in render_shaded():
 *     out = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
 * which on a u16 lane is ((r & 0xf8) << 8) | ((g & 0xfc) << 3) | (b >> 3):
 * dropping the low bits before the shift is the same as masking after it, and
 * the three fields do not overlap, so OR is the whole story. Each shift is a
 * VMUL.U16: by 256 with SAR 0, by 8 with SAR 0, and by 1 with SAR 3 (a LOGICAL
 * right shift; VSLD.16 is arithmetic). A channel byte is at most 255, so
 * 255 * 256 = 65280 stays inside the lane.
 *
 * Getting the channels apart: VUNZIP.8 qx,qy splits the 32 bytes (qx||qy) into
 * even bytes (-> qx) and odd bytes (-> qy). One pass over two RGBA registers
 * leaves R,B in one and G,A in the other; a second pass over the two halves
 * leaves each channel's 16 bytes in one register. VZIP.8 with a zero register
 * then widens 8 of those bytes into 8 u16 lanes.
 *
 * The shaded path (sleeping) stays scalar. The PIE exists only on core 1, and
 * CFG stays 0 (force-aligned), so the caller passes 16-byte aligned pointers
 * and whole 16-pixel blocks.
 */
#include "sdkconfig.h"
#if CONFIG_IDF_TARGET_ESP32S31
.text
.balign 4
.option push
.option norvc

/* void app_repack565_pie(const uint8_t *src, uint16_t *dst, unsigned blocks); */
.global app_repack565_pie
.type app_repack565_pie, @function
app_repack565_pie:
    beqz a2, .Rdone
    esp.movx.r.sar t4
    esp.movx.r.cfg t5
    li t3, 0
    esp.movx.w.cfg t3
.Rblock:
    esp.vld.128.ip q0, a0, 16          /* px 0-3  */
    esp.vld.128.ip q1, a0, 16          /* px 4-7  */
    esp.vld.128.ip q2, a0, 16          /* px 8-11 */
    esp.vld.128.ip q3, a0, 16          /* px 12-15 */
    esp.vunzip.8 q0, q1                /* q0 = R,B px0-7    q1 = G,A px0-7 */
    esp.vunzip.8 q2, q3                /* q2 = R,B px8-15   q3 = G,A px8-15 */
    esp.vunzip.8 q0, q2                /* q0 = 16 red bytes q2 = 16 blue bytes */
    esp.vunzip.8 q1, q3                /* q1 = 16 green     q3 = 16 alpha (unused) */

    /* widen each channel's bytes into u16 lanes: zipping with a zero register
     * leaves the low 8 values in the channel register and the high 8 in the
     * zero one. */
    esp.zero.q q3
    esp.vzip.8 q0, q3                  /* q0 = red px0-7,   q3 = red px8-15 */
    esp.zero.q q7
    esp.vzip.8 q1, q7                  /* q1 = green px0-7, q7 = green px8-15 */
    esp.zero.q q6
    esp.vzip.8 q2, q6                  /* q2 = blue px0-7,  q6 = blue px8-15 */

    li t3, 0
    esp.movx.w.sar t3
    la t6, .R256
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q5, q0, q4            /* r * 256 */
    la t6, .Rf800
    esp.vldbc.16.ip q4, t6, 0
    esp.andq q5, q5, q4                /* (r & 0xf8) << 8 */
    la t6, .R8
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q0, q1, q4            /* g * 8 (red px0-7 is spent) */
    la t6, .R07e0
    esp.vldbc.16.ip q4, t6, 0
    esp.andq q0, q0, q4                /* (g & 0xfc) << 3 */
    esp.orq q5, q5, q0
    li t3, 3
    esp.movx.w.sar t3
    la t6, .R1
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q2, q2, q4            /* b >> 3 */
    esp.orq q5, q5, q2
    esp.vst.128.ip q5, a1, 16          /* px 0-7 */

    /* the upper halves: red in q3, green in q7, blue in q6 */
    li t3, 0
    esp.movx.w.sar t3
    la t6, .R256
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q5, q3, q4
    la t6, .Rf800
    esp.vldbc.16.ip q4, t6, 0
    esp.andq q5, q5, q4
    la t6, .R8
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q0, q7, q4
    la t6, .R07e0
    esp.vldbc.16.ip q4, t6, 0
    esp.andq q0, q0, q4
    esp.orq q5, q5, q0
    li t3, 3
    esp.movx.w.sar t3
    la t6, .R1
    esp.vldbc.16.ip q4, t6, 0
    esp.vmul.u16 q6, q6, q4
    esp.orq q5, q5, q6
    esp.vst.128.ip q5, a1, 16          /* px 8-15 */

    addi a2, a2, -1
    bnez a2, .Rblock
    esp.movx.w.sar t4
    esp.movx.w.cfg t5
.Rdone:
    ret
.size app_repack565_pie, .-app_repack565_pie

.option pop
.section .rodata
.balign 16
.R1:    .short 1
.R8:    .short 8
.R256:  .short 256
.Rf800: .short 0xf800
.R07e0: .short 0x07e0
#endif
