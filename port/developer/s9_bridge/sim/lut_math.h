/* lut_math.h - fixed-point colour maths on the nodes of the camera's 9x9x9 YCbCr table. 8-bit codes in Q8 everywhere;
 * 6 bits only when a finished table is written. Full-range BT.601, no floats, 32-bit products. */
#pragma once
#include "plat.h"
#include "lutc.h"

static inline int lb_clamp(int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); }
static inline int lb_code(int six)                    /* lut9_sample output -> 8-bit code: 4 v, the last cell is 31 codes wide */
{ return six <= 56 << 8 ? six * 4 : (224 << 8) + (six - (56 << 8)) * 31 / 7; }
static inline u8 lb_six(int code)                     /* 8-bit code -> table value */
{ return (u8)lb_clamp(code <= 224 << 8 ? (code + 512) >> 10 : 56 + (((code - (224 << 8)) * 7 / 31 + 128) >> 8), 0, 63); }
static inline void lb_node(int i, int p[3])
{
    p[0] = i / 81; p[1] = i / 9 % 9; p[2] = i % 9;
    for (int k = 0; k < 3; k++) p[k] = (p[k] == 8 ? 255 : p[k] * 32) << 8;
}
/* YCbCr -> RGB inside 0..255 (c) and the part outside (e). Many nodes lie outside RGB: a stage works on c, and e is
 * added back, so that interpolation between those nodes and their neighbours stays right for real colours. */
static inline void lb_split(const int p[3], int c[3], int e[3])
{
    int b = p[1] - (128 << 8), r = p[2] - (128 << 8);
    int v[3] = { p[0] + ((22970 * r + 8192) >> 14), p[0] - ((5638 * b + 11700 * r + 8192) >> 14), p[0] + ((29032 * b + 8192) >> 14) };
    for (int k = 0; k < 3; k++) { c[k] = lb_clamp(v[k], 0, 255 << 8); e[k] = v[k] - c[k]; }
}
static inline void lb_join(const int c[3], const int e[3], int p[3])
{
    int r = c[0] + e[0], g = c[1] + e[1], b = c[2] + e[2];
    p[0] = (1225 * r + 2404 * g + 467 * b + 2048) >> 12;
    p[1] = (128 << 8) + ((-691 * r - 1357 * g + 2048 * b + 2048) >> 12);
    p[2] = (128 << 8) + ((2048 * r - 1715 * g - 333 * b + 2048) >> 12);
}
