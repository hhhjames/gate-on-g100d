#pragma once
/* lut17_g100d.h - High-precision 17x17x17 RGB8 Tetrahedral 3D LUT engine for G100D stills.
 *
 * Designed to match Lumix S9 SOOC colour fidelity without 6-bit 9x9x9 hardware banding:
 *   - Live View / Video (ISP Unit A, unit==0) stays on the 0-lag 9x9x9 hardware LUT.
 *   - Still JPEGs (ISP Unit B, unit==1) optionally bypass hardware LUT and run this
 *     integer-only 6-simplex Tetrahedral 17x17x17 LUT on the 20MP YUV422/YUV420 buffer
 *     before HDF/Halation and JPEG encoding.
 *   - Zero static .bss/.far buffers: baked 19,652 B table lives in unused g_lease_pool
 *     tail (+0x12000..0x17800) while !menu_open, snapshotted transiently into OEM scratch.
 */
#include "plat.h"

#define LUT17_N           17
#define LUT17_NODES       4913u            /* 17 * 17 * 17 */
#define LUT17_RAW_BYTES   14739u           /* 4913 * 3 RGB8 bytes from MYLUTS.BIN v2 */
#define LUT17_BAKED_BYTES 19652u           /* 4913 * 4 packed {Y, Cb, Cr, 0} u32 words */
#define LUT17_SCRATCH_SZ  19712u           /* 64-byte aligned copy size */

/* Bake raw 17x17x17 RGB8 table + current NOVA colour pipeline (WB, film, opacity,
 * tone tuner, saturation, 8-band colour mixer) into 4913 packed {Y, Cb, Cr, 0} words.
 * Runs in nova_task (~2 ms), zero heap/BSS. */
void lut17_bake(const u8 *raw17, u32 *baked_out);

/* Apply baked 17x17x17 YCbCr-output Tetrahedral LUT in-place to MC3231 YUV422 (fmt=0)
 * or YUV420 (fmt=1) still image buffer. Zero floating-point, zero static memory. */
int lut17_process_yuv(u8 *y_plane, signed char *uv_plane,
                      u32 w, u32 h, u32 y_pitch, u32 uv_pitch, u32 fmt,
                      const u32 *baked);
