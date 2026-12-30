/* Drawing for the Gate panel: straight onto the LCD layer in its own 960 x 640 pixels, one small rectangle at a time.
 * Only what changed is drawn. Everything stands on a soft shade that is known for every pixel (one value for the row, one
 * for the column), so a rectangle can be redrawn alone without reading the screen back.
 *
 * Letters are outlines (gate_font.inc), filled with exact area coverage: every size is sharp. A line of text is built
 * as a coverage plane in the band buffer, then laid over the shade together with its own soft shadow. */
#include "gate_font.inc"

#define GW 960
#define GH 640
#define GSTRIDE gstride
#define COV_MAX 52736                                /* bytes of the band buffer for the plane; the rest is for one letter */
static int gstride;                                 /* words from row to row: the layer, or the line for the live view */
static int g_half_y;                                /* 1 = half-height EVF (1024x384): logical 640 rows mapped 2:1 to 320 */
static u32 ink, spent;                              /* the colour of the letters; pixels laid down in this round */
enum { FACE_TEXT, FACE_LABEL };

void p_osd_clean(const u32 *p, int w, int h);        /* plat: write w x h pixels of the LCD layer back to memory */
int g_cam_text(const char *s, int px, u8 *plane, int w, int h, int x, int y);   /* bitmap.inc: the camera's own font */

static u32 *osd;
static u8 shade[GH], side[GW]; static int side_end;
static u8 *cov; static int cov_w, cov_h;
static short *acc; static int acc_w;

#define FAST __attribute__((optimize("O2")))
static __attribute__((always_inline)) inline u32 mul255(u32 a, u32 b) { return (a * b * 257u + 32768u) >> 16; }
static FAST void bar(int x, int y, int w, int h, u32 c, u32 a);
static __attribute__((always_inline)) inline u32 over(u32 c, u32 a, u32 s);
static __attribute__((always_inline)) inline u32 at_x(int x, u32 s);
#include "gate_bag.inc"
#define INK    g_ink
#define LIME   g_accent
#define SUB    g_sub
#define GROUND g_ground
#define BORDER g_border
/* colour c at alpha a over themed darkroom ground g at alpha s, as the LCD layer stores it: RRGGBBAA, premultiplied */
static __attribute__((always_inline)) inline u32 over_g(u32 c, u32 a, u32 s, u32 g)
{
    if (!g) return mul255(c >> 16 & 255, a) << 24 | mul255(c >> 8 & 255, a) << 16 | mul255(c & 255, a) << 8 | (a + mul255(s, 255 - a));
    u32 ia = 255u - a, sa = mul255(s, ia);
    u32 r = mul255(c >> 16 & 255, a) + mul255(g >> 16 & 255, sa);
    u32 gr = mul255(c >> 8 & 255, a) + mul255(g >> 8 & 255, sa);
    u32 b = mul255(c & 255, a) + mul255(g & 255, sa);
    return (r > 255 ? 255 : r) << 24 | (gr > 255 ? 255 : gr) << 16 | (b > 255 ? 255 : b) << 8 | (a + sa);
}
static __attribute__((always_inline)) inline u32 over(u32 c, u32 a, u32 s) { return over_g(c, a, s, g_ground); }
static __attribute__((always_inline)) inline u32 bg_osd_g(u32 s, u32 g)
{
    if (!g) return s;
    return mul255(g >> 16 & 255, s) << 24 | mul255(g >> 8 & 255, s) << 16 | mul255(g & 255, s) << 8 | s;
}
static __attribute__((always_inline)) inline u32 bg_osd(u32 s) { return bg_osd_g(s, g_ground); }
static __attribute__((always_inline)) inline u32 at_x(int x, u32 s) { return x < side_end ? side[x] + mul255(s, 255u - side[x]) : s; }
static void ramp(u8 *to, const short *at, const u8 *a, int n)      /* n points; before the first and after the last it stays as it is */
{
    for (int i = 0; i < n - 1; i++) for (int k = at[i]; k < at[i + 1]; k++) to[k] = (u8)(a[i] + (a[i + 1] - a[i]) * (k - at[i]) / (at[i + 1] - at[i]));
}
static void shade_init(int list)                     /* light, feather-smooth scrim: screen center stays completely clear (alpha=0) */
{
    static const short Y[]  = { 0, 376, 420, 476, 544, 596, 640 };          static const u8 A[]    = { 0, 0, 26, 72, 104, 122, 134 };
    static const u8 A_L[]   = { 0, 0, 44, 114, 162, 184, 198 };
    static const short LY[] = { 0, 22, 42, 60, 74, 542, 564, 592, 640 };    static const u8 LA[]   = { 94, 82, 56, 22, 0, 0, 32, 86, 122 };
    static const u8 LA_L[]  = { 172, 152, 104, 40, 0, 0, 52, 146, 190 };    /* crisp silk/linen/cream glass for pastel daylight themes */
    static const short LX[] = { 0, 80, 160, 232, 296, 348, 388 };           static const u8 LB[]   = { 86, 80, 68, 50, 28, 10, 0 };
    static const u8 LB_L[]  = { 156, 146, 124, 90, 50, 18, 0 };
    ramp(shade, list ? LY : Y, list ? (g_light ? LA_L : LA) : (g_light ? A_L : A), list ? 9 : 7);
    ramp(side, LX, g_light ? LB_L : LB, 7); side_end = list ? LX[6] : 0;
}
static FAST void bar(int x, int y, int w, int h, u32 c, u32 a)
{
    if (x < 0) { w += x; x = 0; }
    if (x + w > GW) w = GW - x;
    if (w <= 0 || h <= 0) return;
    u32 g = g_ground;
    if (__builtin_expect(g_half_y, 0)) {
        int py0 = y >> 1, py1 = (y + h - 1) >> 1;
        for (int py = py0; py <= py1; py++) {
            int j = py << 1; if (j < y) j = y; if (j >= GH) j = GH - 1;
            u32 *p = osd + py * GSTRIDE + x, s = shade[j], v = 0, was = 256; int i = 0;
            if (side_end && x < side_end) {
                int se = w < side_end - x ? w : side_end - x;
                if (!a) {
                    if (!g && !s) for (; i < se; i++) p[i] = side[x + i];
                    else for (; i < se; i++) p[i] = bg_osd_g(at_x(x + i, s), g);
                } else {
                    for (; i < se; i++) { u32 k = side[x + i]; if (k != was) { v = over_g(c, a, at_x(x + i, s), g); was = k; } p[i] = v; }
                }
            }
            v = a ? over_g(c, a, s, g) : bg_osd_g(s, g);
            while (i + 8 <= w) { p[i] = p[i+1] = p[i+2] = p[i+3] = p[i+4] = p[i+5] = p[i+6] = p[i+7] = v; i += 8; }
            while (i < w) p[i++] = v;
        }
        p_osd_clean(osd + py0 * GSTRIDE + x, w, py1 - py0 + 1);
        return;
    }
    for (int j = y; j < y + h; j++) {
        u32 *p = osd + j * GSTRIDE + x, s = shade[j], v = 0, was = 256; int i = 0;
        if (side_end && x < side_end) {
            int se = w < side_end - x ? w : side_end - x;
            if (!a) {
                if (!g && !s) for (; i < se; i++) p[i] = side[x + i];
                else for (; i < se; i++) p[i] = bg_osd_g(at_x(x + i, s), g);
            } else {
                for (; i < se; i++) { u32 k = side[x + i]; if (k != was) { v = over_g(c, a, at_x(x + i, s), g); was = k; } p[i] = v; }
            }
        }
        v = a ? over_g(c, a, s, g) : bg_osd_g(s, g);
        while (i + 8 <= w) { p[i] = p[i+1] = p[i+2] = p[i+3] = p[i+4] = p[i+5] = p[i+6] = p[i+7] = v; i += 8; }
        while (i < w) p[i++] = v;
    }
    p_osd_clean(osd + y * GSTRIDE + x, w, h);
}
static void wipe(int x, int y, int w, int h) { bar(x, y, w, h, 0, 0); }

/* ---- one letter ---- */
static FAST void seg(int x0, int y0, int x1, int y1)      /* an edge, 1/256 px: how much of every cell lies to its right */
{
    if (y0 == y1) return;
    int dir = 1; if (y0 > y1) { int t = x0; x0 = x1; x1 = t; t = y0; y0 = y1; y1 = t; dir = -1; }
    for (int r = y0 >> 8, y = y0, x = x0; y < y1; r++) {
        int ye = (r + 1) << 8; if (ye > y1) ye = y1;
        int xe = ye == y1 ? x1 : x0 + (x1 - x0) * (ye - y0) / (y1 - y0), a = x < xe ? x : xe, b = x < xe ? xe : x, left = (ye - y) * dir, all = left, w = b - a;
        short *q = acc + r * acc_w;
        for (int c = a >> 8, p = a;; c++) {
            int e = (c + 1) << 8, last = e >= b; if (last) e = b;
            int d = last ? left : all * (e - p) / w, part = d * (((p + e) >> 1) - (c << 8)) / 16;
            left -= d; q[c] += (short)(d * 16 - part); q[c + 1] += (short)part; p = e;
            if (last) break;
        }
        y = ye; x = xe;
    }
}
static void curve(int x0, int y0, int x1, int y1, int x2, int y2)
{
    int n = 1 + g_isqrt((u32)(ABS(x0 - 2 * x1 + x2) + ABS(y0 - 2 * y1 + y2)) / 90), px = x0, py = y0;
    for (int i = 1; i <= n; i++) {
        int k = n - i, x = i == n ? x2 : (k * k * x0 + 2 * k * i * x1 + i * i * x2) / (n * n), y = i == n ? y2 : (k * k * y0 + 2 * k * i * y1 + i * i * y2) / (n * n);
        seg(px, py, x, y); px = x; py = y;
    }
}
static const gf_glyph *glyph_of(int face, unsigned cp)
{
    const gf_glyph *t = face ? GF_LABEL : GF_TEXT; int lo = 0, hi = (int)(face ? sizeof GF_LABEL : sizeof GF_TEXT) / (int)sizeof *t;
    while (lo < hi) { int m = (lo + hi) >> 1; if (t[m].cp == cp) return t + m; if (t[m].cp < cp) lo = m + 1; else hi = m; }
    return 0;
}
static void letter(int face, const gf_glyph *g, int px, int x8, int base)      /* x8: 1/256 px, base: row of the baseline */
{
    const u8 *d = (face ? GF_LABEL_pts : GF_TEXT_pts) + 3 * g->off; int n = g->n, k = px * 256;
    if (!n) return;
    int x0 = 1 << 30, y0 = x0, x1 = -x0, y1 = -x0;
#define PT(i, X, Y, F) int F = d[3 * (i)] | d[3 * (i) + 1] << 8 | d[3 * (i) + 2] << 16, X = ((F >> 13) - 64) * k / 1000 + x8, Y = base * 256 - ((F >> 2 & 2047) - 256) * k / 1000
    for (int i = 0; i < n; i++) { PT(i, x, y, f); (void)f; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    int cx = x0 >> 8, cy = y0 >> 8, w = (x1 >> 8) - cx + 3, h = (y1 >> 8) - cy + 1;
    if (w * h > 8180) return;
    acc_w = w; for (int i = 0; i < w * h; i++) acc[i] = 0;
    int ox = cx * 256, oy = cy * 256, sx = 0, sy = 0, px_ = 0, py_ = 0, qx = 0, qy = 0, ctrl = 0, fresh = 1;
    for (int i = 0; i < n; i++) {
        PT(i, x, y, f); x -= ox; y -= oy;
        if (fresh) { sx = px_ = x; sy = py_ = y; fresh = ctrl = 0; }
        else if (f & 2) { if (ctrl) curve(px_, py_, qx, qy, x, y); else seg(px_, py_, x, y); px_ = x; py_ = y; ctrl = 0; }
        else { if (ctrl) { int mx = (qx + x) / 2, my = (qy + y) / 2; curve(px_, py_, qx, qy, mx, my); px_ = mx; py_ = my; } qx = x; qy = y; ctrl = 1; }
        if (f & 1) { if (ctrl) curve(px_, py_, qx, qy, sx, sy); else seg(px_, py_, sx, sy); fresh = 1; }
    }
#undef PT
    for (int j = 0; j < h; j++) {
        if (cy + j < 0 || cy + j >= cov_h) continue;
        const short *q = acc + j * w; u8 *o = cov + (cy + j) * cov_w + cx; int sum = 0;
        for (int i = 0; i < w; i++) {
            sum += q[i]; int v = (sum < 0 ? -sum : sum) >> 4;
            if (v && cx + i >= 0 && cx + i < cov_w) { v += o[i]; o[i] = (u8)(v > 255 ? 255 : v); }
        }
    }
}

/* ---- a line of text ---- */
static unsigned next_char(const char **s)
{
    const u8 *p = (const u8 *)*s; unsigned c = *p++; int n = c >= 0xf0 ? 3 : c >= 0xe0 ? 2 : c >= 0xc0 ? 1 : 0;
    if (n) c &= 0x3fu >> n;
    while (n-- && (*p & 0xc0) == 0x80) c = c << 6 | (*p++ & 63);
    *s = (const char *)p; return c;
}
static int ours(const char *s, int face) { while (*s) { unsigned c = next_char(&s); if (c != ' ' && c != 0x3000 && !glyph_of(face, c)) return 0; } return 1; }
static int text_w(const char *s, int px, int face)
{
    if (!ours(s, face)) return g_cam_text(s, px, 0, 0, 0, 0, 0);
    int w = 0;
    while (*s) { unsigned c = next_char(&s); w += c == ' ' ? 250 : c == 0x3000 ? 1000 : glyph_of(face, c)->adv; }
    return (w * px + 999) / 1000;
}
static int text_fit(const char *s, int px, int least, int room, int face) { while (px > least && text_w(s, px, face) > room) px -= 2; return px; }
static void text_begin(int w, int h)                 /* an empty plane */
{
    u32 n; cov = (u8 *)p_scratch(&n); acc = (short *)(cov + COV_MAX); cov_w = (w + 3) & ~3; cov_h = h;
    u32 *p = (u32 *)cov; for (int i = cov_w * h / 4; i > 0; i--) *p++ = 0;
}
static void text_add(const char *s, int px, int face, int x, int base)
{
    if (!ours(s, face)) { g_cam_text(s, px, cov, cov_w, cov_h, x, base); return; }
    int at = x * 256;
    while (*s) {
        unsigned c = next_char(&s); const gf_glyph *g = c == ' ' || c == 0x3000 ? 0 : glyph_of(face, c);
        if (g) letter(face, g, px, at, base);
        at += (g ? g->adv : c == ' ' ? 250 : 1000) * px * 256 / 1000;
    }
}
static u32 halo = 118;                               /* full shadow = 0.55 */
static FAST void text_put(int x, int y, u32 al)           /* the plane over the shade, with a soft shadow around the letters */
{
    enum { R = 4 }; u16 *col = (u16 *)acc; int w = cov_w, h = cov_h; u32 k = al * halo, c1 = ink, g = g_ground;
    if (x + w > GW) x = GW - w;
    int slope = x < side_end && side[x] != (x + w - 1 < side_end ? side[x + w - 1] : 0);
    spent += (u32)(w * h);
    if (__builtin_expect(g_half_y, 0)) {
        int py0 = y >> 1, py1 = (y + h - 1) >> 1;
        if (!halo) {
            for (int py = py0; py <= py1; py++) {
                int j0 = (py << 1) - y, j1 = j0 + 1;
                if (j0 < 0) j0 = 0;
                if (j1 >= h) j1 = h - 1;
                const u8 *c0 = cov + j0 * w, *c_1 = cov + j1 * w;
                int sy = y + j0; if (sy >= GH) sy = GH - 1;
                u32 *d = osd + py * GSTRIDE + x, row = shade[sy];
                if (slope) {
                    for (int i = 0; i < w; i++) { u32 s = at_x(x + i, row), cv = ((u32)c0[i] + (u32)c_1[i]) >> 1; d[i] = cv ? over_g(c1, mul255(cv, al), s, g) : bg_osd_g(s, g); }
                } else {
                    u32 s = at_x(x, row), flat = bg_osd_g(s, g);
                    for (int i = 0; i < w; i++) { u32 cv = ((u32)c0[i] + (u32)c_1[i]) >> 1; d[i] = cv ? over_g(c1, mul255(cv, al), s, g) : flat; }
                }
            }
            p_osd_clean(osd + py0 * GSTRIDE + x, w, py1 - py0 + 1); return;
        }
        for (int i = 0; i < w; i++) col[i] = 0;
        for (int j = 0; j < R && j < h; j++) for (int i = 0; i < w; i++) col[i] = (u16)(col[i] + cov[j * w + i]);
        for (int j = 0; j < h; j++) {
            const u8 *c = cov + j * w, *in = j + R < h ? c + R * w : 0, *out = j > R ? c - (R + 1) * w : 0;
            if (in) for (int i = 0; i < w; i++) col[i] = (u16)(col[i] + in[i]);
            if (out) for (int i = 0; i < w; i++) col[i] = (u16)(col[i] - out[i]);
            if (((y + j) & 1) && j + 1 < h) continue;
            int py = (y + j) >> 1;
            const u8 *cp = (j > 0 && ((y + j) & 1)) ? c - w : (j + 1 < h ? c + w : c);
            u32 *d = osd + py * GSTRIDE + x, row = shade[y + j], s = at_x(x, row), run = 0;
            for (int i = 0; i < R; i++) run += col[i];
            for (int i = 0; i < w; i++) {
                if (i + R < w) run += col[i + R];
                if (i > R) run -= col[i - R - 1];
                u32 b = (run * k) >> 22;
                if (slope) s = at_x(x + i, row);
                u32 a = ((u32)c[i] + (u32)cp[i]) >> 1; b += mul255(s, 255 - b);
                d[i] = a ? over_g(c1, mul255(a, al), b, g) : (g ? bg_osd_g(b, g) : b);
            }
        }
        p_osd_clean(osd + py0 * GSTRIDE + x, w, py1 - py0 + 1); return;
    }
    if (!halo) {                                     /* on the dark ground of the menu: no shadow needed */
        for (int j = 0; j < h; j++) {
            const u8 *c = cov + j * w; u32 *d = osd + (y + j) * GSTRIDE + x, row = shade[y + j];
            if (slope) {
                for (int i = 0; i < w; i++) { u32 s = at_x(x + i, row); d[i] = c[i] ? over_g(c1, mul255(c[i], al), s, g) : bg_osd_g(s, g); }
            } else {
                u32 s = at_x(x, row), flat = bg_osd_g(s, g);
                if (!g) for (int i = 0; i < w; i++) d[i] = c[i] ? over_g(c1, mul255(c[i], al), s, 0u) : flat;
                else    for (int i = 0; i < w; i++) d[i] = c[i] ? over_g(c1, mul255(c[i], al), s, g)  : flat;
            }
        }
        p_osd_clean(osd + y * GSTRIDE + x, w, h); return;
    }
    for (int i = 0; i < w; i++) col[i] = 0;
    for (int j = 0; j < R && j < h; j++) for (int i = 0; i < w; i++) col[i] = (u16)(col[i] + cov[j * w + i]);
    for (int j = 0; j < h; j++) {
        const u8 *c = cov + j * w, *in = j + R < h ? c + R * w : 0, *out = j > R ? c - (R + 1) * w : 0;
        if (in) for (int i = 0; i < w; i++) col[i] = (u16)(col[i] + in[i]);
        if (out) for (int i = 0; i < w; i++) col[i] = (u16)(col[i] - out[i]);
        u32 *d = osd + (y + j) * GSTRIDE + x, row = shade[y + j], s = at_x(x, row), run = 0;
        for (int i = 0; i < R; i++) run += col[i];
        if (!g) {
            for (int i = 0; i < w; i++) {
                if (i + R < w) run += col[i + R];
                if (i > R) run -= col[i - R - 1];
                u32 b = (run * k) >> 22;
                if (slope) s = at_x(x + i, row);
                u32 a = c[i]; b += mul255(s, 255 - b);
                d[i] = a ? over_g(c1, mul255(a, al), b, 0u) : b;
            }
        } else {
            for (int i = 0; i < w; i++) {
                if (i + R < w) run += col[i + R];
                if (i > R) run -= col[i - R - 1];
                u32 b = (run * k) >> 22;
                if (slope) s = at_x(x + i, row);
                u32 a = c[i]; b += mul255(s, 255 - b);
                d[i] = a ? over_g(c1, mul255(a, al), b, g) : bg_osd_g(b, g);
            }
        }
    }
    p_osd_clean(osd + y * GSTRIDE + x, w, h);
}
