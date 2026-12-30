/* Tactile 「片门 GATE」 Bag Theme Renderer (7 themes: Gate Classic + 6 authentic camera-bag worlds):
 *   0: 经典青柠 (Gate Lime)   — clean transparent darkroom glass (default, zero texture overhead)
 *   1: 皮口袋   (Leather)     — pebbled saddle leather + cream saddle-stitching + brass snap stud
 *   2: 摄影包   (Camera Bag)  — ballistic Cordura weave + tactical webbing + burnt-orange pull tab
 *   3: 点阵     (Dot Matrix)  — midnight OLED + Bayer warm-gold pixel light field + 3x3 lit pixel cells
 *   4: 首饰盒   (Jewelry Box) — diamond-quilted blush velvet + lustrous pearl strand + gold-bezel pearl
 *   5: 草编篮   (Straw Bag)   — golden woven wicker + blue gingham lace + indigo stitches + white daisy
 *   6: 小蛋糕   (Cake Box)    — fluted pistachio cream + piped whipped-cream rosettes + glossy red cherry
 *
 * Uses real 16-colour RGB565 pixel-art tiles, trims and charms extracted from 「片门 GATE」 (gate_bag_art.inc). */
#include "gate_bag_art.inc"

enum { BAG_CLASSIC = 0, BAG_LEATHER = 1, BAG_NYLON = 2, BAG_DOT = 3, BAG_SATIN = 4, BAG_STRAW = 5, BAG_CAKE = 6, BAG_N = 7 };

typedef struct {
    u32 accent;      /* active highlight, underline, toggle ON, progress fill */
    u32 ink;         /* primary text */
    u32 sub;         /* secondary text / descriptions */
    u32 ground;      /* film-picker translucent scrim & menu card surface */
    u32 border;      /* subtle divider / track colour */
    u32 header;      /* studio menu top/bottom bar fill */
    u8  is_light;    /* 1 = daylight pastel theme (dark ink, zero black text halo) */
    u8  style;       /* BAG_* */
    const bag_sprite *tile;
    const bag_sprite *trim;
    const bag_sprite *charm;
} gate_skin;

static const gate_skin GATE_SKINS[BAG_N] = {
    /* 0: 经典青柠 */ { 0xD7FF3Eu, 0xF3F4EFu, 0xBABEB6u, 0x000000u, 0x4A4E46u, 0x000000u, 0, BAG_CLASSIC, 0, 0, 0 },
    /* 1: 皮口袋   */ { 0xE6C268u, 0xFFF3DCu, 0xD8BEA0u, 0x462616u, 0xB89060u, 0x351B0Eu, 0, BAG_LEATHER, &TILE_LEATHER, &TRIM_LEATHER, &CHARM_STUD },
    /* 2: 摄影包   */ { 0xE8641Bu, 0xF2F3F1u, 0xA8AEB6u, 0x1D2024u, 0x565C64u, 0x141619u, 0, BAG_NYLON,   &TILE_NYLON,   &TRIM_NYLON,   &CHARM_PULL },
    /* 3: 点阵     */ { 0xFFB35Cu, 0xECEEF6u, 0x9CA2B8u, 0x07080Du, 0x3A3D4Eu, 0x05060Au, 0, BAG_DOT,     0,             0,             0 },
    /* 4: 首饰盒   */ { 0xA84458u, 0x421D26u, 0x7A4B54u, 0xFAF2EAu, 0xC89E68u, 0xF4E7DDu, 1, BAG_SATIN,   &TILE_SATIN,   &TRIM_SATIN,   &CHARM_PEARL },
    /* 5: 草编篮   */ { 0x2A5B8Cu, 0x1E3C5Au, 0x506B82u, 0xF7F0DFu, 0x5A84AEu, 0xEFE5CAu, 1, BAG_STRAW,   &TILE_STRAW,   &TRIM_STRAW,   &CHARM_DAISY },
    /* 6: 小蛋糕   */ { 0xC82438u, 0x442118u, 0x7A5446u, 0xFFF9EEu, 0xC69288u, 0xF8E4E0u, 1, BAG_CAKE,    &TILE_CAKE,    &TRIM_CAKE,    &CHARM_CHERRY },
};

static u32 g_ink = 0xF3F4EFu, g_accent = 0xD7FF3Eu, g_sub = 0xBABEB6u, g_ground = 0u, g_border = 0x4A4E46u, g_header = 0u;
static u8 g_light = 0, g_style = 0;
static const gate_skin *g_cur_skin = &GATE_SKINS[0];

static void skin_sync(void)
{
    int t = cfg.theme; if (t < 0 || t >= BAG_N) t = 0;
    const gate_skin *s = &GATE_SKINS[t];
    g_cur_skin = s;
    g_ink = s->ink; g_accent = s->accent; g_sub = s->sub;
    g_ground = s->ground; g_border = s->border; g_header = s->header;
    g_light = s->is_light; g_style = s->style;
}

static __attribute__((always_inline)) inline u32 bag_565(u16 x)
{
    u32 r = (u32)(x >> 11), g = (u32)((x >> 5) & 63), b = (u32)(x & 31);
    return ((r << 3) | (r >> 2)) << 16 | ((g << 2) | (g >> 4)) << 8 | ((b << 3) | (b >> 2));
}

/* Fill rect [x0..x0+w, y0..y0+h) with tiled 32x32 pixel-art material (skips optional cutout rectangle).
 * Uses scratch buffer for a 1024-word decoded tile -> ~2 cycles per pixel! */
static FAST void bag_tile_rect(const bag_sprite *sp, int x0, int y0, int w, int h, int cut_x0, int cut_y0, int cut_x1, int cut_y1)
{
    if (!sp || sp->w != 32 || sp->h != 32) return;
    u32 slen; u32 *tile = (u32 *)p_scratch(&slen);
    u32 pal[16];
    for (int k = 0; k < 16; k++) pal[k] = (bag_565(sp->pal[k]) << 8) | 0xFFu;
    for (int i = 0; i < 512; i++) {
        u8 b = sp->pix[i];
        tile[2 * i] = pal[b & 15];
        tile[2 * i + 1] = pal[b >> 4];
    }
    int x1 = x0 + w, y1 = y0 + h;
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 > GW) x1 = GW;
    if (y1 > GH) y1 = GH;
    if (g_half_y) {
        int py0 = y0 >> 1, py1 = (y1 - 1) >> 1, cy0 = cut_y0 >> 1, cy1 = (cut_y1 - 1) >> 1;
        for (int py = py0; py <= py1; py++) {
            const u32 *tr = tile + (((py << 1) & 31) << 5);
            u32 *d = osd + py * GSTRIDE;
            if (py >= cy0 && py <= cy1 && cut_x1 > cut_x0) {
                for (int x = x0; x < cut_x0; x++) d[x] = tr[x & 31];
                for (int x = cut_x0; x < cut_x1; x++) d[x] = 0u;
                for (int x = cut_x1; x < x1; x++) d[x] = tr[x & 31];
            } else {
                for (int x = x0; x < x1; x++) d[x] = tr[x & 31];
            }
        }
        p_osd_clean(osd + py0 * GSTRIDE + x0, x1 - x0, py1 - py0 + 1);
        return;
    }
    for (int y = y0; y < y1; y++) {
        const u32 *tr = tile + ((y & 31) << 5);
        u32 *d = osd + y * GSTRIDE;
        if (y >= cut_y0 && y < cut_y1 && cut_x1 > cut_x0) {
            for (int x = x0; x < cut_x0; x++) d[x] = tr[x & 31];
            for (int x = cut_x0; x < cut_x1; x++) d[x] = 0u;
            for (int x = cut_x1; x < x1; x++) d[x] = tr[x & 31];
        } else {
            for (int x = x0; x < x1; x++) d[x] = tr[x & 31];
        }
    }
    p_osd_clean(osd + y0 * GSTRIDE + x0, x1 - x0, y1 - y0);
}

/* Stamp a repeating horizontal decorative trim sprite across [x0..x0+w) at top y0. */
static void bag_trim_h(const bag_sprite *sp, int x0, int y0, int w)
{
    if (!sp) return;
    u32 pal[16];
    for (int k = 0; k < 16; k++) pal[k] = (bag_565(sp->pal[k]) << 8) | 0xFFu;
    int sw = sp->w, sh = sp->h, tr = sp->transp;
    if (g_half_y) {
        int py0 = y0 >> 1, py1 = (y0 + sh - 1) >> 1;
        for (int py = py0; py <= py1; py++) {
            int j = (py << 1) - y0; if (j < 0) j = 0; if (j >= sh) j = sh - 1;
            u32 *d = osd + py * GSTRIDE + x0;
            const u8 *row = sp->pix + (j * sw) / 2;
            for (int i = 0; i < w; i++) {
                int sx = i % sw; u8 b = row[sx >> 1]; int ci = (sx & 1) ? (b >> 4) : (b & 15);
                if (tr && !ci) continue;
                d[i] = pal[ci];
            }
        }
        p_osd_clean(osd + py0 * GSTRIDE + x0, w, py1 - py0 + 1);
        return;
    }
    for (int j = 0; j < sh; j++) {
        int y = y0 + j; if (y < 0 || y >= GH) continue;
        u32 *d = osd + y * GSTRIDE + x0;
        const u8 *row = sp->pix + (j * sw) / 2;
        for (int i = 0; i < w; i++) {
            int sx = i % sw;
            u8 b = row[sx >> 1];
            int ci = (sx & 1) ? (b >> 4) : (b & 15);
            if (tr && !ci) continue;
            d[i] = pal[ci];
        }
    }
    p_osd_clean(osd + y0 * GSTRIDE + x0, w, sh);
}

/* Stamp a transparent pixel-art charm sprite centered at (cx, cy). */
static void bag_charm_sprite(const bag_sprite *sp, int cx, int cy)
{
    if (!sp) return;
    u32 pal[16];
    for (int k = 0; k < 16; k++) pal[k] = (bag_565(sp->pal[k]) << 8) | 0xFFu;
    int sw = sp->w, sh = sp->h, x0 = cx - sw / 2, y0 = cy - sh / 2;
    if (g_half_y) {
        int py0 = (y0 < 0 ? 0 : y0) >> 1, py1 = (y0 + sh - 1 >= GH ? GH - 1 : y0 + sh - 1) >> 1;
        for (int py = py0; py <= py1; py++) {
            int j = (py << 1) - y0; if (j < 0) j = 0; if (j >= sh) j = sh - 1;
            u32 *d = osd + py * GSTRIDE;
            for (int i = 0; i < sw; i++) {
                int x = x0 + i; if (x < 0 || x >= GW) continue;
                int idx = j * sw + i; u8 b = sp->pix[idx >> 1]; int ci = (idx & 1) ? (b >> 4) : (b & 15);
                if (ci) d[x] = pal[ci];
            }
        }
        int rx0 = x0 < 0 ? 0 : x0, rx1 = x0 + sw > GW ? GW : x0 + sw;
        if (rx1 > rx0 && py1 >= py0) p_osd_clean(osd + py0 * GSTRIDE + rx0, rx1 - rx0, py1 - py0 + 1);
        return;
    }
    for (int j = 0; j < sh; j++) {
        int y = y0 + j; if (y < 0 || y >= GH) continue;
        u32 *d = osd + y * GSTRIDE;
        for (int i = 0; i < sw; i++) {
            int x = x0 + i; if (x < 0 || x >= GW) continue;
            int idx = j * sw + i;
            u8 b = sp->pix[idx >> 1];
            int ci = (idx & 1) ? (b >> 4) : (b & 15);
            if (ci) d[x] = pal[ci];
        }
    }
    int rx0 = x0 < 0 ? 0 : x0, ry0 = y0 < 0 ? 0 : y0;
    int rx1 = x0 + sw > GW ? GW : x0 + sw, ry1 = y0 + sh > GH ? GH : y0 + sh;
    if (rx1 > rx0 && ry1 > ry0) p_osd_clean(osd + ry0 * GSTRIDE + rx0, rx1 - rx0, ry1 - ry0);
}

/* Dot-Matrix theme: 3x3 glowing pixel-cell "Here" sign (exact homage to BenchBag.kt cells()). */
static void bag_charm_cells(int cx, int cy)
{
    static const u8 A[3][3] = { { 70, 165, 70 }, { 165, 255, 165 }, { 70, 165, 70 } };
    for (int dy = -1; dy <= 1; dy++) {
        for (int dx = -1; dx <= 1; dx++) {
            int x = cx + dx * 5 - 1, y = cy + dy * 5 - 1;
            if (x < 0 || y < 0 || x + 3 >= GW || y + 3 >= GH) continue;
            u32 col = (dx == 0 && dy == 0) ? 0xFFF2D6u : 0xFFB35Cu;
            u32 a = A[dy + 1][dx + 1];
            for (int j = 0; j < 3; j++) {
                int ly = y + j;
                u32 *p = osd + (g_half_y ? (ly >> 1) : ly) * GSTRIDE + x;
                u32 px = over(col, a, at_x(x, shade[ly]));
                p[0] = p[1] = p[2] = px;
            }
        }
    }
    if (g_half_y) p_osd_clean(osd + ((cy - 7) >> 1) * GSTRIDE + (cx - 7), 15, 8);
    else p_osd_clean(osd + (cy - 7) * GSTRIDE + (cx - 7), 15, 15);
}

/* Draw active theme's signature "Here" charm centered at (cx, cy). Returns 1 if drawn, 0 for Classic bar. */
static int bag_draw_here(int cx, int cy)
{
    if (g_style == BAG_CLASSIC) return 0;
    if (g_style == BAG_DOT) { bag_charm_cells(cx, cy); return 1; }
    if (g_cur_skin->charm) { bag_charm_sprite(g_cur_skin->charm, cx, cy); return 1; }
    return 0;
}

/* Dot-Matrix theme: Bayer-ordered glowing warm-gold pixel light field around the 3:2 live cutout (LightField.kt!). */
static void bag_dot_backdrop(int cut_x0, int cut_y0, int cut_x1, int cut_y1)
{
    static const u8 B4[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
    static const u32 WARM[5] = { 0xFFF1DAu, 0xFFD39Au, 0xFFA552u, 0xE4662Cu, 0x8A3218u };
    int cx = (cut_x0 + cut_x1) / 2, cy = (cut_y0 + cut_y1) / 2;
    /* 6px stepped pixel grid: crisp luminous square dots radiating from live cutout + subtle ambient starfield */
    for (int gy = 0; gy < GH; gy += 6) {
        int b_row = ((gy / 6) & 3) << 2;
        for (int gx = 0; gx < GW; gx += 6) {
            if (gx >= cut_x0 - 2 && gx < cut_x1 + 2 && gy >= cut_y0 - 2 && gy < cut_y1 + 2) continue;
            /* Distance outside the live-view rectangle */
            int dx = gx < cut_x0 ? cut_x0 - gx : gx > cut_x1 ? gx - cut_x1 : 0;
            int dy = gy < cut_y0 ? cut_y0 - gy : gy > cut_y1 ? gy - cut_y1 : 0;
            int d = dx + dy;
            /* Subtle wave glow in bottom bar too */
            int d_bot = gy > 550 ? (GH - gy) : 999;
            int score = d < 180 ? (180 - d) * 16 / 180 : 0;
            if (d_bot < 80) { int s2 = (80 - d_bot) * 9 / 80; if (s2 > score) score = s2; }
            if (score <= (int)B4[b_row | ((gx / 6) & 3)]) continue;
            int ci = d / 36; if (ci > 4) ci = 4;
            u32 col = WARM[ci];
            u32 px = (col << 8) | 0xFFu;
            int sz = d < 54 ? 3 : 2;
            for (int j = 0; j < sz && gy + j < GH; j++) {
                int ly = gy + j;
                u32 *p = osd + (g_half_y ? (ly >> 1) : ly) * GSTRIDE + gx;
                for (int i = 0; i < sz && gx + i < GW; i++) p[i] = px;
            }
        }
    }
    (void)cx; (void)cy;
    p_osd_clean(osd, GW, g_half_y ? (GH >> 1) : GH);
}

/* Draw a theme-authentic crafted border around rectangle (x, y, w, h) (stitches, pearls, cells, sugar dragees, brass!). */
static void bag_frame_rect(int x, int y, int w, int h)
{
    u32 bd = g_border, ac = g_accent;
    /* Crisp outer 1px hairline */
    bar(x, y, w, 1, bd, 210);
    bar(x, y + h - 1, w, 1, bd, 210);
    bar(x, y, 1, h, bd, 210);
    bar(x + w - 1, y, 1, h, bd, 210);

    if (g_style == BAG_LEATHER || g_style == BAG_STRAW) {
        /* Hand-stitched dashed thread seam inset 4px inside the card (cream thread on leather, indigo thread on linen!) */
        u32 th = g_style == BAG_LEATHER ? 0xEFE2C6u : 0x34628Cu;
        for (int ix = x + 6; ix < x + w - 10; ix += 10) {
            bar(ix, y + 4, 5, 2, th, 215);
            bar(ix, y + h - 6, 5, 2, th, 215);
        }
        for (int iy = y + 6; iy < y + h - 10; iy += 10) {
            bar(x + 4, iy, 2, 5, th, 215);
            bar(x + w - 6, iy, 2, 5, th, 215);
        }
    } else if (g_style == BAG_SATIN) {
        /* Fine gold double trim + tiny luminous ivory pearl beads at corners */
        bar(x + 3, y + 3, w - 6, 1, 0xDFBD78u, 220);
        bar(x + 3, y + h - 4, w - 6, 1, 0xDFBD78u, 220);
        bar(x + 3, y + 3, 1, h - 6, 0xDFBD78u, 220);
        bar(x + w - 4, y + 3, 1, h - 6, 0xDFBD78u, 220);
        bar(x + 2, y + 2, 4, 4, 0xFFFDF8u, 255); bar(x + w - 6, y + 2, 4, 4, 0xFFFDF8u, 255);
        bar(x + 2, y + h - 6, 4, 4, 0xFFFDF8u, 255); bar(x + w - 6, y + h - 6, 4, 4, 0xFFFDF8u, 255);
    } else if (g_style == BAG_CAKE) {
        /* Pastel strawberry-pink & pistachio-mint sugar dragees inset 4px (BenchBag.kt dragees()) */
        for (int ix = x + 6, k = 0; ix < x + w - 6; ix += 8, k++) {
            u32 dc = (k & 1) ? 0x92C07Au : 0xE68094u;
            bar(ix, y + 4, 3, 3, dc, 235);
            bar(ix, y + h - 7, 3, 3, dc, 235);
        }
        for (int iy = y + 10, k = 0; iy < y + h - 10; iy += 8, k++) {
            u32 dc = (k & 1) ? 0xE68094u : 0x92C07Au;
            bar(x + 4, iy, 3, 3, dc, 235);
            bar(x + w - 7, iy, 3, 3, dc, 235);
        }
    } else if (g_style == BAG_DOT) {
        /* Stepped pixel-cell frame (exact homage to BenchBag.kt cellFrame()) */
        for (int ix = x; ix < x + w - 3; ix += 6) {
            int near = (ix - x < 30) || (x + w - ix < 30);
            if (near || ((ix / 6) % 3 == 0)) {
                bar(ix, y, 4, 4, ac, near ? 255 : 95);
                bar(ix, y + h - 4, 4, 4, ac, near ? 255 : 95);
            }
        }
        for (int iy = y + 6; iy < y + h - 6; iy += 6) {
            int near = (iy - y < 30) || (y + h - iy < 30);
            if (near || ((iy / 6) % 3 == 0)) {
                bar(x, iy, 4, 4, ac, near ? 255 : 95);
                bar(x + w - 4, iy, 4, 4, ac, near ? 255 : 95);
            }
        }
    }
}
