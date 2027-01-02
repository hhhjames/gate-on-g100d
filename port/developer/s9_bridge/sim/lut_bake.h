/* lut_bake.h - everything NOVA does to colour, baked into the one 9x9x9 table the G100D's image pipeline applies.
 *
 * Each node goes through all stages at 8.8 bits and is rounded to the table's 6 bits once, at the end:
 *   (the camera's V-Log L picture -> an ordinary one) -> white balance -> film (curve or table, at its strength) -> Live LUT (at its opacity) -> tone -> saturation -> mixer
 * Curves work on R, G and B separately, as the camera's own tone curve does. Integers only.
 */
#pragma once
#include "plat.h"
#include "feat.h"
#include "lutc.h"
#include "gfx.h"
#include "lut3d.h"
#include "lut_math.h"

/* GX80 plan uses absolute luma + chroma. apply_packed alone sets 0x05. */
static inline void g100d_apply_table(u8 *image, const u16 *packed, u32 serial)
{
    lut3d_apply_packed(image, packed, serial);
    lut3d_set_flags(image, 7);
}

/* Fast integer atan2(y, x) returning angle in [0..255] (256 = 360 deg).
 * Standard octant approximation, max error < 1.5 deg, zero float.
 */
static int lb_atan2_256(int y, int x)
{
    if (x == 0 && y == 0) return 0;
    int ax = x < 0 ? -x : x;
    int ay = y < 0 ? -y : y;
    int a;
    if (ax >= ay) {
        /* 0..32 (0..45 deg) */
        int t = (ay * 32 + (ax >> 1)) / ax;
        /* mild linear correction for tan curve */
        a = t + ((t * (32 - t)) >> 7);
    } else {
        int t = (ax * 32 + (ay >> 1)) / ay;
        a = 64 - (t + ((t * (32 - t)) >> 7));
    }
    if (x >= 0 && y >= 0) return a;
    if (x <  0 && y >= 0) return 128 - a;
    if (x <  0 && y <  0) return 128 + a;
    return (256 - a) & 255;
}

/* from feat_g100d.c */
int g100d_wb_gains(int *r, int *g, int *b);
int g100d_film_curve(u16 out[256]);              /* 8-bit code -> Q8 code; 0: the film is not a curve film */
int g100d_tone_curve(u16 out[256]);              /* the tone tuner; 0: neutral */
int g100d_film_sat_pct(void);                    /* colour of a curve film at its strength, 100 = unchanged */
const u8 *g100d_film_table(int *strength), *g100d_live_table(int *strength);
const u8 *g100d_plain_first(void);               /* six bits a value; 0: the picture is an ordinary one, or what comes takes it as it is */

typedef union {
    u32 scale_row[1024];
    u8 lut[LUT9_BYTES];
} g100d_phase_scratch;

static void lb_curve(const u16 *t, int p[3])
{
    int c[3], e[3]; lb_split(p, c, e);
    for (int k = 0; k < 3; k++) { int i = c[k] >> 8, f = c[k] & 255; c[k] = i >= 255 ? t[255] : t[i] + (((t[i + 1] - t[i]) * f + 128) >> 8); }
    lb_join(c, e, p);
}
static void lb_table(const u8 *t, int strength, int p[3])
{
    int o[3]; lut9_sample(t, p[0], p[1], p[2], o);
    for (int k = 0; k < 3; k++) p[k] += (lb_code(o[k]) - p[k]) * strength / 100;
}
static void lb_sat(int pct, int p[3])
{
    for (int k = 1; k < 3; k++) p[k] = (128 << 8) + (p[k] - (128 << 8)) * pct / 100;
}
/* 8-band mixer: saturation and hue by colour, in the chroma plane.
     * Band order in cfg: 0=Red, 1=Orange, 2=Yellow, 3=Green, 4=Cyan, 5=Blue, 6=Violet, 7=Magenta
     * True BT.601 YCbCr atan2(Cr-32, Cb-32) angles in [0..255]:
     * BAND_HUE = atan2(Cr, Cb) of each colour, 256 = 360 degrees */
#ifndef LUT_BAKE_EXTERN_MIXER
void lb_mixer_tables(short sat[256], short rot[256])
{
    static const u8 BAND_HUE[8] = { 77, 95, 119, 171, 205, 247, 14, 43 };
    const int *ms = &cfg.cm_s0, *mh = &cfg.cm_h0;
    for (int a = 0; a < 256; a++) {
        int sum = 0, s = 0, h = 0;
        for (int b = 0; b < 8; b++) {
            int d = a - (int)BAND_HUE[b]; if (d > 128) d -= 256; if (d < -128) d += 256; if (d < 0) d = -d;
            if (d < 36) { sum += 36 - d; s += (36 - d) * ms[b]; h += (36 - d) * mh[b]; }          /* tent, about 50 degrees */
        }
        sat[a] = (short)(sum ? s / sum : 0); rot[a] = (short)(sum ? h * 273 / sum : 0);          /* one step of hue = 1.5 degrees */
    }
}
void lb_mixer(const short sat[256], const short rot[256], int p[3])
{
    int b = p[1] - (128 << 8), r = p[2] - (128 << 8); if (!b && !r) return;
    int a = lb_atan2_256(r, b), s = 100 + sat[a]; if (s < 0) s = 0;
    b = b * s / 100; r = r * s / 100;
    if (rot[a]) { int c = g_cos(rot[a]), n = g_sin(rot[a]), t = (b * c - r * n) >> 12; r = (b * n + r * c) >> 12; b = t; }
    p[1] = (128 << 8) + b; p[2] = (128 << 8) + r;
}
#else
void lb_mixer_tables(short sat[256], short rot[256]);
void lb_mixer(const short sat[256], const short rot[256], int p[3]);
#endif

/* Writes 729 x {Y, Cb, Cr} (0..63). Returns 0 when nothing is active: the picture stays the camera's own. */
static int lut_bake_final(u8 dst[LUT9_BYTES])
{
    u16 film_y[256], tone_y[256]; short mix_s[256], mix_h[256];
    int wb[3], film_s = 0, live_s = 0;
    int has_wb = g100d_wb_gains(&wb[0], &wb[1], &wb[2]), has_curve = g100d_film_curve(film_y), has_tone = g100d_tone_curve(tone_y);
    int film_sat = has_curve ? g100d_film_sat_pct() : 100, sat = lb_clamp(100 + cfg.look_sat, 0, 200), has_mixer = mixer_active();
    const u8 *film = g100d_film_table(&film_s), *live = g100d_live_table(&live_s);
    const u8 *plain = g100d_plain_first(); u32 acc = 0; int nb = 0;
    if (!has_wb && !has_curve && !has_tone && !has_mixer && !film && !live && film_sat == 100 && sat == 100) return 0;
    if (has_mixer) lb_mixer_tables(mix_s, mix_h);
    for (int i = 0; i < 729; i++) {
        int p[3]; lb_node(i, p);
        if (plain) for (int k = 0; k < 3; k++) { while (nb < 6) { acc |= (u32)*plain++ << nb; nb += 8; } p[k] = lb_code((int)(acc & 63) << 8); acc >>= 6; nb -= 6; }
        if (has_wb) {
            int c[3], e[3]; lb_split(p, c, e);
            for (int k = 0; k < 3; k++) c[k] = lb_clamp((c[k] * wb[k] + 50) / 100, 0, 255 << 8);
            lb_join(c, e, p);
        }
        if (has_curve) lb_curve(film_y, p);
        if (film_sat != 100) lb_sat(film_sat, p);
        if (film) lb_table(film, film_s, p);
        if (live) lb_table(live, live_s, p);
        if (has_tone) lb_curve(tone_y, p);
        if (sat != 100) lb_sat(sat, p);
        if (has_mixer) lb_mixer(mix_s, mix_h, p);
        for (int k = 0; k < 3; k++) dst[3 * i + k] = lb_six(p[k]);
    }
    return 1;
}
