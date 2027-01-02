/* The stage: how Gate draws. Nothing is painted over something else. Every round the scene says which things stand where
 * (put_*: a text, a box, a line ...). What is new, gone or changed since the last round marks the cells it touches, and
 * only these cells are made again: from the ground up, in the band buffer, then copied to the layer once. So nothing
 * flickers, nothing old is left behind, and a page drawn piece by piece is the page drawn at once.
 *
 * Coordinates are those of the 960 x 640 display. The viewfinder is larger (gate.h: LAYER_W x LAYER_H, or half as many rows
 * of double height): there the same canvas stands in the middle and the view reaches VIEW_X, VIEW_Y further on every side.
 *
 * Letters and lines are made as a plane of coverage (0..255 a pixel) and then laid over what is there, with their seam
 * or the edge of light that makes them look pressed in. */
#include "gate_font.inc"
#define GW 960
#define GH 640
#define FAST __attribute__((optimize("O2")))
#define INLINE static __attribute__((always_inline)) inline

void p_osd_clean(const u32 *p, int w, int h);        /* plat: write w x h pixels of the LCD layer back to memory */
int g_cam_text(const char *s, int px, u8 *plane, int w, int h, int x, int y);   /* bitmap.inc: the camera's own font */

/* ---- pixels: RRGGBBAA, premultiplied, as the layer stores them ---- */
INLINE u32 dim(u32 c, u32 k) { return ((c & 0xff00ffu) * k >> 8 & 0xff00ffu) | ((c >> 8 & 0xff00ffu) * k & 0xff00ff00u); }      /* k: 0..256 */
INLINE u32 lay(u32 d, u32 s) { u32 a = s & 255; return !d || a == 255 ? s : !a ? d : s + dim(d, 256 - a); }          /* s over d: full stays full */
INLINE u32 solid(u32 rgb) { return rgb << 8 | 255; }
INLINE u32 glass(u32 rgb, u32 al) { return dim(solid(rgb), al + (al >> 7)); }
static u32 blend(u32 a, u32 b, int k) { return ((((a & 0xff00ffu) * (u32)(256 - k) + (b & 0xff00ffu) * (u32)k) >> 8) & 0xff00ffu) | ((((a >> 8 & 0xff00ffu) * (u32)(256 - k) + (b >> 8 & 0xff00ffu) * (u32)k)) & 0xff00ff00u); }

/* ---- the piece that is being made ---- */
enum { BAND_PX = 10240, COV_MAX = 14848, EDGE = 5 };    /* the band buffer: pixels, the plane of coverage with an edge all round, one letter */
static u32 *band; static int tx0, ty0, tx1, ty1, band_w;
static u8 *cov; static int cov_x, cov_y, cov_w, cov_h;   /* the plane and where it stands on the canvas */
static short *acc; static int acc_w;
static u32 spent;                                    /* about how many instructions this round has taken */

INLINE u32 *band_row(int y) { return band + (y - ty0) * band_w - tx0; }
static FAST void wash(int x0, int y0, int x1, int y1, u32 c)      /* a rectangle in one colour */
{
    if (x0 < tx0) x0 = tx0;
    if (y0 < ty0) y0 = ty0;
    if (x1 > tx1) x1 = tx1;
    if (y1 > ty1) y1 = ty1;
    if (x0 >= x1 || y0 >= y1 || !(c & 255)) return;
    spent += (u32)((x1 - x0) * (y1 - y0)) * ((c & 255) == 255 ? 2u : 9u);
    for (int y = y0; y < y1; y++) { u32 *d = band_row(y); if ((c & 255) == 255) for (int x = x0; x < x1; x++) d[x] = c; else for (int x = x0; x < x1; x++) d[x] = lay(d[x], c); }
}
/* the plane for a thing that reaches from x0,y0 to x1,y1; 0: it does not touch this piece */
static FAST int plane(int x0, int y0, int x1, int y1)
{
    if (x0 < tx0 - EDGE) x0 = tx0 - EDGE;
    if (y0 < ty0 - EDGE) y0 = ty0 - EDGE;
    if (x1 > tx1 + EDGE) x1 = tx1 + EDGE;
    if (y1 > ty1 + EDGE) y1 = ty1 + EDGE;
    if (x0 >= x1 || y0 >= y1) return 0;
    cov_x = x0; cov_y = y0; cov_w = (x1 - x0 + 3) & ~3; cov_h = y1 - y0;
    if (cov_w * cov_h > COV_MAX) cov_h = COV_MAX / cov_w;
    u32 *p = (u32 *)cov; for (int i = cov_w * cov_h / 4; i > 0; i--) *p++ = 0;
    spent += (u32)(cov_w * cov_h);
    return 1;
}
enum { BARE, SEAM, PRESSED };                        /* how a plane is laid down: as it is, with a dark seam round it, with an edge below it in another colour */
static FAST void stamp(u32 rgb, u32 al, int how, u32 under)      /* under: rgb in the upper, strength in the lower 8 bits */
{
    int x0 = cov_x > tx0 ? cov_x : tx0, x1 = cov_x + cov_w < tx1 ? cov_x + cov_w : tx1, y0 = cov_y > ty0 ? cov_y : ty0, y1 = cov_y + cov_h < ty1 ? cov_y + cov_h : ty1;
    u32 c = solid(rgb), k = al + (al >> 7);
    if (x0 >= x1 || y0 >= y1 || !al) return;
    spent += (u32)((x1 - x0) * (y1 - y0)) * (how == SEAM ? 20u : 10u);
    if (how != SEAM) {
        u32 uc = solid(under >> 8), uk = (under & 255) * k >> 8;
        for (int y = y0; y < y1; y++) {
            const u8 *q = cov + (y - cov_y) * cov_w - cov_x, *up = y > cov_y ? q - cov_w : q; u32 *d = band_row(y);
            if (how == BARE) { for (int x = x0; x < x1; x++) if (q[x]) d[x] = lay(d[x], dim(c, (q[x] + (q[x] >> 7)) * k >> 8)); continue; }
            for (int x = x0; x < x1; x++) { u32 a = q[x], b = up[x]; if (b) d[x] = lay(d[x], dim(uc, (b + (b >> 7)) * uk >> 8)); if (a) d[x] = lay(d[x], dim(c, (a + (a >> 7)) * k >> 8)); }
        }
        return;
    }
    enum { R = 4 }; u16 col[344]; int w = cov_w;      /* the seam: what stands within four pixels, strong beside a letter, gone beyond */
    for (int i = 0; i < w; i++) col[i] = 0;
    for (int j = y0 - R - cov_y; j < y0 + R - cov_y; j++) if (j >= 0 && j < cov_h) { const u8 *q = cov + j * w; for (int i = 0; i < w; i++) col[i] = (u16)(col[i] + q[i]); }
    for (int y = y0; y < y1; y++) {
        int j = y - cov_y; u32 *d = band_row(y), any = 0, run = 0; const u8 *q = cov + j * w;
        if (j + R < cov_h) { const u8 *in = q + R * w; for (int i = 0; i < w; i++) col[i] = (u16)(col[i] + in[i]); }
        if (j > R) { const u8 *out = q - (R + 1) * w; if (y > y0) for (int i = 0; i < w; i++) col[i] = (u16)(col[i] - out[i]); }
        for (int i = 0; i < w; i++) any |= col[i];
        if (!any) continue;
        int i0 = x0 - cov_x; for (int i = i0 - R; i < i0 + R; i++) if (i >= 0 && i < w) run += col[i];
        for (int i = i0, x = x0; x < x1; i++, x++) {
            if (i + R < w) run += col[i + R];
            if (i > R && x > x0) run -= col[i - R - 1];
            if (!run) continue;
            u32 b = run * 33 >> 10, a = q[i]; if (b > 184) b = 184;      /* 255 * 81 * .125 and more is full: .72 */
            b = b * k >> 8; u32 s = b; if (a) s = lay(s, dim(c, (a + (a >> 7)) * k >> 8));
            d[x] = lay(d[x], s);
        }
    }
}
/* the same plane made of points: every cell of n x n becomes one dot of n - 1, as bright as it was full */
static FAST void to_points(int n)
{
    int d = n - 1; spent += (u32)(cov_w * cov_h) * 3u;
    for (int y = cov_y; y < cov_y + cov_h; y += n) {
        int cy = y - ((y % n + n) % n); if (y == cov_y) y = cy;
        for (int cx = cov_x - ((cov_x % n + n) % n); cx < cov_x + cov_w; cx += n) {
            int sum = 0;
            for (int j = 0; j < n; j++) for (int i = 0; i < n; i++) { int u = cx + i - cov_x, v = cy + j - cov_y; if (u >= 0 && u < cov_w && v >= 0 && v < cov_h) { u8 *p = cov + v * cov_w + u; sum += *p; *p = 0; } }
            sum /= n * n; if (sum < 52) continue;
            sum = 92 + sum * 9 / 10; if (sum > 255) sum = 255;
            for (int j = 0; j < d; j++) for (int i = 0; i < d; i++) { int u = cx + i - cov_x, v = cy + j - cov_y; if (u >= 0 && u < cov_w && v >= 0 && v < cov_h) cov[v * cov_w + u] = (u8)sum; }
        }
    }
}
static FAST void widen(int f)                        /* every edge moves out by f/256 pixels */
{
    u8 up[344], was[344]; if (f > 256) f = 256;
    spent += (u32)(cov_w * cov_h) * 8u;
    for (int i = 0; i < cov_w; i++) up[i] = 0;
    for (int j = 0; j < cov_h; j++) {
        u8 *q = cov + j * cov_w; const u8 *dn = j + 1 < cov_h ? q + cov_w : up;
        for (int i = 0; i < cov_w; i++) was[i] = q[i];
        for (int i = 0; i < cov_w; i++) {
            int m = up[i] > dn[i] ? up[i] : dn[i]; if (i && was[i - 1] > m) m = was[i - 1];
            if (i + 1 < cov_w && was[i + 1] > m) m = was[i + 1];
            if (m > was[i]) q[i] = (u8)(was[i] + ((m - was[i]) * f >> 8));
        }
        for (int i = 0; i < cov_w; i++) up[i] = was[i];
    }
}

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
/* the faces: the letters of the interface, the narrow capitals of the boxes, the hand of the theme (from the card, may be missing) */
enum { FACE_TEXT, FACE_LABEL, FACE_HAND, FACES };
typedef struct { const gf_glyph *t; const u8 *pts; int n; } face_t;
static face_t faces[FACES] = { { GF_TEXT, GF_TEXT_pts, sizeof GF_TEXT / sizeof *GF_TEXT }, { GF_LABEL, GF_LABEL_pts, sizeof GF_LABEL / sizeof *GF_LABEL }, { 0, 0, 0 } };
static const gf_glyph *glyph_of(int face, unsigned cp)
{
    const gf_glyph *t = faces[face].t; int lo = 0, hi = faces[face].n;
    while (lo < hi) { int m = (lo + hi) >> 1; if (t[m].cp == cp) return t + m; if (t[m].cp < cp) lo = m + 1; else hi = m; }
    return 0;
}
static FAST void letter(int face, const gf_glyph *g, int px, int x8, int base)      /* x8: 1/256 px from the left of the plane, base: row of the plane with the baseline */
{
    const u8 *d = faces[face].pts + 3 * g->off; int n = g->n, k = px * 256;
    if (!n) return;
    int x0 = 1 << 30, y0 = x0, x1 = -x0, y1 = -x0;
#define PT(i, X, Y, F) int F = d[3 * (i)] | d[3 * (i) + 1] << 8 | d[3 * (i) + 2] << 16, X = ((F >> 13) - 64) * k / 1000 + x8, Y = base * 256 - ((F >> 2 & 2047) - 256) * k / 1000
    for (int i = 0; i < n; i++) { PT(i, x, y, f); (void)f; if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y; }
    int cx = x0 >> 8, cy = y0 >> 8, w = (x1 >> 8) - cx + 3, h = (y1 >> 8) - cy + 1;
    if (w * h > 6600 || cx >= cov_w || cx + w <= 0 || cy >= cov_h || cy + h <= 0) return;
    spent += (u32)(w * h) * 3u + (u32)n * 150u;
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
    for (int j = cy < 0 ? -cy : 0; j < h && cy + j < cov_h; j++) {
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
static int text_w(const char *s, int px, int face, int track)      /* track: 1/1000 em between two letters */
{
    if (!ours(s, face)) return g_cam_text(s, px, 0, 0, 0, 0, 0);
    int w = -track;
    while (*s) { unsigned c = next_char(&s); w += track + (c == ' ' ? 250 : c == 0x3000 ? 1000 : glyph_of(face, c)->adv); }
    return w < 0 ? 0 : (w * px + 999) / 1000;
}
static void text_add(const char *s, int px, int face, int x, int base, int track)      /* onto the plane; x, base: on the canvas */
{
    x -= cov_x; base -= cov_y;
    if (!ours(s, face)) { spent += 60000u; g_cam_text(s, px, cov, cov_w, cov_h, x, base); return; }
    int at = x * 256;
    while (*s && (at >> 8) < cov_w + px) {
        unsigned c = next_char(&s); const gf_glyph *g = c == ' ' || c == 0x3000 ? 0 : glyph_of(face, c);
        int adv = ((g ? g->adv : c == ' ' ? 250 : 1000) + track) * px * 256 / 1000;
        if (g && at + adv + px * 64 > 0) letter(face, g, px, at, base);
        at += adv;
    }
}

/* ---- lines: 1/16 px on the canvas ---- */
static int dash_on, dash_off, dash_at, beads;        /* a broken line; or a string of beads, beads apart */
static FAST void blob(int x, int y, int r, int a)
{
    int x0 = ((x - r) >> 4) - 1, x1 = ((x + r) >> 4) + 2, y0 = ((y - r) >> 4) - 1, y1 = ((y + r) >> 4) + 2;
    if (x0 < cov_x) x0 = cov_x;
    if (x1 > cov_x + cov_w) x1 = cov_x + cov_w;
    if (y0 < cov_y) y0 = cov_y;
    if (y1 > cov_y + cov_h) y1 = cov_y + cov_h;
    for (int j = y0; j < y1; j++) { u8 *q = cov + (j - cov_y) * cov_w - cov_x; for (int i = x0; i < x1; i++) {
        int dx = i * 16 + 8 - x, dy = j * 16 + 8 - y, e = r + 8 - g_isqrt((u32)(dx * dx + dy * dy)); if (e <= 0) continue;
        int v = (e > 16 ? 16 : e) * a >> 4; if (v > q[i]) q[i] = (u8)v; } }
    if (x1 > x0 && y1 > y0) spent += (u32)((x1 - x0) * (y1 - y0)) * 30u;
}
static FAST void stroke(int x0, int y0, int x1, int y1, int w, int a)      /* w: width, a: strength 0..255; where two lines meet the stronger one counts */
{
    int dx = x1 - x0, dy = y1 - y0, len = g_isqrt((u32)(dx * dx + dy * dy)), h = w / 2, began = dash_at; dash_at += len;
    int bx0 = ((dx < 0 ? x1 : x0) - h >> 4) - 1, bx1 = ((dx < 0 ? x0 : x1) + h >> 4) + 2, by0 = ((dy < 0 ? y1 : y0) - h >> 4) - 1, by1 = ((dy < 0 ? y0 : y1) + h >> 4) + 2;
    if (bx1 <= cov_x || bx0 >= cov_x + cov_w || by1 <= cov_y || by0 >= cov_y + cov_h) return;
    if (beads) { for (int p = (began + beads - 1) / beads * beads - began; p < len; p += beads) blob(x0 + dx * p / len, y0 + dy * p / len, h, a); return; }
    if (!len) { blob(x0, y0, h, a); return; }
    int ux = (dx << 16) / len, uy = (dy << 16) / len, flat = ABS(dx) >= ABS(dy), n0 = flat ? bx0 : by0, n1 = flat ? bx1 : by1, c0 = flat ? cov_x : cov_y, c1 = c0 + (flat ? cov_w : cov_h), m0 = flat ? cov_y : cov_x, m1 = m0 + (flat ? cov_h : cov_w);
    if (n0 < c0) n0 = c0;
    if (n1 > c1) n1 = c1;
    int reach = (h + 16) * len / (flat ? ABS(dx) : ABS(dy));
    for (int n = n0; n < n1; n++) {
        int at = n * 16 + 8 - (flat ? x0 : y0), mid = (flat ? y0 : x0) + (int)((long long)at * (flat ? dy : dx) / (flat ? dx : dy)), lo = mid - reach >> 4, hi = (mid + reach >> 4) + 1;
        if (lo < m0) lo = m0;
        if (hi > m1) hi = m1;
        for (int m = lo; m < hi; m++) {
            int rx = (flat ? n : m) * 16 + 8 - x0, ry = (flat ? m : n) * 16 + 8 - y0, along = (rx * (ux >> 4) + ry * (uy >> 4)) >> 12, off = (rx * (uy >> 4) - ry * (ux >> 4)) >> 12; if (off < 0) off = -off;
            int over = along < 0 ? -along : along > len ? along - len : 0; if (over) off = over > h + 8 ? 999 : g_isqrt((u32)(over * over + off * off));
            int e = h + 8 - off; if (e <= 0) continue;
            if (e > 16) e = 16;
            if (w < 16) e = e < w ? e : w;            /* a hair is fainter, not broken */
            if (dash_off) { int p = (began + (along < 0 ? 0 : along > len ? len : along)) % (dash_on + dash_off), q = p < dash_on ? (p < dash_on - p ? p : dash_on - p) + 8 : 0; if (!q) continue; if (q < e) e = q; }
            u8 *q = cov + ((flat ? m : n) - cov_y) * cov_w + (flat ? n : m) - cov_x; int v = e * a >> 4; if (v > *q) *q = (u8)v;
        }
    }
    spent += (u32)(n1 > n0 ? n1 - n0 : 0) * (u32)(2 * reach / 16 + 2) * 34u + 60u;
}

/* ---- pictures of 16 colours ---- */
typedef struct { u8 w, h; const u32 *pal; const u8 *pix; } sprite;      /* pal: premultiplied, as the layer has it */
INLINE u32 dot_(const sprite *s, int u, int v) { int i = v * ((s->w + 1) & ~1) + u; u8 b = s->pix[i >> 1]; return s->pal[i & 1 ? b >> 4 : b & 15]; }
INLINE u32 dot2(const sprite *s, int u, int v) { u32 a = dot_(s, 2 * u, 2 * v), b = dot_(s, 2 * u + 1, 2 * v), c = dot_(s, 2 * u, 2 * v + 1), d = dot_(s, 2 * u + 1, 2 * v + 1);
    return ((a >> 2 & 0x3f3f3f3fu) + (b >> 2 & 0x3f3f3f3fu) + (c >> 2 & 0x3f3f3f3fu) + (d >> 2 & 0x3f3f3f3fu)) + (((a & 0x03030303u) + (b & 0x03030303u) + (c & 0x03030303u) + (d & 0x03030303u) + 0x02020202u) >> 2 & 0x03030303u); }
/* at x,y (1/16 px) in the size w x h (1/16 px); shade: only its shape, in black */
static FAST void paste(const sprite *s, int x, int y, int w, int h, u32 al, int shade)
{
    int x0 = (x + 8) >> 4, x1 = (x + w + 8) >> 4, y0 = (y + 8) >> 4, y1 = (y + h + 8) >> 4; if (!s->pix || w < 16 || h < 16) return;
    int half = s->w * 16 >= w * 2 && !(s->w & 1) && !(s->h & 1), sw = half ? s->w / 2 : s->w, sh = half ? s->h / 2 : s->h, fx = (sw << 20) / w, fy = (sh << 20) / h, k = (int)(al + (al >> 7));
    int cx0 = x0 < tx0 ? tx0 : x0, cx1 = x1 > tx1 ? tx1 : x1, cy0 = y0 < ty0 ? ty0 : y0, cy1 = y1 > ty1 ? ty1 : y1; if (cx0 >= cx1 || cy0 >= cy1) return;
    int same = fx == 65536 && fy == 65536 && !(x & 15) && !(y & 15); spent += (u32)((cx1 - cx0) * (cy1 - cy0)) * (same ? 16u : half ? 150u : 70u);
    for (int j = cy0; j < cy1; j++) {
        u32 *d = band_row(j); int v = (int)((long long)(j * 16 + 8 - y) * fy >> 4) - 32768; if (v < 0) v = 0;
        int v0 = v >> 16, fv = v >> 8 & 255, v1 = v0 + 1 < sh ? v0 + 1 : sh - 1; if (v0 >= sh) v0 = sh - 1;
        for (int i = cx0; i < cx1; i++) {
            u32 c;
            if (same) c = dot_(s, i - x0, j - y0);
            else {
                int u = (int)((long long)(i * 16 + 8 - x) * fx >> 4) - 32768; if (u < 0) u = 0;
                int u0 = u >> 16, fu = u >> 8 & 255, u1 = u0 + 1 < sw ? u0 + 1 : sw - 1; if (u0 >= sw) u0 = sw - 1;
                if (half) c = blend(blend(dot2(s, u0, v0), dot2(s, u1, v0), fu), blend(dot2(s, u0, v1), dot2(s, u1, v1), fu), fv);
                else { u32 p = dot_(s, u0, v0), q = dot_(s, u1, v0), r = dot_(s, u0, v1), t = dot_(s, u1, v1); c = p == q && q == r && r == t ? p : blend(blend(p, q, fu), blend(r, t, fu), fv); }
            }
            if (!(c & 255)) continue;
            if (shade) c &= 255;
            d[i] = lay(d[i], k == 256 ? c : dim(c, (u32)k));
        }
    }
}

/* ---- the things of this round ---- */
typedef struct { short x0, y0, x1, y1; u32 key; } spot;      /* where a thing is, and what it looks like */
typedef struct { spot at; u8 kind, al, face, how; short px, x, y, w, h, track; u32 col, under; const char *s; int a, b; } thing;
enum { THINGS = 160, POOL = 3600 };
static thing things[THINGS], none; static int n_things; static spot shown[THINGS]; static int n_shown;
static char pool[POOL]; static int n_pool;
static int vx0, vy0, vx1, vy1;                       /* the view: the canvas and, in the viewfinder, what is round it */
static u32 dirty[LAYER_H / 16];                      /* cells of CELL x 16 pixels that have to be made again, a row of the view in a word */
enum { T_TEXT, T_FILL, T_ROUND, T_BOX, T_CHARM, T_MARKS, T_LINE, T_POCKET, T_OBJECT, T_CAMERA, T_KEY, T_SHOT };
static void mark_dirty(int x0, int y0, int x1, int y1)
{
    x0 -= vx0; x1 -= vx0; y0 -= vy0; y1 -= vy0; int w = vx1 - vx0, h = vy1 - vy0;
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 > w) x1 = w;
    if (y1 > h) y1 = h;
    if (x0 >= x1 || y0 >= y1) return;
    int a = x0 / CELL, b = (x1 - 1) / CELL; u32 m = (0xffffffffu >> (31 - b)) & (0xffffffffu << a);
    for (int r = y0 >> 4; r <= (y1 - 1) >> 4; r++) dirty[r] |= m;
}
static thing *put(int kind, int x0, int y0, int x1, int y1)      /* a thing that stays inside this rectangle */
{
    thing *t = n_things < THINGS ? &things[n_things] : &none;
    if (x0 < vx0) x0 = vx0;
    if (y0 < vy0) y0 = vy0;
    if (x1 > vx1) x1 = vx1;
    if (y1 > vy1) y1 = vy1;
    if (x0 >= x1 || y0 >= y1) t = &none; else if (t != &none) n_things++;
    for (unsigned i = 0; i < sizeof *t / 4; i++) ((u32 *)t)[i] = 0;
    t->at.x0 = (short)x0; t->at.y0 = (short)y0; t->at.x1 = (short)x1; t->at.y1 = (short)y1; t->kind = (u8)kind; t->al = 255; return t;
}
static const char *kept(const char *s)               /* a text that is still there when the thing is drawn */
{
    int n = 0; while (s[n]) n++;
    if (n_pool + n + 1 > POOL) return "";
    char *p = pool + n_pool; n_pool += n + 1; for (int i = 0; i <= n; i++) p[i] = s[i];
    return p;
}
static void compare(void)                            /* what changed since the last round */
{
    for (int i = 0; i < n_things; i++) {
        thing *t = &things[i]; u32 h = 0x811c9dc5u; const u32 *q = (const u32 *)&t->kind;
        t->at.key = 0; for (const u32 *e = (const u32 *)&t->s; q < e; q++) h = (h ^ *q) * 0x01000193u ^ h >> 15;
        h = ((h ^ (u32)t->a) * 0x01000193u ^ (u32)t->b) * 0x01000193u;
        for (const char *s = t->s; s && *s; s++) h = (h ^ (u8)*s) * 0x01000193u;
        t->at.key = h;
    }
    for (int i = 0, near = 0; i < n_things; i++) {
        const spot *a = &things[i].at; int hit = -1;
        for (int k = 0; k < n_shown; k++) { int j = near + k; if (j >= n_shown) j -= n_shown; const spot *b = &shown[j]; if (a->key == b->key && a->x0 == b->x0 && a->y0 == b->y0 && a->x1 == b->x1 && a->y1 == b->y1) { hit = j; break; } }
        if (hit < 0) mark_dirty(a->x0, a->y0, a->x1, a->y1); else { shown[hit].key ^= 0x5a5a5a5au; shown[hit].y1 = -9999; near = hit + 1 < n_shown ? hit + 1 : 0; }
    }
    for (int j = 0; j < n_shown; j++) if (shown[j].y1 != -9999) mark_dirty(shown[j].x0, shown[j].y0, shown[j].x1, shown[j].y1);
    n_shown = n_things; for (int i = 0; i < n_things; i++) shown[i] = things[i].at;
}

/* ---- from the band to the layer ---- */
static u32 *layer; static int g_half_y;              /* 1: the viewfinder with rows of double height */
static FAST void hand_over(void)
{
    int w = tx1 - tx0; u32 *o = layer + tx0 - vx0;
    if (!g_half_y) {
        o += (ty0 - vy0) * LAYER_W;
        for (int y = ty0; y < ty1; y++) { u32 *d = o + (y - ty0) * LAYER_W; const u32 *s = band + (y - ty0) * band_w; for (int x = 0; x < w; x++) d[x] = s[x]; }
        p_osd_clean(o, w, ty1 - ty0);
    } else {
        o += ((ty0 - vy0) >> 1) * LAYER_W;
        for (int y = ty0; y < ty1; y += 2) { u32 *d = o + ((y - ty0) >> 1) * LAYER_W; const u32 *s = band + (y - ty0) * band_w, *t = s + band_w; for (int x = 0; x < w; x++) d[x] = s[x] == t[x] ? s[x] : (s[x] >> 1 & 0x7f7f7f7fu) + (t[x] >> 1 & 0x7f7f7f7fu) + (s[x] & t[x] & 0x01010101u); }
        p_osd_clean(o, w, (ty1 - ty0) >> 1);
    }
    spent += (u32)(w * (ty1 - ty0)) * (g_half_y ? 5u : LAYER_W > 1024 ? 4u : 3u);      /* the DC-G100 is given a second copy */
}
static void ground(void);                            /* what lies under everything: nothing, or the stuff of the theme */
static int ground_clear;
static void show_thing(const thing *t);
static void make_piece(int x0, int y0, int x1, int y1)
{
    int any = 0; for (int i = 0; i < n_things && !any; i++) { const spot *a = &things[i].at; any = a->x0 < x1 && a->x1 > x0 && a->y0 < y1 && a->y1 > y0; }
    tx0 = x0; ty0 = y0; tx1 = x1; ty1 = y1; band_w = x1 - x0;
    if (!any && ground_clear) { u32 *d = band; for (int i = band_w * (y1 - y0); i > 0; i--) *d++ = 0; spent += (u32)(band_w * (y1 - y0)); hand_over(); return; }
    ground();
    for (int i = 0; i < n_things; i++) { const spot *a = &things[i].at; if (a->x0 < x1 && a->x1 > x0 && a->y0 < y1 && a->y1 > y0) show_thing(&things[i]); }
    hand_over();
}
static void band_set(void) { u32 n; u8 *p = (u8 *)p_scratch(&n); band = (u32 *)p; cov = p + BAND_PX * 4; acc = (short *)(cov + COV_MAX); }
/* uncovering a new screen: the cells that wait for their turn */
enum { OPENED, UP, DOWN, GROW, SHRINK };             /* from below, from above, out of a rectangle, into it */
static u32 veil[LAYER_H / 16]; static int veil_kind; static short veil_r[4]; static u32 veil_at;
static void uncover(int kind, int x0, int y0, int x1, int y1) { veil_kind = kind; veil_at = now; veil_r[0] = (short)x0; veil_r[1] = (short)y0; veil_r[2] = (short)x1; veil_r[3] = (short)y1; }
static void veil_set(void)
{
    enum { MS = 300 }; u32 d = now - veil_at; int k = d >= MS ? 1024 : (int)(d * 1024 / MS), e = 1024 - k, rows = (vy1 - vy0) >> 4; if (k == 1024) veil_kind = OPENED;
    for (int r = 0; r < LAYER_H / 16; r++) veil[r] = 0;
    if (!veil_kind) return;
    k = 1024 - (e * e >> 10);                        /* quick at first */
    if (veil_kind == UP) { int n = rows - rows * k / 1024; for (int r = 0; r < n; r++) veil[r] = ~0u; return; }
    if (veil_kind == DOWN) { for (int r = rows * k / 1024; r < rows; r++) veil[r] = ~0u; return; }
    if (veil_kind == SHRINK) k = 1024 - k;
    int a = (veil_r[0] * (1024 - k) + vx0 * k) / 1024, b = (veil_r[1] * (1024 - k) + vy0 * k) / 1024, c = (veil_r[2] * (1024 - k) + vx1 * k) / 1024, f = (veil_r[3] * (1024 - k) + vy1 * k) / 1024;
    a = clampi((a - vx0) / CELL, 0, 31); c = clampi((c - vx0 - 1) / CELL, 0, 31); b = (b - vy0) >> 4; f = (f - vy0 - 1) >> 4;
    for (int r = 0; r < rows; r++) { u32 in = r >= b && r <= f ? (0xffffffffu >> (31 - c)) & (0xffffffffu << a) : 0; veil[r] = veil_kind == GROW ? ~in : in; }
}

enum { ENOUGH = 1800000, WIDE = 320 / CELL };                           /* for one round, then look at the keys; one of these is 2.5 instructions */
static int next_row;
static int make_pieces(int r0, int r1, int up)       /* the dirty cells in rows r0..r1-1 of the view; 1: something is left */
{
    int rows = r1 - r0, left = 0; u32 big = 0;       /* the dearest piece of this round: the next may be as dear */
    if (rows <= 0) return 0;
    band_set();
    if (next_row < r0 || next_row >= r1) next_row = up ? r1 - 1 : r0;
    for (int k = 0; k < rows; ) {
        int r = next_row; u32 m = dirty[r] & ~veil[r];
        if (!m) { k++; next_row = up ? (r > r0 ? r - 1 : r1 - 1) : (r + 1 < r1 ? r + 1 : r0); continue; }
        if (big && spent + big > ENOUGH) { left = 1; break; }
        k = 0; int a = 0; while (!(m >> a & 1)) a++;
        int b = a + 1; while (b < 32 && b - a < WIDE && m >> b & 1) b++;
        u32 run = (b - a == 32 ? 0xffffffffu : (1u << (b - a)) - 1u) << a; int h = 1, most = 8192 / ((b - a) * CELL * 16);
        if (up) { while (h < most && r - h >= r0 && (dirty[r - h] & ~veil[r - h] & run) == run) h++; r -= h - 1; } else while (h < most && r + h < r1 && (dirty[r + h] & ~veil[r + h] & run) == run) h++;
        for (int i = 0; i < h; i++) dirty[r + i] &= ~run;
        int y1 = vy0 + 16 * (r + h); if (y1 > vy1) y1 = vy1;
        int x1 = vx0 + CELL * b; if (x1 > vx1) x1 = vx1;
        u32 was = spent; make_piece(vx0 + CELL * a, vy0 + 16 * r, x1, y1); if (spent - was > big) big = spent - was;
    }
    return left;
}
