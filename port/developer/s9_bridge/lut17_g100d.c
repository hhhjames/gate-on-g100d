/* lut17_g100d.c - Integer-only 17x17x17 RGB8 Tetrahedral 3D LUT baker & YUV422/420 still processor.
 *
 * Output nodes store packed {Y, Cb, Cr, 0} (u8 each) so the 20MP per-pixel inner loop:
 *   1) converts YUV -> RGB once per pixel (reusing chroma terms across each YUV422/420 block),
 *   2) runs branchless uniform-grid indexing + 6-simplex tetrahedral interpolation in 32 KB L1 cache,
 *   3) packs Y and Cr into one 32-bit word (0x00Cr00YY) to interpolate both channels in parallel,
 *   4) outputs YCbCr directly with zero RGB->YCbCr matrix multiply per pixel.
 */
#include "lut17_g100d.h"
#define LUT_BAKE_EXTERN_MIXER
#include "lut_bake.h"

typedef signed char s8;

static inline int cl255(int v) { return v < 0 ? 0 : (v > 255 ? 255 : v); }

/* Compact trilinear lookup in raw 17x17x17 RGB8 table (used only when WB/film is stacked under a Rec.709 17^3 LUT). */
static void raw17_sample_rgb_q8(const u8 *raw, const int rgb[3], int out[3])
{
    int i[3], f[3];
    for (int k = 0; k < 3; k++) {
        int q = (rgb[k] * 16 + 127) / 255;
        if (q < 0) q = 0; else if (q > 4096) q = 4096;
        i[k] = q >> 8; f[k] = q & 255;
        if (i[k] >= 16) { i[k] = 15; f[k] = 256; }
    }
    const u8 *p = raw + (((i[0] * 17) + i[1]) * 17 + i[2]) * 3;
    for (int c = 0; c < 3; c++) {
        int acc = 0;
        for (int a = 0; a < 2; a++) for (int b = 0; b < 2; b++) for (int d = 0; d < 2; d++) {
            int w = (a ? f[0] : 256 - f[0]) * (b ? f[1] : 256 - f[1]) * (d ? f[2] : 256 - f[2]);
            acc += w * p[((a * 289) + (b * 17) + d) * 3 + c];
        }
        out[c] = (acc + 32768) >> 16;
    }
}

static void rgb_to_ycc_q8(const int rgb[3], int p[3])
{
    int r = rgb[0], g = rgb[1], b = rgb[2];
    p[0] = (1225 * r + 2404 * g + 467 * b + 2048) >> 12;
    p[1] = (128 << 8) + ((-691 * r - 1357 * g + 2048 * b + 2048) >> 12);
    p[2] = (128 << 8) + ((2048 * r - 1715 * g - 333 * b + 2048) >> 12);
}

static void apply_curve_rgb(const u16 *t, int rgb[3])
{
    for (int k = 0; k < 3; k++) {
        int c = lb_clamp(rgb[k], 0, 255 << 8);
        int i = c >> 8, f = c & 255;
        rgb[k] = i >= 255 ? t[255] : t[i] + (((t[i + 1] - t[i]) * f + 128) >> 8);
    }
}

void lut17_bake(const u8 *raw17, u32 *baked_out)
{
    u16 film_y[256], tone_y[256];
    short mix_s[256], mix_h[256];
    int wb[3], film_s = 0, live_s = 100;
    int has_wb = g100d_wb_gains(&wb[0], &wb[1], &wb[2]);
    int has_curve = g100d_film_curve(film_y);
    int has_tone = g100d_tone_curve(tone_y);
    int film_sat = has_curve ? g100d_film_sat_pct() : 100;
    int sat = lb_clamp(100 + cfg.look_sat, 0, 200);
    int has_mixer = mixer_active();
    const u8 *film = g100d_film_table(&film_s);
    (void)g100d_live_table(&live_s);
    live_s = lb_clamp(live_s, 0, 100);
    if (has_mixer) lb_mixer_tables(mix_s, mix_h);

    int pre_stage = has_wb || has_curve || film_sat != 100 || (film != 0);
    for (int ir = 0, idx = 0; ir < 17; ir++) {
        int r0 = (ir * 255 * 256 + 8) >> 4;
        for (int ig = 0; ig < 17; ig++) {
            int g0 = (ig * 255 * 256 + 8) >> 4;
            for (int ib = 0; ib < 17; ib++, idx++) {
                int rgb[3] = { r0, g0, (ib * 255 * 256 + 8) >> 4 };
                int lout[3];
                if (!pre_stage) {
                    const u8 *e = raw17 + idx * 3;
                    for (int k = 0; k < 3; k++) lout[k] = (int)e[k] << 8;
                } else {
                    if (has_wb) {
                        for (int k = 0; k < 3; k++) rgb[k] = lb_clamp((rgb[k] * wb[k] + 50) / 100, 0, 255 << 8);
                    }
                    if (has_curve) apply_curve_rgb(film_y, rgb);
                    if (film_sat != 100 || film) {
                        int py[3], e0[3]; rgb_to_ycc_q8(rgb, py);
                        if (film_sat != 100) lb_sat(film_sat, py);
                        if (film) lb_table(film, film_s, py);
                        lb_split(py, rgb, e0);
                    }
                    raw17_sample_rgb_q8(raw17, rgb, lout);
                }
                if (live_s < 100) {
                    for (int k = 0; k < 3; k++) rgb[k] += ((lout[k] - rgb[k]) * live_s + (lout[k] >= rgb[k] ? 50 : -50)) / 100;
                } else {
                    for (int k = 0; k < 3; k++) rgb[k] = lout[k];
                }
                if (has_tone) apply_curve_rgb(tone_y, rgb);

                int p[3]; rgb_to_ycc_q8(rgb, p);
                if (sat != 100) lb_sat(sat, p);
                if (has_mixer) lb_mixer(mix_s, mix_h, p);
                baked_out[idx] = (u32)cl255((p[0] + 128) >> 8)
                               | ((u32)cl255((p[1] + 128) >> 8) << 8)
                               | ((u32)cl255((p[2] + 128) >> 8) << 16);
            }
        }
    }
}

/* Fast Cortex-A7 tetrahedral lookup using L1-resident pre-multiplied index tables. */
static inline __attribute__((always_inline)) u32 tet17_fast(
    const u32 *baked, const u16 *qr_i, const u8 *qg_i, const u8 *qb_i, const u8 *qf,
    int r, int g, int b)
{
    u32 fr = qf[r], fg = qf[g], fb = qf[b];
    const u32 *p = baked + ((u32)qr_i[r] + (u32)qg_i[g] + (u32)qb_i[b]);
    u32 c0 = p[0], c3 = p[289 + 17 + 1], c1, c2;
    u32 w0, w1, w2, w3;
    if (fr >= fg) {
        if (fg >= fb)      { c1 = p[289]; c2 = p[306]; w0 = 64u - fr; w1 = fr - fg; w2 = fg - fb; w3 = fb; }
        else if (fr >= fb) { c1 = p[289]; c2 = p[290]; w0 = 64u - fr; w1 = fr - fb; w2 = fb - fg; w3 = fg; }
        else               { c1 = p[1];   c2 = p[290]; w0 = 64u - fb; w1 = fb - fr; w2 = fr - fg; w3 = fg; }
    } else {
        if (fb > fg)       { c1 = p[1];   c2 = p[18];  w0 = 64u - fb; w1 = fb - fg; w2 = fg - fr; w3 = fr; }
        else if (fb > fr)  { c1 = p[17];  c2 = p[18];  w0 = 64u - fg; w1 = fg - fb; w2 = fb - fr; w3 = fr; }
        else               { c1 = p[17];  c2 = p[306]; w0 = 64u - fg; w1 = fg - fr; w2 = fr - fb; w3 = fb; }
    }
    u32 yr = w0 * (c0 & 0x00FF00FFu) + w1 * (c1 & 0x00FF00FFu)
           + w2 * (c2 & 0x00FF00FFu) + w3 * (c3 & 0x00FF00FFu) + 0x00200020u;
    u32 cb = (w0 * ((c0 >> 8) & 0xFFu) + w1 * ((c1 >> 8) & 0xFFu)
            + w2 * ((c2 >> 8) & 0xFFu) + w3 * ((c3 >> 8) & 0xFFu) + 32u) >> 6;
    return ((yr >> 6) & 0xFFu) | (cb << 8) | (((yr >> 22) & 0xFFu) << 16);
}

static __attribute__((noinline, optimize("O2"))) void lut17_tile_run(
    u8 *y_plane, s8 *uv_plane, u32 w2, u32 h, u32 y_pitch, u32 uv_pitch, u32 fmt,
    const u32 *baked, const u16 *qr_i, const u8 *qg_i, const u8 *qb_i, const u8 *qf)
{
    u32 ty[64], tuv[64];
    u8 *by = (u8 *)ty;
    s8 *buv = (s8 *)tuv;
    int aligned = (((u32)y_plane | (u32)uv_plane | y_pitch | uv_pitch) & 3u) == 0u;
    for (u32 y = 0; y < h; y++) {
        u8 *yr = y_plane + y * y_pitch;
        s8 *uvr = uv_plane + (fmt ? (y >> 1) : y) * uv_pitch;
        int write_uv = !fmt || ((y & 1u) != 0u) || (y + 1u == h);
        for (u32 x0 = 0; x0 < w2; x0 += 256u) {
            u32 chunk = w2 - x0;
            if (chunk > 256u) chunk = 256u;
            if (aligned && (chunk & 3u) == 0u) {
                const u32 *sy = (const u32 *)(yr + x0);
                const u32 *su = (const u32 *)(uvr + x0);
                u32 words = chunk >> 2;
                for (u32 i = 0; i < words; i++) { ty[i] = sy[i]; tuv[i] = su[i]; }
            } else {
                for (u32 i = 0; i < chunk; i++) { by[i] = yr[x0 + i]; buv[i] = uvr[x0 + i]; }
            }
            int rc = 0, gc = 0, bc = 0;
            u32 qprev = 0;
            for (u32 x = 0; x < chunk; x++) {
                if ((x & 1u) == 0u) {
                    int cb = (int)buv[x], cr = (int)buv[x + 1u];
                    rc = (22970 * cr + 8192) >> 14;
                    gc = -((5638 * cb + 11700 * cr + 8192) >> 14);
                    bc = (29032 * cb + 8192) >> 14;
                }
                int yv = (int)by[x];
                u32 q = tet17_fast(baked, qr_i, qg_i, qb_i, qf, cl255(yv + rc), cl255(yv + gc), cl255(yv + bc));
                by[x] = (u8)q;
                if ((x & 1u) == 0u) {
                    qprev = q;
                } else if (write_uv) {
                    buv[x - 1u] = (s8)((int)((((qprev >> 8) & 0xFFu) + ((q >> 8) & 0xFFu) + 1u) >> 1) - 128);
                    buv[x]      = (s8)((int)((((qprev >> 16) & 0xFFu) + ((q >> 16) & 0xFFu) + 1u) >> 1) - 128);
                }
            }
            if (aligned && (chunk & 3u) == 0u) {
                u32 *dy = (u32 *)(yr + x0);
                u32 *du = (u32 *)(uvr + x0);
                u32 words = chunk >> 2;
                for (u32 i = 0; i < words; i++) dy[i] = ty[i];
                if (write_uv) for (u32 i = 0; i < words; i++) du[i] = tuv[i];
            } else {
                for (u32 i = 0; i < chunk; i++) {
                    yr[x0 + i] = by[i];
                    if (write_uv) uvr[x0 + i] = buv[i];
                }
            }
        }
    }
}

int lut17_process_yuv(
    u8 *y_plane, s8 *uv_plane,
    u32 w, u32 h, u32 y_pitch, u32 uv_pitch, u32 fmt,
    const u32 *baked)
{
    if (!y_plane || !uv_plane || !baked) return 0;
    if (w < 2u || w > 6144u || h < 2u || h > 4608u) return 0;
    if (y_pitch < w || uv_pitch < w || (fmt != 0u && fmt != 1u)) return 0;

    u16 qr_i[256];
    u8 qg_i[256], qb_i[256], qf[256];
    for (int v = 0; v < 256; v++) {
        int q = (v * 1028 + 128) >> 8;
        int i = (q - (q >> 10)) >> 6;
        qr_i[v] = (u16)(i * 289);
        qg_i[v] = (u8)(i * 17);
        qb_i[v] = (u8)i;
        qf[v]   = (u8)(q - (i << 6));
    }
    lut17_tile_run(y_plane, uv_plane, w & ~1u, h, y_pitch, uv_pitch, fmt, baked, qr_i, qg_i, qb_i, qf);
    return 1;
}
