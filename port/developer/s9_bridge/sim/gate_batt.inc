/* The charge in figures, under the battery of the camera's own display: 100, 75, 50, 20 or 5 %, the five steps the camera itself
 * knows. Included by the camera side of both models. The figures stand only where the camera shows its battery and has nothing
 * below it, so they come and go with its own display. */
#include "gate_batt_figures.h"
enum { BATT_W = 56, BATT_H = 20 };
static u32 batt_px(int pct, int x, int y)            /* a pixel of them, x from the right edge to the left; 0 = nothing */
{
    static const u32 C[4] = { 0, 0x030201ffu, 0x918f90ffu, 0xfdfefbffu };      /* not quite the shades of the camera: so they are known again */
    int w = 20, n = 5;                               /* the per cent sign */
    if (x >= 20) {
        int k = (x - 20) / 12, d = k == 2 ? pct / 100 : k == 1 ? pct / 10 % 10 : pct % 10; x = (x - 20) % 12;
        if (k > 2 || (k && pct < (k == 1 ? 10 : 100))) return 0;
        w = 12; n = d < 3 ? d : d == 5 ? 3 : 4;
    }
    const u8 *p = BATT_FIG + n * 60 + y * w / 4; x = w - 1 - x;
    u32 c = C[p[x >> 2] >> 2 * (x & 3) & 3];
    return pct == 5 && c == C[3] ? 0xff6451ffu : c;
}
static int batt_old, batt_now;                       /* the figures before, and those that stand there */
static int batt_mine(u32 v, int x, int y) { return v && ((batt_now && v == batt_px(batt_now, x, y)) || (batt_old && v == batt_px(batt_old, x, y))); }
/* x1, y: the right edge of the battery and the row where the figures begin, in pixels of the layer; half: rows of double height */
static int batt_room(const u32 *fb, u32 stride, int x1, int y, int half)
{
    u32 rows = 0, cols = 0;
    for (int j = -42; j < BATT_H; j += 4) {
        const u32 *p = fb + (u32)((y + j) >> half) * stride + x1 - 1; u32 hit = 0;
        if (j > -8 && j < 0) continue;
        dcache_clean_inv((void *)((u32)(p - 63) & ~63u), 320u);
        for (int i = 0; i < (j < 0 ? 64 : BATT_W); i += 2) { u32 v = p[-i]; if ((v & 255u) > 96u && v >> 8 && !(j >= 0 && batt_mine(v, i, j))) hit |= 1u << (i >> 1); }
        if (j < 0) { rows += hit != 0; cols |= hit; } else if (hit) return 0;
    }
    return rows > 4 && (cols & (cols - 1u));
}
static void batt_put(u32 *fb, u32 stride, int x1, int y, int half, int pct)      /* pct 0: take them away */
{
    if (pct != batt_now) { batt_old = batt_now; batt_now = pct; }
    if (!batt_old && !pct) return;
    for (int j = 0; j < BATT_H; j += 1 + half) {
        u32 *p = fb + (u32)((y + j) >> half) * stride + x1 - 1, a = (u32)(p - BATT_W + 1) & ~63u; dcache_clean_inv((void *)a, 320u);
        for (int i = 0; i < BATT_W; i++) {
            u32 v = p[-i], n = v, c;
            if (batt_old && v && v == batt_px(batt_old, i, j)) n = 0;
            if (pct && (c = batt_px(pct, i, j)) != 0 && (!(n & 255u) || !(n >> 8))) n = c;
            if (n != v) p[-i] = n;
        }
        dcache_clean_inv((void *)a, 320u);
    }
}
