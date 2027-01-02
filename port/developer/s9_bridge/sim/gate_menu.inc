/* The second level. Left the camera itself as a drawing, on a stand, with what it knows about itself written beside it;
 * right the settings, a pocket for every page, each with what has been changed in it. A pocket that is opened takes the right half,
 * and a thin line leads from the chosen setting to the place in the camera it works on. Which side of the camera is seen is chosen on
 * the stand and kept; it turns round by itself when the place is on the other side. From behind, its screen is a window: the picture
 * the lens sees shows through. At the foot a key: the name plate, and in a pocket the value.
 *
 *                      the stand                 a pocket
 *   arrows             another pocket            up, down: the row; left, right: its value
 *   rear dial          another pocket            the row; the value while it is held
 *   front dial         turn the camera           another pocket; with the eight colours the other column
 *   SET                open it                   switch, or hold a number until SET is pressed again
 *   Fn1                                          back to its default (only the page of the picture)
 *   Fn2                back to the films         one step back
 *   DISP               back to the films; held in a pocket: the picture alone, left and right still turn the value
 *   a tap on the camera turns it, here and there
 * 创意拍法, the first row under 拍摄, has a list and pages of its own: gate_recipes.inc */
#include "gate_cam.inc"
int g100d_battery_percent(void);                     /* plat: 100, 75, 50, 20, 5; less than 0 = the mains */
#if CAMERA_COUNTS
int g100d_lens_on(void);                             /* plat: 1 = a lens the camera talks to */
u32 g100d_shutter_count(void); u32 g100d_power_count(void);
#else
#define g100d_lens_on() 0                            /* not known: the mount is drawn open */
#endif
extern int livend_mode, efc_unlock, edit_scan, edit_hz, film_wb_on, gate_shutter;

static int tab, row_at[GATE_TABS], mix, mix_at, mix_hue, dialing;
enum { N_REC = 8 }; static int les, les_at;          /* 创意拍法: 0 closed, 1 the list, 2 a recipe; which one */
static int hub;                                      /* the stand is shown, no pocket is open */
static u32 sure;                                     /* SET was pressed once on a row that asks twice */
static u32 turned_at; static int turned;             /* clicks in quick succession */
static int flip;                                     /* in a pocket: the other side of the camera for a look, until the next row */
static int cam_turn, row_pos, tape_row; static short up_[GATE_TABS];      /* on their way: 0 front .. 1024 back; the chosen row, 1/256; how far a pocket is lifted, 0..256 */

static const char *const COLOUR_ZH[8] = { "红", "橙（肤色）", "黄", "绿", "青", "蓝", "紫", "品红" }, *const COLOUR_EN[8] = { "Red", "Orange, skin", "Yellow", "Green", "Cyan", "Blue", "Violet", "Magenta" };
static const u32 COLOUR[8] = { 0xE83434, 0xF08C3C, 0xF0D43C, 0x50BE50, 0x3CC8C8, 0x466EEB, 0x965AE6, 0xE146BE };
static const gate_row *row(void) { return &gate_tabs[tab].rows[row_at[tab]]; }
static knob mix_knob(int i, int hue) { knob k = { hue ? &cfg.cm_h0 + i : &cfg.cm_s0 + i, hue ? -24 : -100, hue ? 24 : 100, hue ? 1 : 5, hue ? 0 : "%", relook }; return k; }
static int row_live(const gate_row *r) { return !r->needs || *r->needs; }
static int shot_busy(u32 t); static void shot_time(u32 ms, int dt); static int rec_set(void); static void show_shot(const thing *t);
static int row_n(void) { return les ? N_REC : mix ? 8 : gate_tabs[tab].n; }
static int row_now(void) { return les ? les_at : mix ? mix_at : row_at[tab]; }
static int row_p(void) { return row_n() > 7 ? 47 : 50; }      /* from one row to the next */
static int row_part(void)                            /* the place in the camera */
{
#ifdef G100_MODEL
    static const u8 FIRST[2][GATE_TABS] = { { P_SENSOR, P_MODE, P_FINDER, P_WHOLE }, { P_SCREEN, P_MODE, P_EYE, P_BACK } }; int key_ = g100_open_key ? P_SEND : P_FN1;
#else
    static const u8 KEY[6] = { P_MENU, P_DISP, P_FN1, P_DEL, P_FN3, P_SEND }, FIRST[2][GATE_TABS] = { { P_SENSOR, P_MODE, P_REC, P_FINDER, P_WHOLE }, { P_SCREEN, P_MODE, P_REC, P_EYE, P_BACK } }; int key_ = KEY[clampi(cfg.open_combo, 0, 5)];
#endif
    if (hub) return FIRST[gate_side][tab];
    int p = mix ? P_SENSOR : row()->part; if (p == P_KEY) return key_;
    return !gate_side ? p : p == P_SENSOR ? P_SCREEN : p == P_WHOLE ? P_BACK : p;      /* from behind the picture is where it is seen */
}
static int cam_back(void) { return hub ? gate_side : PARTS[row_part()].back ^ flip; }      /* the side that is to be seen */
static void cam_round(void)                          /* turn it; what has a place on both sides stays so, the rest is only for a look */
{
    if (cam_turn != (cam_back() ? 1024 : 0)) return; /* it is still turning */
    int p = mix ? P_SENSOR : row()->part; if (hub || p == P_SENSOR || p == P_WHOLE) gate_side = !gate_side; else flip = !flip;
}
static void menu_settle(void) { row_pos = row_now() * 256; tape_row = -1; }
static void menu_enter(void) { les = mix = dialing = flip = 0; sure = 0; hub = 1; cam_turn = gate_side * 1024; if (tab < 0 || tab >= GATE_TABS) tab = 0; for (int i = 0; i < GATE_TABS; i++) up_[i] = i == tab ? 256 : 0; menu_settle(); }
static void menu_leave(void) { unpeek(); les = mix = dialing = 0; sure = 0; say_until = 0; }
static int menu_busy(u32 t)
{
    int far = row_pos != row_now() * 256 || cam_turn != (cam_back() ? 1024 : 0) || tape != tape_to; for (int i = 0; i < GATE_TABS; i++) far |= up_[i] != (i == tab ? 256 : 0);
    return far || shot_busy(t) || (sure && (int)(t - sure) >= 0);
}
static int near_(int v, int to, int dt, int ms) { int d = to - v; return ABS(d) < 6 ? to : v + d * dt / (dt + ms) + (d > 0 ? 1 : -1); }
static void menu_time(u32 ms)
{
    static u32 was; int dt = clampi((int)(ms - was), 4, 48), to = cam_back() ? 1024 : 0; was = ms;
    if (sure && (int)(ms - sure) >= 0) sure = 0;
    if (!sk() && sk_state != SK_PLAIN) return;       /* not to be seen yet */
    shot_time(ms, dt); row_pos = near_(row_pos, row_now() * 256, dt, 46); for (int i = 0; i < GATE_TABS; i++) up_[i] = (short)near_(up_[i], i == tab ? 256 : 0, dt, 46);
    if (cam_turn != to) { int d = dt * 1024 / 300; cam_turn = to > cam_turn ? MIN(to, cam_turn + d) : MAX(to, cam_turn - d); }
}

static void row_text(const gate_row *r, char *b, int n)
{
    const char *s = 0; b[0] = 0; int en = !q_zh();
    if (r->act) s = "";
    else if (r->text) s = r->text(0);
    else if (r->words[en]) s = r->words[en][clampi(*r->k.val, r->k.lo, r->k.hi)];
    else { int v = *r->k.val; if (v < 0) s_cat(b, "−"); else if (v > 0 && r->k.lo < 0) s_cat(b, "+"); fmt_int(b + s_len(b), v < 0 ? -v : v); if (r->k.unit) s_cat(b, r->k.unit); return; }
    int i = 0; for (; s && s[i] && i < n - 1; i++) b[i] = s[i];
    b[i] = 0;
}
static int preset_of(const knob *k) { return k->val == &film_wb_on; }
static int row_moved(const gate_row *r)              /* changed from what the camera does by itself; only where that can be said */
{
    if (r->mixer == 2) return rec_set() != 0;
    if (r->mixer) { for (int i = 0; i < 8; i++) if ((&cfg.cm_s0)[i] || (&cfg.cm_h0)[i]) return 1; return 0; }
    for (int t = TAB_SHOW; t < GATE_TABS; t++) if (r >= gate_tabs[t].rows && r < gate_tabs[t].rows + gate_tabs[t].n) return 0;
#ifdef G100_MODEL
    if (r->k.val == &g100_shape || r->k.val == &g100_vlog) return 0;
#else
    if (r->k.val == &edit_hz) return 0;
#endif
    return r->k.val && *r->k.val != preset_of(&r->k) && r->k.val != &cfg.guide_dim;
}
static const char *tight(const char *s)              /* a shorter name, where there is little room */
{
    static const char *const SHORT[][2] = { { "副厂镜头电子前帘", "电子前帘" }, { "胶片自带白平衡", "自带白平衡" }, { "EFC for other lenses", "EFC" }, { "Film white balance", "Film WB" } };
    for (int i = 0; i < N(SHORT); i++) if (s_eq(s, SHORT[i][0])) return SHORT[i][1];
    return s;
}
static const char *take_line(const char *s, int px, int room, char *b)      /* the longest start of s that fits; Latin words stay whole */
{
    const char *best = s; int n = 0;
    for (const char *p = s; *p;) {
        const char *q = p; unsigned c = next_char(&q); int k = (int)(q - s); if (k > 126) break;
        for (int i = 0; i < k; i++) b[i] = s[i];
        b[k] = 0; if (say_w(b, px) > room) break;
        const char *t = q; unsigned d = *t ? next_char(&t) : ' ';
        if (d == ' ' || ((c > 0x2e80 || d > 0x2e80) && d != 0x3002 && d != 0xff0c && d != 0x3001 && d != 0xff1a && d != 0xff1b && d != 0xff09)) { best = q; n = k; }     /* no line begins with closing punctuation */
        p = q;
    }
    b[n] = 0; while (*best == ' ') best++;
    return best;
}

/* ---- the camera ---- */
enum { CAM_X = 40, CAM_Y = 142, CAM_MID = 240, CAM_W = 400 };
static int cam_c;                                    /* how wide it is seen while it turns: 1024 = from the front */
static int cam_x(int u) { int x = CAM_X * 16 + u * 160 / 29; return cam_c == 1024 ? x : CAM_MID * 16 + ((x - CAM_MID * 16) * cam_c >> 10); }
static int cam_y(int v) { return CAM_Y * 16 + v * 160 / 29; }
static int cam_cos(int i) { return (CAM_COS[i >> 1] + CAM_COS[(i + 1) >> 1]) >> 1; }      /* i: 0..127, a full turn */
static const short *cam_next(const short *o) { int w = o[0] >> 8; return o + (w == CAM_LINE ? 2 + 2 * o[1] : w == CAM_DISC ? 4 : w == CAM_RAYS ? 6 : 4 + o[1]); }
static FAST void cam_lines(const short *o, int from, int to, const u8 *w, const u8 *al, int dx, int dy)      /* the lines of these kinds, width in 1/16 px and strength by kind */
{
    for (; o[0] >> 8 != CAM_END; o = cam_next(o)) {
        int k = o[0] & 255; if (k < from || k > to) continue;
        int W = w[k], A = al[k]; dash_at = 0; spent += 90u * (u32)(o[0] >> 8 == CAM_DISC ? 64 : o[0] >> 8 == CAM_RAYS ? o[5] : o[1]);
        switch (o[0] >> 8) {
        case CAM_LINE: for (const short *p = o + 2, *e = p + 2 * o[1] - 2; p < e; p += 2) stroke(cam_x(p[0]) + dx, cam_y(p[1]) + dy, cam_x(p[2]) + dx, cam_y(p[3]) + dy, W, A); break;
        case CAM_DISC: {
            int r = o[3], by = r > 120 ? 1 : r > 50 ? 2 : r > 15 ? 4 : 8, x = cam_x(o[1] + r), y = cam_y(o[2]);
            if (cam_y(o[2] - r) > (cov_y + cov_h + 4) * 16 || cam_y(o[2] + r) < (cov_y - 4) * 16) break;
            for (int i = by; i <= 64; i += by) { int a = cam_x(o[1]) + (r * 160 / 29 * CAM_COS[i] / 1024) * cam_c / 1024, b = cam_y(o[2]) + r * 160 / 29 * CAM_COS[(i + 48) & 63] / 1024; stroke(x + dx, y + dy, a + dx, b + dy, W, A); x = a; y = b; }
            break; }
        case CAM_RAYS: for (int i = 0; i < o[5]; i++) { int j = i * 128 / o[5], c = cam_cos(j), s = cam_cos((j + 96) & 127); stroke(cam_x(o[1] + o[3] * c / 1024) + dx, cam_y(o[2] + o[3] * s / 1024) + dy, cam_x(o[1] + o[4] * c / 1024) + dx, cam_y(o[2] + o[4] * s / 1024) + dy, W, A); } break;
        default: for (int i = 0; i < o[1]; i++) stroke(cam_x(o[4 + i]) + dx, cam_y(o[2]) + dy, cam_x(o[4 + i]) + dx, cam_y(o[3]) + dy, W, A);
        }
    }
}
static FAST void cam_area(const short *ops)          /* what lies inside these lines; inside two of them is outside again */
{
    spent += (u32)(cov_w * cov_h);
    for (int y = cov_y; y < cov_y + cov_h; y++) {
        int xs[24], n = 0, Y = y * 16 + 8;
        for (const short *o = ops; o[0] >> 8 != CAM_END && n < 22; o = cam_next(o)) {
            if (o[0] >> 8 == CAM_LINE) { for (const short *p = o + 2, *e = p + 2 * o[1] - 2; p < e && n < 24; p += 2) { int a = cam_y(p[1]), b = cam_y(p[3]); if ((a <= Y) != (b <= Y)) { int xa = cam_x(p[0]); xs[n++] = xa + (cam_x(p[2]) - xa) * (Y - a) / (b - a); } } }
            else { int d = Y - cam_y(o[2]), r = o[3] * 160 / 29; if (ABS(d) < r) { int h = g_isqrt((u32)(r * r - d * d)) * cam_c / 1024; xs[n++] = cam_x(o[1]) - h; xs[n++] = cam_x(o[1]) + h; } }
        }
        for (int i = 1; i < n; i++) { int v = xs[i], j = i; while (j && xs[j - 1] > v) { xs[j] = xs[j - 1]; j--; } xs[j] = v; }
        u8 *q = cov + (y - cov_y) * cov_w;
        for (int i = 0; i + 1 < n; i += 2) {
            int a = xs[i] - cov_x * 16, b = xs[i + 1] - cov_x * 16; if (a < 0) a = 0;
            if (b > cov_w * 16) b = cov_w * 16;
            for (int x = a >> 4; x * 16 < b; x++) { int l = x * 16 > a ? x * 16 : a, r = x * 16 + 16 < b ? x * 16 + 16 : b; if (r > l) q[x] = (u8)((r - l) * 255 >> 4); }
        }
    }
}
static int word_x(int v) { int x = CAM_X * 256 + v * 160 / 29; return cam_c == 1024 ? x : CAM_MID * 256 + ((x - CAM_MID * 256) * cam_c >> 10); }      /* v: 1/16 unit; 1/256 px */
static int word_y(int v) { return CAM_Y * 256 + v * 160 / 29; }
static FAST void cam_word(void)                      /* the name on the front, full, onto the plane with the lines */
{
    int cx = word_x(530 * 16) >> 8, cy = word_y(101 * 16) >> 8, w = (word_x(770 * 16) >> 8) - cx + 3, h = (word_y(149 * 16) >> 8) - cy + 2;
    if (cx >= cov_x + cov_w || cx + w <= cov_x || cy >= cov_y + cov_h || cy + h <= cov_y) return;
    acc_w = w; for (int i = 0; i < w * h; i++) acc[i] = 0;
    spent += (u32)(w * h) * 6u + sizeof CAM_WORD * 40u;
    for (const short *o = CAM_WORD; *o; o += 1 + 2 * *o) for (const short *p = o + 1, *e = p + 2 * *o - 2; p < e; p += 2) seg(word_x(p[0]) - cx * 256, word_y(p[1]) - cy * 256, word_x(p[2]) - cx * 256, word_y(p[3]) - cy * 256);
    for (int j = 0; j < h; j++) {
        if (cy + j < cov_y || cy + j >= cov_y + cov_h) continue;
        const short *q = acc + j * w; u8 *d = cov + (cy + j - cov_y) * cov_w - cov_x; int sum = 0;
        for (int i = 0; i < w; i++) { sum += q[i]; int v = ABS(sum) >> 4; if (v && cx + i >= cov_x && cx + i < cov_x + cov_w) d[cx + i] = (u8)MIN(255, v); }
    }
}
static int on_plane(const thing *t) { return plane(t->at.x0, t->at.y0, t->at.x1, t->at.y1); }
static void pen_down(const thing *t, const short *o, int fine, int word)      /* the pen of the theme over a list of lines, and the name */
{
    const skin_t *s = skin; u8 w[4] = { (u8)(s->pen_w * 27 / 20), s->pen_w, (u8)MAX(9, s->pen_w * 5 / 8), (u8)MAX(9, s->pen_w / 2) }; static const u8 AL[4] = { 255, 235, 140, 92 };
    int least = s->pen_kind >= PEN_PEARLS && s->pen_kind != PEN_STITCH;
    if (least && on_plane(t)) {                      /* the outline: pearls on a thread, or icing */
        int pearl = s->pen_kind == PEN_PEARLS; static const u8 UNDER[3] = { 88, 88, 88 }, BODY_[3] = { 80, 80, 80 }, TOP_P[3] = { 56, 56, 56 }, TOP_I[3] = { 50, 50, 50 }, ALL[3] = { 255, 255, 255 }; beads = pearl ? 96 : 0;
        cam_lines(o, 0, 0, UNDER, ALL, 14, pearl ? 24 : 35); stamp(pearl ? 0x461419 : 0x463C14, pearl ? 107 : 97, BARE, 0);
        if (on_plane(t)) { cam_lines(o, 0, 0, BODY_, ALL, 0, 0); stamp(pearl ? 0xD9CDC4 : 0xEFE6DA, 255, BARE, 0); }
        if (on_plane(t)) { cam_lines(o, 0, 0, pearl ? TOP_P : TOP_I, ALL, pearl ? -8 : -6, pearl ? -10 : -13); stamp(0xFFFDF8, 255, BARE, 0); }
        beads = 0;
    }
    if (!on_plane(t)) return;
    if (s->pen_kind == PEN_DOTS) { static const u8 W[3] = { 70, 48, 0 }, A[3] = { 255, 255, 0 }; cam_lines(o, 0, 1, W, A, 0, 0); to_points(4); if (word) cam_word(); stamp(s->pen, 255, BARE, 0); return; }
    if (s->pen_kind == PEN_STITCH) { dash_on = 96; dash_off = 54; cam_lines(o, 0, 0, w, AL, 0, 0); dash_on = dash_off = 0; w[1] = (u8)(s->pen_w * 5 / 8); w[2] = (u8)(s->pen_w / 2); cam_lines(o, 1, fine ? 3 : 1, w, AL, 0, 0); }      /* sewn along the edge, drawn inside */
    else cam_lines(o, least, fine ? 3 : 1, w, AL, 0, 0);
    if (word) cam_word();
    stamp(s->pen, 255, s->pen_cut ? PRESSED : BARE, s->pen_cut);
}
static FAST void window(int x0, int y0, int x1, int y1)      /* nothing lies here: the picture the lens sees */
{
    if (x0 < tx0) x0 = tx0;
    if (x1 > tx1) x1 = tx1;
    for (int y = MAX(y0, ty0); y < y1 && y < ty1; y++) { u32 *d = band_row(y); for (int x = x0; x < x1; x++) d[x] = 0; }
}
enum { C_BODY, C_LIT, C_STAND, C_LINES, C_CHARGE, C_ROUND };
static void show_camera(const thing *t)
{
    cam_c = t->b; const skin_t *s = skin;
    if (t->how == C_BODY) {
        int back = t->a & 1, full_ = cam_c == 1024; if (s->fill && on_plane(t)) { cam_area(back ? CAM_BODY_R : CAM_BODY_F); stamp(s->fill >> 8, s->fill & 255, BARE, 0); }
        if (back) { window((cam_x(200) + 8) >> 4, (cam_y(338) + 8) >> 4, (cam_x(830) + 8) >> 4, (cam_y(762) + 8) >> 4); pen_down(t, CAM_REAR, full_, 0); return; }
        pen_down(t, CAM_FRONT, full_, 1); pen_down(t, t->a & 2 ? CAM_LENS : CAM_MOUNT, full_, 0); return;
    }
    if (t->how == C_LIT) {                           /* the place the setting works on */
        int whole = t->a == P_WHOLE || t->a == P_BACK; const short *o = PARTS[t->a].what; if (!on_plane(t)) return;
        if (t->a != P_SCREEN) { cam_area(o); stamp(s->hi, whole ? 26 : 66, BARE, 0); }      /* no colour over the picture */
        if ((!whole || s->pen_kind < PEN_PEARLS || s->pen_kind == PEN_STITCH) && on_plane(t)) { u8 w = whole ? 26 : 38, W[3] = { w, w, w }; static const u8 A[3] = { 255, 255, 255 }; cam_lines(o, 0, 2, W, A, 0, 0); stamp(s->hi, 255, BARE, 0); }
        return;
    }
    if (t->how == C_STAND) {                         /* a turntable seen from the front */
        int y = cam_y(782) + 64, soft_ = s->pen_kind == PEN_PEARLS || s->pen_kind == PEN_PIPING, w = s->pen_kind == PEN_DOTS ? 56 : s->pen_w, far = s->pen_kind == PEN_DOTS ? 0 : soft_ ? 235 : 150; if (!on_plane(t)) return;
        for (int pass = 0; pass < 2; pass++) for (int i = 1; i <= 64; i++) {
            int x0 = CAM_MID * 16 + 3296 * CAM_COS[i - 1] / 1024, x1 = CAM_MID * 16 + 3296 * CAM_COS[i] / 1024, y0 = 112 * CAM_COS[(i + 47) & 63] / 1024, y1 = 112 * CAM_COS[(i + 48) & 63] / 1024;
            if (pass && i <= 32) stroke(x0, y + 144 + y0, x1, y + 144 + y1, w, 235); else if (!pass) stroke(x0, y + y0, x1, y + y1, w, i <= 32 ? 235 : far);
        }
        for (int d = -1; d < 2; d += 2) stroke(CAM_MID * 16 + d * 3296, y, CAM_MID * 16 + d * 3296, y + 144, w, 235);
        if (s->pen_kind == PEN_DOTS) to_points(4);
        stamp(s->pen, 255, s->pen_cut ? PRESSED : BARE, s->pen_cut); return;
    }
    if (t->how == C_ROUND) {                         /* once round the stand */
        if (!on_plane(t)) return;
        int x = t->at.x0 * 16 + 320, y = t->at.y0 * 16 + 160, u = 0, v = 0;
        for (int i = 4; i <= 53; i++) { int a = x + 256 * CAM_COS[i & 63] / 1024, b = y + 100 * CAM_COS[(i + 48) & 63] / 1024; if (i > 4) stroke(u, v, a, b, 28, 255); u = a; v = b; }
        stroke(u + 20, v + 8, u - 72, v - 72, 28, 255); stroke(u + 20, v + 8, u - 88, v + 64, 28, 255); stamp(s->ink, 214, BARE, 0); return;
    }
    if (t->how == C_CHARGE) {                        /* the battery in the grip has five cells, as many steps as the camera knows */
        int n = t->a, x0 = cam_x(118) >> 4, x1 = (cam_x(250) + 15) >> 4;
        for (int i = 0; i < 5; i++) { int y = cam_y(444 + (4 - i) * 111 / 2), y1 = y + 48 * 160 / 29; wash(x0, y >> 4, x1, y1 >> 4, glass(i < n ? n < 2 ? 0xE5362E : s->pen : s->pen, i < n ? 209 : 41)); }
        static const short CASE_[] = { 1, 5, 104, 430, 264, 430, 264, 730, 104, 730, 104, 430, CAM_END << 8 }; static const u8 W[3] = { 19, 19, 19 }, A[3] = { 204, 204, 204 };
        if (on_plane(t)) { dash_on = 64; dash_off = 48; cam_lines(CASE_, 0, 2, W, A, 0, 0); stamp(s->pen, 255, BARE, 0); }
        return;
    }
    {                                                /* the frame lines stand where they will be seen: on its own screen */
        static const short RATIO[10] = { 0, 239, 200, 185, 178, 133, 100, 80, 56, 271 }; static const u8 DARK[6] = { 0, 43, 87, 130, 173, 217 };
        int X = cam_x(200), Y = cam_y(338), W = 630 * 160 / 29, H = 424 * 160 / 29, k = t->a & 15, safe = t->a >> 8, w = W, h = H;
        if (k) { h = W * 100 / RATIO[k]; if (h > H) { h = H; w = H * RATIO[k] / 100; } }
        int x0 = X + (W - w) / 2, y0 = Y + (H - h) / 2, x1 = x0 + w, y1 = y0 + h; u32 c = glass(0, DARK[t->a >> 4 & 7]);
#define PX(v) (((v) + 8) >> 4)
        if (k) {
            wash(PX(X), PX(Y), PX(X + W), PX(y0), c); wash(PX(X), PX(y1), PX(X + W), PX(Y + H), c); wash(PX(X), PX(y0), PX(x0), PX(y1), c); wash(PX(x1), PX(y0), PX(X + W), PX(y1), c);
            if (on_plane(t)) { stroke(x0 + 12, y0 + 12, x1 - 12, y0 + 12, 26, 255); stroke(x1 - 12, y0 + 12, x1 - 12, y1 - 12, 26, 255); stroke(x1 - 12, y1 - 12, x0 + 12, y1 - 12, 26, 255); stroke(x0 + 12, y1 - 12, x0 + 12, y0 + 12, 26, 255); stamp(s->hi, 255, BARE, 0); }
        }
#undef PX
        if (safe && on_plane(t)) {
            int m = safe == 1 ? 20 : 10, a = X + W / m + 24, b = Y + H / m + 24, e = X + W - W / m - 24, f = Y + H - H / m - 24; dash_on = 64; dash_off = 48; dash_at = 0;
            stroke(a, b, e, b, 19, 255); stroke(e, b, e, f, 19, 255); stroke(e, f, a, f, 19, 255); stroke(a, f, a, b, 19, 255); stamp(s->pen, 255, BARE, 0);
        }
    }
}
static void put_part(int part)
{
    int x0 = 9999, y0 = 9999, x1 = 0, y1 = 0; cam_c = 1024;
    for (const short *o = PARTS[part].what; o[0] >> 8 != CAM_END; o = cam_next(o)) {
        int n = o[0] >> 8 == CAM_LINE ? o[1] : 2;
        for (int i = 0; i < n; i++) { int u = o[0] >> 8 == CAM_LINE ? o[2 + 2 * i] : o[1] + (i ? o[3] : -o[3]), v = o[0] >> 8 == CAM_LINE ? o[3 + 2 * i] : o[2] + (i ? o[3] : -o[3]), x = cam_x(u) >> 4, y = cam_y(v) >> 4; x0 = MIN(x0, x); x1 = MAX(x1, x); y0 = MIN(y0, y); y1 = MAX(y1, y); }
    }
    thing *t = put(T_CAMERA, x0 - 2, y0 - 2, x1 + 4, y1 + 4); t->how = C_LIT; t->a = part; t->b = 1024;
}
static void put_camera(void)
{
    int back = cam_turn > 512, part = row_part(), c = ABS(CAM_COS[clampi(cam_turn >> 5, 0, 32)]), still = c == 1024; thing *t = put(T_CAMERA, CAM_X - 8, CAM_Y - 8, CAM_X + CAM_W + 10, CAM_Y + 286);
    t->how = C_BODY; t->a = back | g100d_lens_on() << 1; t->b = MAX(c, 20);
    if (!back && c > 300) { int b = g100d_battery_percent(); t = put(T_CAMERA, 72, 286, 136, 398); t->how = C_CHARGE; t->a = b >= 100 || b <= 0 ? 5 : b >= 75 ? 4 : b >= 50 ? 3 : b >= 20 ? 2 : 1; t->b = c; }
    if (back && still && (cfg.guides || cfg.safe)) { t = put(T_CAMERA, 106, 256, 330, 408); t->how = C_LINES; t->a = clampi(cfg.guides, 0, 9) | clampi(cfg.guide_dim, 0, 5) << 4 | clampi(cfg.safe, 0, 2) << 8; t->b = 1024; }
    if (still && PARTS[part].back == back) put_part(part);
    t = put(T_CAMERA, CAM_MID - 210, 404, CAM_MID + 212, 438); t->how = C_STAND; t->b = 1024;
}
static void put_way(int x0, int y0, int x1, int y1, int w, u32 rgb, u32 al)      /* a long line in short pieces, so that little is drawn again when it moves */
{
    int n = MAX(ABS(x1 - x0), ABS(y1 - y0)) / 56 + 1; for (int i = 0; i < n; i++) put_line((x0 * 16 * (n - i) + x1 * 16 * i) / n, (y0 * 16 * (n - i) + y1 * 16 * i) / n, (x0 * 16 * (n - i - 1) + x1 * 16 * (i + 1)) / n, (y0 * 16 * (n - i - 1) + y1 * 16 * (i + 1)) / n, w, rgb, al, 0);
}
static void put_dot(int x, int y, int r, u32 rgb) { put_line(x * 16, y * 16, x * 16, y * 16, 2 * r, rgb, 255, 0); }

/* ---- the pockets ---- */
typedef struct { short x, y, w, h; } tile_t;
#ifdef G100_MODEL
static const tile_t TILE[GATE_TABS] = { { 496, 182, 213, 192 }, { 723, 182, 213, 192 }, { 496, 458, 213, 75 }, { 723, 458, 213, 75 } };
static const u8 THING[GATE_TABS] = { 0, 1, 3, 4 };   /* of the five in GATESKIN.BIN: the one for films it has no use for */
static const u8 TO[4][GATE_TABS] = { { 0, 1, 0, 1 }, { 2, 3, 2, 3 }, { 0, 0, 2, 2 }, { 1, 1, 3, 3 } };      /* up, down, left, right */
#else
static const tile_t TILE[GATE_TABS] = { { 496, 182, 213, 192 }, { 723, 140, 213, 75 }, { 723, 299, 213, 75 }, { 496, 458, 213, 75 }, { 723, 458, 213, 75 } };
static const u8 THING[GATE_TABS] = { 0, 1, 2, 3, 4 };
static const u8 TO[4][GATE_TABS] = { { 0, 1, 1, 0, 2 }, { 3, 2, 4, 3, 4 }, { 0, 0, 0, 3, 3 }, { 1, 1, 2, 4, 4 } };
#endif
static const tile_t ROOM = { 496, 130, 440, 408 };
#define TALL(i) (TILE[i].h > 100)
enum { ROW_Y = 174, ROW_X0 = 526, ROW_X1 = 922, KEY_X = 24, KEY_Y = 552, KEY_W = 844, KEY_H = 72, KEY_C = 588, KEY_SX = 88, KEY_SW = 590 };
static FAST int out_of(int x, int y, const thing *t, int r)      /* how far outside the pocket, 1/16 px; only its lower corners are round */
{
    int dx = x < t->x ? t->x - x : x >= t->x + t->w ? x - t->x - t->w + 1 : 0, dy = y < t->y ? t->y - y : y >= t->y + t->h ? y - t->y - t->h + 1 : 0;
    int cx = x < t->x + r ? t->x + r - x : x >= t->x + t->w - r ? x - (t->x + t->w - r) + 1 : 0, cy = y >= t->y + t->h - r ? y - (t->y + t->h - r) + 1 : 0;
    if (cx && cy) { int d = g_isqrt((u32)(cx * cx + cy * cy) * 256) - r * 16; return d > 0 ? d : 0; }
    return dx && dy ? g_isqrt((u32)(dx * dx + dy * dy) * 256) : 16 * (dx + dy);
}
static void pocket_way(const thing *t, int d, int top, int w)      /* down, along the foot and up again, d px from the edge */
{
    int r = skin->lap_r * 10, x0 = (t->x + d) * 16, x1 = (t->x + t->w - d) * 16, y0 = (t->y + top) * 16, y1 = (t->y + t->h - d) * 16, x = x0, y = y1 - r; dash_at = 0; stroke(x0, y0, x0, y1 - r, w, 255);
    for (int i = 1; i <= 4; i++) { int u = x0 + r - r * CAM_COS[i * 4] / 1024, v = y1 - r + r * CAM_COS[(i * 4 + 48) & 63] / 1024; stroke(x, y, u, v, w, 255); x = u; y = v; }
    stroke(x0 + r, y1, x1 - r, y1, w, 255); x = x1 - r; y = y1;
    for (int i = 1; i <= 4; i++) { int u = x1 - r + r * CAM_COS[(i * 4 + 48) & 63] / 1024, v = y1 - r + r * CAM_COS[i * 4] / 1024; stroke(x, y, u, v, w, 255); x = u; y = v; }
    stroke(x1, y1 - r, x1, y0, w, 255);
}
static void mouth_way(const thing *t, int d, int w) { dash_at = 0; stroke((t->x + (d > 2 ? d : 0)) * 16, (t->y + d) * 16, (t->x + t->w - (d > 2 ? d : 0)) * 16, (t->y + d) * 16, w, 255); }
static void dashes(int on, int off) { dash_on = on; dash_off = off; }
static FAST void show_pocket(const thing *t)
{
    int r = skin->lap_r, y0 = MAX(t->at.y0, ty0), y1 = MIN(t->at.y1, ty1), x0 = MAX(t->at.x0, tx0), x1 = MIN(t->at.x1, tx1), X1 = t->x + t->w, Y1 = t->y + t->h; u32 c = skin->lap, cloth = glass(c >> 8, MIN(255, (c & 255) * (256 + (u32)t->a) >> 8));
    for (int y = y0; y < y1; y++) {
        u32 *d = band_row(y); int mid = y >= t->y && y < Y1 - r;
        for (int x = x0; x < x1; x++) {
            if (mid && x >= t->x && x < X1) { d[x] = lay(d[x], cloth); continue; }
            int e = out_of(x, y, t, r), s = out_of(x, y - 2, t, r); if (e < 16) d[x] = lay(d[x], e ? dim(cloth, (u32)(16 - e) * 16) : cloth);
            if (e && s < 160) { int k = 160 - s; d[x] = lay(d[x], (u32)(k * k * (e < 16 ? e : 16) / 16 * 104 / 25600)); }
        }
    }
    spent += (u32)((x1 - x0) * (y1 - y0)) * 12u;
    if (tx0 > t->x + 18 && tx1 < X1 - 18 && ty0 > t->y + 18 && ty1 < Y1 - 18) return;      /* no seam here */
    int k = g_style;
    if (k == BAG_LIME || k == BAG_RED || k == BAG_LEATHER) wash(t->x, t->y, X1, t->y + 1, glass(k == BAG_LEATHER ? 0xFFDCB4 : 0xFFFFFF, k == BAG_LEATHER ? 128 : 76));
    if (k == BAG_RED) { if (on_plane(t)) { dashes(112, 64); pocket_way(t, 6, 10, 38); stamp(0, 178, BARE, 0); } if (on_plane(t)) { pocket_way(t, 6, 10, 29); stamp(0xD2222A, 255, BARE, 0); } }
    if (k == BAG_LEATHER) { if (on_plane(t)) { dashes(112, 72); mouth_way(t, 9, 48); pocket_way(t, 6, 16, 48); stamp(0x3C1002, 153, BARE, 0); } if (on_plane(t)) { mouth_way(t, 9, 32); pocket_way(t, 6, 16, 32); stamp(0xF6E3C4, 255, BARE, 0); } }
    if (k == BAG_NYLON) { wash(t->x, t->y, X1, t->y + 8, glass(0x0A0B0C, 140)); for (int i = 0; i < 2; i++) wash(i ? X1 - 8 : t->x + 3, t->y + 10, i ? X1 - 3 : t->x + 8, t->y + 23, solid(0x8D9190)); if (on_plane(t)) { dashes(80, 56); pocket_way(t, 6, 14, 22); stamp(0xDCE0E0, 140, BARE, 0); } }
    if (k == BAG_DOT) { u32 p = solid(0x8F93B8); for (int i = 0; i < t->w; i += 6) { wash(t->x + i, t->y, t->x + i + 2, t->y + 2, p); wash(t->x + i, Y1 - 2, t->x + i + 2, Y1, p); } for (int i = 6; i < t->h; i += 6) { wash(t->x, t->y + i, t->x + 2, t->y + i + 2, p); wash(X1 - 2, t->y + i, X1, t->y + i + 2, p); } }
    if (k == BAG_SATIN) {
        wash(t->x, t->y, X1, t->y + 2, solid(0xFFF6EE)); if (on_plane(t)) { pocket_way(t, 4, 6, 19); stamp(0xC48060, 230, BARE, 0); }
        for (int p = 0; p < 2; p++) if (on_plane(t)) { for (int i = 0; i < 2; i++) blob((i ? X1 - 4 : t->x + 4) * 16 + (p ? 0 : 10), t->y * 16 + (p ? 16 : 32), p ? 74 : 80, 255); stamp(p ? 0xFBF6EF : 0x501E1E, p ? 255 : 102, BARE, 0); }
    }
    if (k == BAG_STRAW && on_plane(t)) { dashes(96, 64); mouth_way(t, 8, 35); pocket_way(t, 6, 16, 35); stamp(0x2A5590, 255, BARE, 0); }
    if (k == BAG_CAKE) { int n = (t->w * 2 - 18) / 25, g = (t->w - 9) * 16 / n; for (int p = 0; p < 3; p++) if (on_plane(t)) { for (int i = 0; i <= n; i++) blob((t->x + 5) * 16 + g * i, (t->y + 2) * 16 + (p ? p > 1 ? -19 : 0 : 38), p ? p > 1 ? 72 : 100 : 104, 255); stamp(p ? p > 1 ? 0xFFFFFF : 0xF1EADF : 0x464614, p ? 255 : 89, BARE, 0); } }
    dash_on = dash_off = 0;
}
static void put_pocket(const tile_t *p, int lit_) { thing *t = put(T_POCKET, p->x - 12, p->y - 9, p->x + p->w + 12, p->y + p->h + 14); t->x = p->x; t->y = p->y; t->w = p->w; t->h = p->h; t->a = lit_; }
static void put_object(int i, int cx, int mouth, int k, int up)      /* k: 1/100 of its own size; up: how far it looks out more */
{
    const sk_head *s = sk(); i = THING[i]; if (!s || !s->obj[i].w) return;
    int w = s->obj[i].w * k / 100, h = s->obj[i].h * k / 100, y = mouth - h * 84 / 100 - up; thing *t = put(T_OBJECT, cx - w / 2 - 1, y - 1, cx + w / 2 + 2, mouth + 2);
    t->x = (short)((cx - w / 2) * 16); t->y = (short)(y * 16); t->w = (short)(w * 16); t->h = (short)(h * 16); t->a = i;
}

/* ---- the key at the foot ---- */
static FAST u32 key_dot(const sk_head *s, int x, int y)
{
    int l = s->key_l, m = s->key_m, W = l + m, u = x; if (x < 0 || x >= KEY_W || y < 0 || y >= KEY_H) return 0;
    if (x >= KEY_W - l) u = KEY_W - 1 - x; else if (x >= l) { int a = (x - l) / m, b = (x - l) % m; u = l + (a & 1 ? m - 1 - b : b); }
    const u8 *b = (const u8 *)s; int i = y * ((W + 1) & ~1) + u; u8 v = b[s->key_pix + (u32)(i >> 1)]; return ((const u32 *)(b + s->key_pal))[i & 1 ? v >> 4 : v & 15];
}
static FAST void show_key(const thing *t)
{
    const sk_head *s = sk(); int y0 = MAX(t->at.y0, ty0), y1 = MIN(t->at.y1, ty1), x0 = MAX(t->at.x0, tx0), x1 = MIN(t->at.x1, tx1); spent += (u32)((x1 - x0) * (y1 - y0)) * 60u;
    if (!s) { thing k = { .x = KEY_X, .y = KEY_Y, .w = KEY_W, .h = KEY_H }; u32 c = solid(skin->key); for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) if (out_of(x, y, &k, 10) < 8) band_row(y)[x] = c; return; }
    for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) {
        u32 *d = band_row(y) + x, c = key_dot(s, x - KEY_X, y - KEY_Y);
        if ((c & 255) < 255) { u32 a = 0; for (int i = 1; i <= 9; i += 2) a += key_dot(s, x - KEY_X, y - KEY_Y - i) & 255; for (int i = -4; i <= 4; i += 8) a += key_dot(s, x - KEY_X + i, y - KEY_Y - 3) & 255; if (a) *d = lay(*d, a * 102 / (7 * 255)); }
        if (c) *d = lay(*d, c);
    }
}
static void show_menu_thing(const thing *t)
{
    switch (t->kind) {
    case T_CAMERA: show_camera(t); return;
    case T_POCKET: show_pocket(t); return;
    case T_KEY: show_key(t); return;
    case T_SHOT: show_shot(t); return;
    case T_OBJECT: { const sk_pic *p = &sk()->obj[t->a]; sprite s = sk_sprite(p->pal, p->pix, p->w, p->h); int was = ty1; if (ty1 > t->at.y1) ty1 = t->at.y1; if (ty1 > ty0) paste(&s, t->x, t->y, t->w, t->h, 255, 0); ty1 = was; return; }
    case T_ROUND:                                    /* no film: only the place for a box */
        for (int p = 0; p < 2; p++) if (on_plane(t)) { int a = t->x * 16 + 16, b = t->y * 16 + 16, c = (t->x + t->w) * 16 - 16, d = (t->y + t->h) * 16 - 16, w = p ? 24 : 56; stroke(a, b, c, b, w, 255); stroke(c, b, c, d, w, 255); stroke(c, d, a, d, w, 255); stroke(a, d, a, b, w, 255); stamp(p ? WHITE : 0, (p ? 255u : 102u) * t->al / 255, BARE, 0); }
    }
}

/* ---- what the camera says, and the two states of the menu ---- */
static void call_out(const char *name, const char *v, int x, int low, int tx, int ty)      /* a word with its value, and the line to where it belongs */
{
    u32 c = skin->hi; int wn = say_w(name, 19), wv = say_w(v, 30), w = MAX(wn, wv);
    if (low) { inked(name, 19, x, 468, skin->ink, 214); inked(v, 30, x + wn + 10, 469, skin->ink, 255); if (low > 1) return; put_way(tx, ty, tx, 438, 26, c, 242); put_dot(tx, ty, 54, c); return; }
    inked(name, 19, x, 91, skin->ink, 214); inked(v, 30, x, 120, skin->ink, 255);
    put_way(x, 128, x + w, 128, 26, c, 242); put_way(clampi(tx, x, x + w), 128, tx, ty, 26, c, 242); put_dot(tx, ty, 54, c);
}
static void put_hub(void)
{
    char b[48]; int en = !q_zh();
    for (int i = 0; i < GATE_TABS; i++) put_object(i, TILE[i].x + TILE[i].w / 2, TILE[i].y, 100, up_[i] >> 5);
    for (int i = 0; i < GATE_TABS; i++) {
        const gate_tab *g = &gate_tabs[i]; int on = up_[i], big = TALL(i), cx = TILE[i].x + TILE[i].w / 2, y = TILE[i].y + (big ? 52 : 35), px = (big ? 32 : 27) + ((big ? 4 : 3) * on >> 8), k = 0; put_pocket(&TILE[i], on);
        inked(g->title[en], px, cx - say_w(g->title[en], px) / 2, y, on > 128 ? skin->hi : skin->ink, 255);
        for (int j = 0; j <= g->n && k < (big ? 4 : 1); j++) {      /* what has been changed in it */
            const gate_row *r = j < g->n ? &g->rows[j] : 0; const char *n = 0; b[0] = 0;
            if (!r) { if (k) break; n = i == TAB_ABOUT ? SHOWN_VERSION : i ? T("照原厂", "As built") : T("原样", "As it is"); }
            else if (i == TAB_SHOW) { if (r->k.val == &cfg.theme) { row_text(r, b, sizeof b); n = b; } else continue; }
            else if (!row_moved(r)) continue; else { n = tight(r->label[en]); if (!r->mixer) row_text(r, b, sizeof b); }
            int z = 20, two = n != b && b[0]; while (z > 15 && say_w(n, z) + (two ? say_w(b, z) + 10 : 0) > TILE[i].w - 26) z--;
            int wn = say_w(n, z), x = cx - (wn + (two ? say_w(b, z) + 10 : 0)) / 2, Y = y + (big ? 40 + k * 30 : 27); inked(n, z, x, Y, skin->ink, 219); if (two) inked(b, z, x + wn + 10, Y, skin->hi, 255);
            k++;
        }
    }
    put_camera();
    if (cam_turn == 1024) call_out(T("胶片", "Film"), name_of(now_id()), 40, 0, 40 + 221 * 10 / 29, 142 + 338 * 10 / 29);      /* with it the picture on the screen is seen */
    if (!cam_turn) {
#if CAMERA_COUNTS
    fmt_int(b, (int)g100d_shutter_count()); call_out(T("快门次数", "Shutter count"), b, 40, 0, 40 + 240 * 10 / 29, 142 + 140 * 10 / 29);
    call_out(T("镜头", "Lens"), g100d_lens_on() ? T("已装", "On") : T("未识别", "None seen"), 322, 0, 40 + 877 * 10 / 29, 142 + 432 * 10 / 29);
#else                                                /* the film lies where a film lies: behind the lens */
    call_out(T("胶片", "Film"), name_of(now_id()), 40, 0, 40 + 560 * 10 / 29, 142 + 440 * 10 / 29);
#endif
    }
    int v = g100d_battery_percent(); b[0] = 0; if (v > 0) { fmt_int(b, v); s_cat(b, "%"); } call_out(T("电量", "Battery"), v > 0 ? b : T("外接电源", "Mains"), 40, cam_turn ? 2 : 1, 40 + 184 * 10 / 29, 142 + 716 * 10 / 29);
#ifdef G100_MODEL
    const char *s = gate_side ? g100_open_key ? T("Fn1 看正面", "Fn1: the front") : T("Fn4 看正面", "Fn4: the front") : g100_open_key ? T("Fn1 看背面", "Fn1: the back") : T("Fn4 看背面", "Fn4: the back");
#else
    const char *s = gate_side ? T("前拨轮看正面", "Front dial: the front") : T("前拨轮看背面", "Front dial: the back");
#endif
    int x = 446 - say_w(s, 19); inked(s, 19, x, 468, skin->ink, 214); thing *t = put(T_CAMERA, x - 48, 451, x - 8, 473); t->how = C_ROUND; t->b = 1024;
}
static void put_hand(int x, int y) { put_charm(x * 16, y * 16, skin->big * 16, 255, 1); }
static void put_plate(void)
{
    static const u8 END[BAG_N] = { 30, 36, 30, 40, 48, 32, 56, 30 }; char b[32]; int x = KEY_X + 96; put_hand(KEY_X + 52, KEY_C);
    x += on_key(CAMERA_NAME, 30, x, KEY_C + 11, skin->on, 255) + 34; b[0] = 0; s_cat(s_cat(b, T("固件 ", "Firmware ")), CAMERA_FIRMWARE); x += on_key(b, 22, x, KEY_C + 10, skin->on, 219) + 34;
    x += on_key(SHOWN_VERSION, 22, x, KEY_C + 10, skin->on, 219) + 34;
#if CAMERA_COUNTS
    b[0] = 0; s_cat(b, T("开机 ", "Power-ons ")); fmt_int(b + s_len(b), (int)g100d_power_count()); s_cat(b, T(" 次", "")); if (x + say_w(b, 22) < KEY_X + KEY_W - 150) on_key(b, 22, x, KEY_C + 10, skin->on, 219);
#endif
    p_state_text(5, b); if (b[0] && b[0] != '-') on_key(b, 32, KEY_X + KEY_W - END[g_style] - say_w(b, 32), KEY_C + 12, skin->on, 255);
}
static short opt_x[12]; static int opt_from, opt_to;    /* the choices on the key: where each begins */
static int opt_w(const gate_row *r, int from, int to, int px, int gap, int hw) { int w = hw - gap, en = !q_zh(); for (int i = from; i <= to; i++) w += gap + say_w(r->words[en][i], i == *r->k.val ? px + 4 : px); return w; }
static void put_choices(const gate_row *r)
{
    int en = !q_zh(), hw = charm_w(skin->big) + 10, room = KEY_W - 84, px = 24, gap = 32, v = *r->k.val; opt_from = r->k.lo; opt_to = r->k.hi;
    while (opt_w(r, opt_from, opt_to, px, gap, hw) > room) { if (gap > 16) gap -= 2; else if (px > 17) px--; else if (opt_to > v + 1 || opt_from >= v) opt_to--; else opt_from++; }      /* smaller, then only those next to the chosen one */
    int x = KEY_X + 42;
    for (int i = opt_from; i <= opt_to; i++) {
        int on = i == v, p = on ? px + 4 : px; if (on) { put_hand(x + hw / 2 - 5, KEY_C); x += hw; }
        opt_x[i - opt_from] = (short)(on ? x - hw : x); x += on_key(r->words[en][i], p, x, KEY_C + p * 36 / 100, on && row_moved(r) ? skin->val : skin->on, on ? 255 : 209) + gap;
    }
    opt_x[opt_to - opt_from + 1] = (short)x;
}
static int scaled(const gate_row *r) { return mix || (r->k.val && !r->words[0]); }
static void put_control(void)                        /* what belongs to the chosen row */
{
    static const u8 END[BAG_N] = { 26, 32, 26, 34, 40, 28, 50, 26 }; const gate_row *r = row(); knob k = mix ? mix_knob(mix_at, mix_hue) : r->k; gate_row m = { .k = k }; char b[48]; int id = mix ? 90 + mix_at * 2 + mix_hue : tab * 10 + row_at[tab];
    row_text(mix ? &m : r, b, sizeof b); if (!scaled(r)) { tape = tape_to; tape_row = id; }
    if (scaled(r)) {
        int n = steps(&k) - 1, big = MAX(1, n / 60); tape_to = step_of(&k, *k.val) * 256 / big; if (tape_row != id) { tape_row = id; tape = tape_to; }
        put_scale(&k, KEY_SX, KEY_SW, KEY_C + 15, 1, mix ? COLOUR[mix_at] : 0); put_hand(KEY_SX + KEY_SW * (tape >> 4) / MAX(1, n * 16 / big), KEY_C);
        int px = fit(b, 42, 20, 150); on_key(b, px, KEY_X + KEY_W - END[g_style] - say_w(b, px), KEY_C + 15, dialing || *k.val != preset_of(&k) ? skin->val : skin->on, 255); return;
    }
    if (r->k.val == &gate_shutter) {                 /* its names are on the card, one at a time */
        int px = fit(b, 32, 20, KEY_W - 260), w = say_w(b, px), x = KEY_X + KEY_W / 2; put_hand(KEY_X + 52, KEY_C); on_key(b, px, x - w / 2, KEY_C + 11, *k.val ? skin->val : skin->on, 255);
        for (int d = -1; d < 2; d += 2) for (int e = -1; e < 2; e += 2) put_line((x + d * (w / 2 + 34)) * 16, KEY_C * 16, (x + d * (w / 2 + 26)) * 16, (KEY_C + e * 9) * 16, 48, skin->on, 200, 0);
        return;
    }
    if (r->k.val && r->words[0]) { put_choices(r); return; }
    const char *s = r->mixer == 2 ? rec_set() ? T("已套用一种，按 SET 打开", "One is set. SET opens them") : T("按 SET 打开八种拍法", "SET opens the eight recipes") : r->mixer ? T("按 SET 打开八种颜色", "SET opens the eight colours") : r->act ? sure ? T("再按一次 SET，就恢复", "SET once more to reset") : T("按 SET 恢复", "SET resets everything") : b;
    int big = is_number(s), px = fit(s, big ? 42 : 30, 18, KEY_W - 240); put_hand(r->act && sure ? KEY_X + KEY_W - 52 : KEY_X + 52, KEY_C); on_key(s, px, KEY_X + KEY_W / 2 - say_w(s, px) / 2, KEY_C + (big ? 15 : 11), r->act && sure ? skin->val : skin->on, 255);
}
#include "gate_recipes.inc"
static const u8 HAND[BAG_N] = { 22, 20, 22, 16, 20, 24, 26, 16 };     /* beside the chosen row */
static void put_room(void)
{
    int en = !q_zh(), n = row_n(), part = row_part(); char b[128]; const char *s;
    for (int i = 0; i < GATE_TABS; i++) put_object(i, 540 + 88 * i, ROOM.y, i ? 78 : 56, (up_[i] >> 4) - 8);
    put_pocket(&ROOM, 256);
    if (les) { put_lesson(); if (les == 1) put_charm((ROW_X0 - 17) * 16, (ROW_Y + row_p() * row_pos / 256 - 9) * 16, HAND[g_style] * 16, 255, 1); return; }
    put_camera();
    if (mix) {
        int x = 40 + inked(s = T("分色", "Eight colours"), 40, 40, 118, skin->ink, 255) + 30;
        for (int i = 0; i < 2; i++) x += inked(i ? T("色相", "Hue") : T("饱和", "Colour"), i == mix_hue ? 28 : 24, x, 116, i == mix_hue ? skin->hi : skin->ink, i == mix_hue ? 255 : 214) + 26;
    } else inked(gate_tabs[tab].title[en], 44, 40, 118, skin->ink, 255);
#ifdef G100_MODEL
    const char *how = g100_open_key ? T("左右键改数值。Fn1 换饱和、色相。", "Left and right change it. Fn1 switches colour and hue.") : T("左右键改数值。Fn4 换饱和、色相。", "Left and right change it. Fn4 switches colour and hue.");
#else
    const char *how = T("左右键改数值。前拨轮换饱和、色相。", "Left and right change it. The front dial switches colour and hue.");
#endif
    s = say_until ? say : mix ? how : row()->help[en];
    for (int i = 0, px = en ? 19 : 21; i < 3 && *s; i++) { const char *e = take_line(s, px, 424, b); if (e == s) break; s = e; inked(b, px, 40, (en ? 456 : 460) + i * (en ? 25 : 28), say_until ? skin->hi : skin->ink, 235); }
    for (int i = 0; i < n; i++) {
        const gate_row *r = mix ? 0 : &gate_tabs[tab].rows[i]; int k = 256 - ABS(i * 256 - row_pos), y = ROW_Y + row_p() * i, x = ROW_X0 + (mix ? 20 : 0), live = mix || row_live(r), moved_; if (k < 0) k = 0;
        u32 al = (u32)((live ? 255 : 120) * (226 + (29 * k >> 8)) >> 8);
        if (mix) { knob q = mix_knob(i, mix_hue); gate_row t = { .k = q }; row_text(&t, b, sizeof b); moved_ = *q.val != 0; put_fill(x - 21, y - 20, x - 11, y + 4, skin->ink, 128); put_fill(x - 20, y - 19, x - 12, y + 3, COLOUR[i], 255); } else { row_text(r, b, sizeof b); moved_ = row_moved(r); }
        const char *name = mix ? en ? COLOUR_EN[i] : COLOUR_ZH[i] : r->label[en]; int vp = fit(b, 24, 16, 190), w = b[0] ? say_w(b, vp) : 0, px = fit(name, 25 + (3 * k >> 8), 16, ROW_X1 - x - ((w + 18) * (256 - k) >> 8));
        inked(name, px, x, y, skin->ink, al); if (k < 250 && w) inked(b, vp, ROW_X1 - w, y, moved_ ? skin->hi : skin->ink, al * (u32)(256 - k) >> 8);
    }
    int y = ROW_Y + row_p() * row_pos / 256 - 9;
    put_charm((ROW_X0 - 17) * 16, y * 16, HAND[g_style] * 16, 255, 1);
    if (PARTS[part].back * 1024 != cam_turn) return;
    int x0 = 40 + PARTS[part].x * 10 / 29, y0 = 142 + PARTS[part].y * 10 / 29, x1 = MAX(x0 + 6, MIN(x0 + ABS(y - y0), 474)); u32 c = g_style >= BAG_SATIN && g_style <= BAG_CAKE ? 0xFFFFFF : 0;
    int ym = MIN(y, 430);                            /* beside the explanation it goes straight down */
    for (int i = 0; i < 2; i++) { int w = i ? 32 : 64; u32 col = i ? skin->hi : c, al = i ? 255 : 128; put_way(x0, y0, x1, ym, w, col, al); if (y > ym) put_way(x1, ym, x1, y, w, col, al); put_way(x1, y, 500, y, w, col, al); }
    put_dot(x0, y0, 67, skin->hi);
}
static void scene_menu(void)
{
    if (peek) {                                      /* the picture, and the value on its lower edge */
        const gate_row *r = row(); knob k = mix ? mix_knob(mix_at, mix_hue) : r->k; gate_row m = { .k = k }; char b[48]; row_text(mix ? &m : r, b, sizeof b); const char *name = mix ? q_zh() ? COLOUR_ZH[mix_at] : COLOUR_EN[mix_at] : tight(r->label[!q_zh()]); int x = MIDDLE;
        if (scaled(r)) { int n = steps(&k) - 1; put_scale(&k, SCALE_X, SCALE_W, FOOT, 0, mix ? COLOUR[mix_at] : 0); x = SCALE_X + SCALE_W * step_of(&k, *k.val) / MAX(1, n); put_charm(x * 16, (FOOT - 15) * 16, skin->needle * 16, 255, 1); }
        put_flag(x, name, b, k.val && *k.val != preset_of(&k) && !mix ? skin->lit : WHITE, 255); tape = tape_to; return;
    }
    if (hub) put_hub(); else put_room();
    put(T_KEY, KEY_X - 7, KEY_Y - 2, KEY_X + KEY_W + 8, KEY_Y + KEY_H + 12);
    if (hub) put_plate(); else if (les) put_lesson_key(); else put_control();
    if (now_id() && rest_id) put_box_(B_REST, rest_front, rest_id, HOME_X * 16, HOME_Y * 16, BOX_R_W * 16, BOX_R_H * 16, 255);
}

/* ---- the keys ---- */
static void menu_step(int d, int wrap)
{
    knob k = mix ? mix_knob(mix_at, mix_hue) : row()->k; if (!k.val || (!mix && !row_live(row()))) return;
    u32 t = p_ticks(); turned = t - turned_at < 160 ? turned + 1 : 0; turned_at = t;
    int st = k.step ? k.step : 1, v = *k.val;
    if ((k.hi - k.lo) / st > 200) d *= turned > 40 ? 100 : turned > 12 ? 10 : 1;      /* a long way: faster while it is held */
    v = wrap && v >= k.hi ? k.lo : clampi(v + d * st, k.lo, k.hi);
    if (v == *k.val) return;
    say_until = 0; turn(&k, v);
}
static void menu_open_pocket(int i, int at)
{
    tab = i; if (at >= 0) row_at[i] = at;
    les = hub = mix = dialing = flip = 0; sure = 0; say_until = 0; menu_settle();
}
static void menu_to_hub(void) { hub = 1; les = mix = dialing = flip = 0; sure = 0; say_until = 0; cam_turn = gate_side * 1024; }
static void menu_page(int d) { dialing = flip = 0; sure = 0; say_until = 0; if (mix) { mix_hue = !mix_hue; return; } tab = (tab + d + GATE_TABS) % GATE_TABS; menu_settle(); }
static void menu_row(int d)
{
    int *at = mix ? &mix_at : &row_at[tab], n = row_n();
    *at = (*at + d + n) % n; dialing = flip = 0; sure = 0; say_until = 0;
}
static void menu_set(void)
{
    const gate_row *r = row();
    if (mix) { dialing = !dialing; return; }
    if (r->mixer == 2) { les_open(1); return; }
    if (r->mixer) { mix = 1; mix_at = mix_hue = 0; say_until = 0; menu_settle(); return; }
    if (r->act) {
        if (!sure) { sure = (p_ticks() + 4000) | 1u; return; }
        sure = 0; r->act(0); gal_g = 0; gal_locate(now_id()); return;
    }
    if (r->words[0]) menu_step(1, 1); else if (r->k.val) dialing = !dialing;
}
static void menu_reset(void)                         /* the look of the picture has a clear default, the rest stays as it is */
{
    knob k = mix ? mix_knob(mix_at, mix_hue) : row()->k; if ((!mix && tab) || !k.val) return;
    int v = preset_of(&k); if (*k.val != v) turn(&k, v);
}
static void menu_peek_keys(u32 k) { if (k & (K_LEFT | K_REAR_PREV)) menu_step(-1, 0); if (k & (K_RIGHT | K_REAR_NEXT)) menu_step(1, 0); }
static void menu_keys(u32 k)
{
    if (sure && (int)(p_ticks() - sure) >= 0) sure = 0;
    if (hub) {
        say_until = 0;
        if (k & K_FN2) { open_panel(); return; }
        if (k & K_MENU) { menu_open_pocket(tab, -1); return; }
        if (k & K_UP) tab = TO[0][tab];
        if (k & K_DOWN) tab = TO[1][tab];
        if (k & K_LEFT) tab = TO[2][tab];
        if (k & K_RIGHT) tab = TO[3][tab];
        if (k & K_REAR_PREV) tab = (tab + GATE_TABS - 1) % GATE_TABS;
        if (k & K_REAR_NEXT) tab = (tab + 1) % GATE_TABS;
        if (k & (K_GROUP_PREV | K_GROUP_NEXT)) cam_round();
        return;
    }
    if (les) { les_keys(k); return; }
    if (k & K_FN2) { if (dialing) dialing = 0; else if (sure) sure = 0; else if (mix) { mix = 0; menu_settle(); } else menu_to_hub(); return; }
    if (k & K_MENU) menu_set();
    if (k & K_FN1) menu_reset();
    if (k & (K_GROUP_PREV | K_GROUP_NEXT)) menu_page(k & K_GROUP_NEXT ? 1 : -1);
    if (k & (K_UP | K_DOWN)) menu_row(k & K_UP ? -1 : 1);
    if (k & (K_REAR_PREV | K_REAR_NEXT)) { int d = k & K_REAR_PREV ? -1 : 1; if (dialing) menu_step(d, 0); else menu_row(d); }
    if (k & K_LEFT) menu_step(-1, 0);
    if (k & K_RIGHT) menu_step(1, 0);
}
static void key_finger(int x)                        /* on the scale, or on a choice */
{
    const gate_row *r = row(); knob k = mix ? mix_knob(mix_at, mix_hue) : r->k; if (!k.val || (!mix && !row_live(r))) return;
    int v; if (scaled(r)) v = at_step(&k, clampi((int)((long long)(x - KEY_SX) * (steps(&k) - 1) * 2 + KEY_SW) / (2 * KEY_SW), 0, steps(&k) - 1));
    else if (k.val != &gate_shutter) { v = opt_from; while (v < opt_to && x >= opt_x[v + 1 - opt_from] - 14) v++; } else return;
    if (v != *k.val) { say_until = 0; turn(&k, v); }
}
static void menu_finger(int x, int y, int state)
{
    if (state == 1) { t_down = 1; t_moved = 0; t_x = t_x0 = x; t_y = t_y0 = y; if (!hub && !les && y >= KEY_Y - 6 && x < KEY_X + KEY_W && (mix || row()->k.val)) { t_moved = 3; key_finger(x); if (row()->k.val == &gate_shutter && !mix) { t_moved = 2; menu_step(x < KEY_X + KEY_W / 2 ? -1 : 1, 0); } } return; }
    if (!t_down) return;
    if (state == 3) {
        if (t_moved == 3) { key_finger(x); return; }
        if (t_moved < 2 && ABS(x - t_x0) >= 70 && ABS(x - t_x0) > 2 * ABS(y - t_y0) && !hub) { if (les) les_go(x < t_x0 ? 1 : -1); else menu_page(x < t_x0 ? 1 : -1); t_moved = 2; }
        else if (!t_moved && (ABS(x - t_x0) > 24 || ABS(y - t_y0) > 24)) t_moved = 1;
        return;
    }
    t_down = 0; if (t_moved > 1 || (t_moved && hub)) return;
    if (x >= HOME_X - 16 && y >= HOME_Y - 12) { open_panel(); return; }      /* the box: back to the films */
    if (hub) {
        for (int i = 0; i < GATE_TABS; i++) if (x >= TILE[i].x - 6 && x < TILE[i].x + TILE[i].w + 6 && y >= TILE[i].y - (TALL(i) ? 112 : 70) && y < TILE[i].y + TILE[i].h + 6) { menu_open_pocket(i, -1); return; }
        if (x >= 470) return;
        if (y >= 142) { if (y < 500) cam_round(); return; }
#if CAMERA_COUNTS
        if (!gate_side) { if (x < 200) menu_open_pocket(TAB_ABOUT, 1); else menu_open_pocket(1, 2); return; }      /* the count, the lens: to their row */
#endif
        open_panel(); return;                        /* the film: to the films */
    }
    if (les) { les_finger(x, y); return; }
    if (y >= KEY_Y - 6) { if (x < KEY_X + KEY_W && (row()->act || row()->mixer)) menu_set(); return; }
    if (x < 470 && y >= 142 && y < 438) { cam_round(); return; }
    if (x < 470) { if (mix && y < 130) { mix_hue = !mix_hue; return; } if (mix) { mix = 0; menu_settle(); } else menu_to_hub(); return; }
    if (y < ROOM.y && !mix) { int i = clampi((x - 496) / 88, 0, GATE_TABS - 1); if (i != tab) menu_page(i - tab); return; }
    int i = (y - ROW_Y + 34) / row_p(), n = row_n(), *at = mix ? &mix_at : &row_at[tab]; if (y < ROW_Y - 34 || i >= n) return;
    int was = *at; *at = i; if (was != i) { dialing = flip = 0; sure = 0; say_until = 0; if (!mix && row()->mixer) menu_set(); return; }
    if (!mix && (row()->words[0] || row()->act || row()->mixer)) menu_set();
}
