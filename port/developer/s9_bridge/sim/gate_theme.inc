/* The eight themes. In the firmware: colours, the pen, the cut of the marks, the handle (gate_charms.inc). On the card, in
 * A:\GATESKIN.BIN: the stuff of the menu, its key, the five things and the hand of two themes (tools/gate_skin.py makes the
 * file). Without the file the menu has a plain ground and everything else as always. */
#include "gate_charms.inc"
enum { BAG_LIME, BAG_LEATHER, BAG_NYLON, BAG_DOT, BAG_SATIN, BAG_STRAW, BAG_CAKE, BAG_RED, BAG_N };
enum { PEN_LINE, PEN_DOTS, PEN_PEARLS, PEN_STITCH, PEN_PIPING };
typedef struct {                                     /* colours with an alpha: RRGGBBAA, not multiplied */
    u32 lit;                                         /* what has been changed, on the picture */
    u32 ground, key;                                 /* plain, when there is no card */
    u32 ink, hi, cut;                                /* letters on the stuff, what has been changed; the edge under a letter pressed in */
    u32 on, val, dent;                               /* the same on the key */
    u32 pen, pen_cut, fill, lap;                     /* the drawing of the camera; the cloth of a pocket */
    u8 pen_w, pen_kind, lap_r, wide, track;          /* 1/16 px; corner of a pocket; letters thicker (1/4096 em) and further apart (1/1000 em) */
    u8 mark_w, mark_w5, mark_h, mark_h5; signed char slant; u8 round;      /* a mark and every fifth: width in 1/16 px, height */
    u8 pin, needle, big;                             /* how high the handle is: on a box, on the scale, on the key */
} skin_t;
static const skin_t SKINS[BAG_N] = {
    /* lime    */ { 0xD7FF3E, 0x141514, 0x434445, 0xF3F4EF, 0xD7FF3E, 0, 0xF2F3F1, 0xD7FF3E, 0, 0xE9ECE4, 0, 0xFFFFFF09, 0xFFFFFF0F, 24, PEN_LINE, 6, 0, 0, 32, 48, 13, 22, 0, 0, 14, 34, 46 },
    /* leather */ { 0xF2CC6C, 0x95472B, 0xCDB98E, 0xFFF4E0, 0xFFE38C, 0x320E04B3, 0x4A2112, 0x8C2F16, 0xFFFAEBBF, 0xFFDFA2, 0x2C0A00CC, 0x3C0E0029, 0x300A002B, 27, PEN_LINE, 16, 0, 0, 38, 38, 12, 20, 5, 1, 14, 32, 38 },
    /* nylon   */ { 0xFF9A5C, 0x474849, 0x434445, 0xF2F3F1, 0xFFB787, 0x00000099, 0xF2F3F1, 0xFFA05E, 0, 0xEEF0EE, 0x00000073, 0x00000029, 0xFFFFFF12, 30, PEN_LINE, 8, 92, 0, 64, 64, 9, 20, 0, 0, 14, 36, 46 },
    /* dots    */ { 0xFFB35C, 0x07080D, 0x0B0709, 0xE9EAF4, 0xFFB35C, 0, 0xF3F3F8, 0xFFB35C, 0, 0xDFE1F2, 0, 0, 0x14161FC8, 16, PEN_DOTS, 0, 0, 0, 64, 64, 7, 14, 0, 0, 10, 24, 26 },
    /* satin   */ { 0xFFC2CB, 0xB59688, 0xC9BCAA, 0x3F131B, 0x780A26, 0xFFF0E673, 0x5E2631, 0x9B2A45, 0, 0x6A2434, 0, 0xFFF6F03D, 0xFAF0EA78, 20, PEN_PEARLS, 18, 0, 0, 26, 26, 12, 17, 0, 1, 14, 34, 42 },
    /* straw   */ { 0xA9D2F7, 0xD8D2C5, 0xDCD9CF, 0x1C3A60, 0x9E1A22, 0, 0x21416A, 0xB0262E, 0, 0x2A5590, 0x1E283C47, 0xFFFFFF42, 0xFFFFFF9C, 32, PEN_STITCH, 12, 92, 0, 38, 38, 11, 20, -3, 1, 17, 42, 50 },
    /* cake    */ { 0xFF8E98, 0xC6D0A2, 0x3F2116, 0x4A2418, 0x941530, 0, 0xFFF1DF, 0xFFD9D2, 0, 0x5E3020, 0, 0xFFFFFF3D, 0xFFFFFF70, 30, PEN_PIPING, 20, 113, 0, 64, 64, 9, 18, 0, 1, 17, 40, 48 },
    /* red     */ { 0xFFFFFF, 0x1B1B1A, 0xC9C7C3, 0xF0EDE7, 0xFF6157, 0x000000CC, 0x1B1A19, 0xA80D16, 0xFFFFFFB3, 0xF4F1EA, 0x000000F2, 0xFFFFFF09, 0xFFFFFF0F, 22, PEN_LINE, 10, 0, 60, 26, 35, 11, 22, 0, 0, 12, 28, 34 },
};
static const skin_t *skin = &SKINS[0]; static int g_style;
static void skin_sync(void) { g_style = cfg.theme >= 0 && cfg.theme < BAG_N ? cfg.theme : 0; skin = &SKINS[g_style]; }

/* ---- the stuff of one theme, read from the card into the work memory ---- */
typedef struct { u8 w, h; short rsv; u32 pal, pix; } sk_pic;
typedef struct {
    u32 magic, len, check;
    u16 per, edge, mid, foot; u32 pal, rows;
    u16 key_h, key_l, key_m, rsv; u32 key_pal, key_pix;
    sk_pic obj[5];
    u32 letters, points; u16 n_letters, wide;
    u32 cells; u16 cell_y, cell_n; u32 cell_pal;
} sk_head;
_Static_assert(sizeof(sk_head) == 128, "GATESKIN.BIN");
static const char SKIN_PATH[] = "a:\\GATESKIN.BIN";
enum { SK_NONE, SK_READING, SK_READY, SK_PLAIN };    /* plain: no file, or not a good one */
static int sk_state, sk_theme; static u32 sk_from, sk_len, sk_at;
static const sk_head *sk(void) { return sk_state == SK_READY ? (const sk_head *)gate_pool() : 0; }
static sprite sk_sprite(u32 pal, u32 pix, int w, int h) { const u8 *b = gate_pool(); sprite s = { (u8)w, (u8)h, (const u32 *)(b + pal), b + pix }; return s; }
static void skin_drop(void) { sk_state = SK_NONE; faces[FACE_HAND].n = 0; }
static void skin_want(void) { faces[FACE_HAND].n = 0; sk_state = SK_READING; sk_theme = g_style; sk_len = sk_at = 0; }
static void skin_read(void)                          /* a part of it every round; the card may go at any time */
{
    enum { PART = 32768 }; u8 *b = gate_pool(); u32 hd[2]; int ok = 0;
    if (sk_state != SK_READING) return;
    if (p_fopen(SKIN_PATH)) { sk_state = SK_PLAIN; return; }
    if (!sk_len) {
        ok = p_fread(hd, 8) == 8 && hd[0] == 0x4E4B5347u && (hd[1] & 0xffff) == 1 && (int)(hd[1] >> 16) > sk_theme
            && !p_fseek(8 + 8 * (u32)sk_theme) && p_fread(hd, 8) == 8 && hd[1] >= sizeof(sk_head) && hd[1] <= GATE_ARENA && !(hd[1] & 3);
        sk_from = hd[0]; sk_len = hd[1];
    } else {
        u32 n = sk_len - sk_at > PART ? PART : sk_len - sk_at;
        ok = !p_fseek(sk_from + sk_at) && p_fread(b + sk_at, n) == (int)n; sk_at += n;
    }
    p_fclose();
    if (!ok) { sk_state = SK_PLAIN; return; }
    if (sk_at < sk_len || !sk_at) return;
    const u32 *w = (const u32 *)b; u32 h = 0x811c9dc5u; for (u32 i = 3; i < sk_len / 4; i++) h = (h ^ w[i]) * 0x01000193u;
    if (w[0] != 0x4E494B53u || w[1] != sk_len || w[2] != h) { sk_state = SK_PLAIN; return; }
    sk_state = SK_READY; const sk_head *s = sk();
    if (s->n_letters) { faces[FACE_HAND].t = (const gf_glyph *)(b + s->letters); faces[FACE_HAND].pts = b + s->points; faces[FACE_HAND].n = s->n_letters; }
}

/* ---- what lies under everything ---- */
static FAST void sk_row(u32 *d, int x0, int x1, const u8 *row, const u32 *pal, int per)      /* d[x0..x1) from a piece that goes on and on */
{
    int u = x0 % per; if (u < 0) u += per;
    for (int x = x0; x < x1; x++) { u8 b = row[u >> 1]; d[x] = pal[u & 1 ? b >> 4 : b & 15]; if (++u == per) u = 0; }
}
static FAST void ground(void)
{
    int w = tx1 - tx0; spent += (u32)(w * (ty1 - ty0)) * (ground_clear ? 1u : 8u);
    const sk_head *s = ground_clear ? 0 : sk();
    if (!s) { u32 c = ground_clear ? 0 : solid(skin->ground), *d = band; for (int i = w * (ty1 - ty0); i > 0; i--) *d++ = c; return; }
    const u8 *b = (const u8 *)s, *rows = b + s->rows; const u32 *pal = (const u32 *)(b + s->pal); int rb = s->per / 2;
    for (int y = ty0; y < ty1; y++) {
        int t = y - vy0, e = vy1 - y, r, p; if (t < s->edge) { r = t; p = 0; } else if (e <= s->foot) { r = s->edge + s->mid + s->foot - e; p = 2; } else { r = s->edge + (t - s->edge) % s->mid; p = 1; }
        sk_row(band_row(y), tx0, tx1, rows + r * rb, pal + 16 * p, s->per);
    }
    if (!s->cells) return;
    const u8 *c = b + s->cells; pal = (const u32 *)(b + s->cell_pal);
    for (int j = 0; j < s->cell_n; j++) { int y = s->cell_y + 6 * j; if (y + 6 <= ty0 || y >= ty1) continue; for (int i = tx0 < 0 ? 0 : tx0 / 6; i < 160 && i * 6 < tx1; i++) { u8 v = c[j * 80 + (i >> 1)]; v = i & 1 ? v >> 4 : v & 15; if (v) { int z = v > 7 ? 4 : 3; wash(6 * i + 1, y + 1, 6 * i + 1 + z, y + 1 + z, pal[v]); } } }
}
