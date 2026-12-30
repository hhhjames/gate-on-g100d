/* The Gate Full-Screen Studio Menu: five tabs, at most eight rows each (zero scrolling), paired with an exact 3:2
 * live-view preview cutout on the right so every LUT, WB, tone curve, 8-colour mix and cinema frame updates in real
 * time right beside your controls. Holding DISP clears the whole screen for an unobstructed full-screen live preview.
 *
 *   rear dial, up / down      next row                     front dial   next page
 *   left / right              change the value             Fn1          this row back to its default (pictures only)
 *   SET                       switch, or turn a number with the rear dial until SET is pressed again
 *   Fn2                       one level back               DISP         back to the films; held: full-screen live view
 *   PLAY, tap preview cutout  done */
enum { M_X = 42, M_END = 572, M_W = 584, M_TOP = 84, M_ROW = 56, M_ROWS = 8, M_SHADE = 244, M_SAT = 412, M_TAB_STEP = 108 };
enum { VP_X = 608, VP_Y = 104, VP_W = 320, VP_H = 213 };              /* exact 3:2 live-view preview cutout (alpha = 0!) */
enum { Y_TABS, Y_LABEL = Y_TABS + GATE_TABS + 1, Y_VALUE = Y_LABEL + M_ROWS, Y_HUE = Y_VALUE + M_ROWS,
       Y_HELP = Y_HUE + M_ROWS, Y_LIVE, Y_CARD, Y_FOOT, Y_N };
_Static_assert(Y_N <= ZONES && (int)Z_N <= ZONES, "zones");
static int tab, row_at[GATE_TABS], mix, mix_at, mix_hue, dialing;
static u32 sure;                                     /* SET was pressed once on a row that asks twice */
static u32 turned_at; static int turned;             /* clicks in quick succession */

static const char *const COLOUR_ZH[8] = { "红", "橙（肤色）", "黄", "绿", "青", "蓝", "紫", "品红" }, *const COLOUR_EN[8] = { "Red", "Orange, skin", "Yellow", "Green", "Cyan", "Blue", "Violet", "Magenta" };
static const u32 COLOUR[8] = { 0xE83434, 0xF08C3C, 0xF0D43C, 0x50BE50, 0x3CC8C8, 0x466EEB, 0x965AE6, 0xE146BE };
static const gate_row *row(void) { return &gate_tabs[tab].rows[row_at[tab]]; }
static knob mix_knob(int i, int hue) { knob k = { hue ? &cfg.cm_h0 + i : &cfg.cm_s0 + i, hue ? -24 : -100, hue ? 24 : 100, hue ? 1 : 5, hue ? 0 : "%", relook }; return k; }
static int row_live(const gate_row *r) { return !r->needs || *r->needs; }
static void menu_enter(void) { mix = dialing = 0; sure = 0; if (tab < 0 || tab >= GATE_TABS) tab = 0; }
static void menu_leave(void) { unpeek(); mix = dialing = 0; sure = 0; say_until = 0; }
static int menu_busy(u32 t) { return sure && (int)(t - sure) >= 0; }

static void row_text(const gate_row *r, char *b, int n)
{
    const char *s = 0; b[0] = 0; int en = !q_zh();
    if (r->act) s = sure ? T("再按一次 SET", "SET again") : T("按 SET", "Press SET");
    else if (r->text) s = r->text(0);
    else if (r->words[en]) s = r->words[en][clampi(*r->k.val, r->k.lo, r->k.hi)];
    else { int v = *r->k.val; if (v < 0) s_cat(b, "−"); else if (v > 0 && r->k.lo < 0) s_cat(b, "+"); fmt_int(b + s_len(b), v < 0 ? -v : v); if (r->k.unit) s_cat(b, r->k.unit); return; }
    int i = 0; for (; s && s[i] && i < n - 1; i++) b[i] = s[i];
    b[i] = 0;
}

/* ---- drawing ---- */
static void ground(int clear)                        /* full-screen themed studio console with transparent 3:2 live cutout */
{
    side_end = 0;
    for (int i = 0; i < GH; i++) shade[i] = clear ? 0 : M_SHADE;
    u32 bg = clear ? 0u : bg_osd(M_SHADE);
    if (clear || g_style == BAG_CLASSIC) {
        if (g_half_y) {
            for (int py = 0; py < GH / 2; py++) {
                u32 *p = osd + py * GSTRIDE;
                if (!clear && py >= VP_Y / 2 && py < (VP_Y + VP_H) / 2) {
                    for (int x = 0; x < VP_X; x++) p[x] = bg;
                    for (int x = VP_X; x < VP_X + VP_W; x++) p[x] = 0u;
                    for (int x = VP_X + VP_W; x < GW; x++) p[x] = bg;
                } else {
                    for (int x = 0; x < GW; x++) p[x] = bg;
                }
            }
        } else {
            for (int y = 0; y < GH; y++) {
                u32 *p = osd + y * GSTRIDE;
                if (!clear && y >= VP_Y && y < VP_Y + VP_H) {
                    for (int x = 0; x < VP_X; x++) p[x] = bg;
                    for (int x = VP_X; x < VP_X + VP_W; x++) p[x] = 0u;       /* 100% clear live sensor + real-time LUT cutout! */
                    for (int x = VP_X + VP_W; x < GW; x++) p[x] = bg;
                } else {
                    for (int x = 0; x < GW; x++) p[x] = bg;
                }
            }
        }
        if (!clear) {
            u32 bd = BORDER, ac = LIME;
            bar(28, 58, GW - 56, 1, bd, 165);
            bar(28, 590, GW - 56, 1, bd, 145);
            bar(590, 78, 1, 496, bd, 95);
            bar(VP_X, 412, VP_W, 1, bd, 125);
            bar(VP_X - 1, VP_Y - 1, VP_W + 2, 1, bd, 225);
            bar(VP_X - 1, VP_Y + VP_H, VP_W + 2, 1, bd, 225);
            bar(VP_X - 1, VP_Y, 1, VP_H, bd, 225);
            bar(VP_X + VP_W, VP_Y, 1, VP_H, bd, 225);
            enum { CL = 14 };
            bar(VP_X - 2, VP_Y - 2, CL, 2, ac, 255); bar(VP_X - 2, VP_Y - 2, 2, CL, ac, 255);
            bar(VP_X + VP_W + 2 - CL, VP_Y - 2, CL, 2, ac, 255); bar(VP_X + VP_W, VP_Y - 2, 2, CL, ac, 255);
            bar(VP_X - 2, VP_Y + VP_H, CL, 2, ac, 255); bar(VP_X - 2, VP_Y + VP_H + 2 - CL, 2, CL, ac, 255);
            bar(VP_X + VP_W + 2 - CL, VP_Y + VP_H, CL, 2, ac, 255); bar(VP_X + VP_W, VP_Y + VP_H + 2 - CL, 2, CL, ac, 255);
            bar(VP_X, 84, 6, 6, ac, 255);
        }
        p_osd_clean(osd, GW, g_half_y ? GH / 2 : GH);
        return;
    }
    /* Tactile 「片门 GATE」 camera-bag themes (Leather / Camera Bag / Dot Matrix / Jewelry Box / Straw Bag / Cake Box) */
    if (g_cur_skin->tile) {
        bag_tile_rect(g_cur_skin->tile, 0, 0, GW, GH, VP_X, VP_Y, VP_X + VP_W, VP_Y + VP_H);
    } else {
        if (g_half_y) {
            for (int py = 0; py < GH / 2; py++) {
                u32 *p = osd + py * GSTRIDE;
                if (py >= VP_Y / 2 && py < (VP_Y + VP_H) / 2) {
                    for (int x = 0; x < VP_X; x++) p[x] = bg;
                    for (int x = VP_X; x < VP_X + VP_W; x++) p[x] = 0u;
                    for (int x = VP_X + VP_W; x < GW; x++) p[x] = bg;
                } else {
                    for (int x = 0; x < GW; x++) p[x] = bg;
                }
            }
        } else {
            for (int y = 0; y < GH; y++) {
                u32 *p = osd + y * GSTRIDE;
                if (y >= VP_Y && y < VP_Y + VP_H) {
                    for (int x = 0; x < VP_X; x++) p[x] = bg;
                    for (int x = VP_X; x < VP_X + VP_W; x++) p[x] = 0u;
                    for (int x = VP_X + VP_W; x < GW; x++) p[x] = bg;
                } else {
                    for (int x = 0; x < GW; x++) p[x] = bg;
                }
            }
        }
        bag_dot_backdrop(VP_X, VP_Y, VP_X + VP_W, VP_Y + VP_H);
    }
    /* Clean flat readable cards matching bg_osd(M_SHADE) so partial text redraws stay 100% bit-identical! */
    wipe(0, 0, GW, 56);                                   /* top studio tab bar */
    wipe(0, 596, GW, 44);                                 /* bottom footer hint bar */
    wipe(8, 76, 576, 472);                                /* left control card */
    wipe(602, 74, 232, 26);                               /* right live-view label pill */
    wipe(596, 326, 348, 222);                             /* right film info & help card */

    u32 bd = BORDER, ac = LIME;
    /* Repeating material trim below top header & above bottom footer */
    if (g_cur_skin->trim) {
        bag_trim_h(g_cur_skin->trim, 0, 56, GW);
        bag_trim_h(g_cur_skin->trim, 0, 596 - g_cur_skin->trim->h, GW);
    } else if (g_style == BAG_DOT) {
        for (int ix = 12; ix < GW - 12; ix += 8) {
            u32 al = ((ix / 8) % 3 == 0) ? 235u : 88u;
            bar(ix, 56, 4, 4, ac, al);
            bar(ix, 590, 4, 4, ac, al);
        }
    }
    /* Crafted theme borders around both cards + live pill + 3:2 live-view cutout */
    bag_frame_rect(8, 76, 576, 472);
    bag_frame_rect(596, 326, 348, 222);
    bar(VP_X, 412, VP_W, 1, bd, 145);
    bar(602, 74, 232, 1, bd, 210); bar(602, 99, 232, 1, bd, 210);
    bar(602, 74, 1, 26, bd, 210); bar(833, 74, 1, 26, bd, 210);
    /* Crisp opaque 2px viewfinder bezel + precision corner L-brackets around the 3:2 live cutout */
    bar(VP_X - 2, VP_Y - 2, VP_W + 4, 2, bd, 255);
    bar(VP_X - 2, VP_Y + VP_H, VP_W + 4, 2, bd, 255);
    bar(VP_X - 2, VP_Y, 2, VP_H, bd, 255);
    bar(VP_X + VP_W, VP_Y, 2, VP_H, bd, 255);
    enum { CL = 16 };
    bar(VP_X - 3, VP_Y - 3, CL, 3, ac, 255); bar(VP_X - 3, VP_Y - 3, 3, CL, ac, 255);
    bar(VP_X + VP_W + 3 - CL, VP_Y - 3, CL, 3, ac, 255); bar(VP_X + VP_W, VP_Y - 3, 3, CL, ac, 255);
    bar(VP_X - 3, VP_Y + VP_H, CL, 3, ac, 255); bar(VP_X - 3, VP_Y + VP_H + 3 - CL, 3, CL, ac, 255);
    bar(VP_X + VP_W + 3 - CL, VP_Y + VP_H, CL, 3, ac, 255); bar(VP_X + VP_W, VP_Y + VP_H + 3 - CL, 3, CL, ac, 255);
    /* Live indicator dot + signature theme emblem in top-right header */
    bar(VP_X + 2, 84, 6, 6, ac, 255);
    bag_draw_here(782, 28);
    p_osd_clean(osd, GW, g_half_y ? GH / 2 : GH);
}
/* one line of text in a box of its own; right: x is its right end. The box stays as wide as the zone. */
static void put_line(const char *s, int px, int x, int w, int y, int right, u32 al, u32 colour)
{
    px = text_fit(s, px, 15, w - 12, FACE_TEXT); int tw = text_w(s, px, FACE_TEXT);
    text_begin(w, 42); text_add(s, px, FACE_TEXT, right ? w - 6 - tw : 6, 30); ink = colour; text_put(right ? x - cov_w + 6 : x - 6, y, al); ink = INK;
}
static void arrows(int x0, int x1, int y, u32 al)    /* left and right of a value that can be changed */
{
    for (int i = 0; i < 7; i++) { bar(x0 - 7 + i, y - i - 1, 1, 2 * i + 2, LIME, al); bar(x1 + 7 - i, y - i - 1, 1, 2 * i + 2, LIME, al); }
}
static const char *take_line(const char *s, int px, int room, char *b)      /* the longest start of s that fits; Latin words stay whole */
{
    const char *best = s; int n = 0;
    for (const char *p = s; *p;) {
        const char *q = p; unsigned c = next_char(&q); int k = (int)(q - s); if (k > 126) break;
        for (int i = 0; i < k; i++) b[i] = s[i];
        b[k] = 0; if (text_w(b, px, FACE_TEXT) > room) break;
        const char *t = q; unsigned d = *t ? next_char(&t) : ' ';
        if (d == ' ' || ((c > 0x2e80 || d > 0x2e80) && d != 0x3002 && d != 0xff0c && d != 0x3001 && d != 0xff1a && d != 0xff09)) { best = q; n = k; }     /* no line begins with closing punctuation */
        p = q;
    }
    b[n] = 0; while (*best == ' ') best++;
    return best;
}
static void draw_help(const char *s, u32 colour)
{
    if (!changed(Y_HELP, key_of(HASH + colour + (u32)cfg.theme * 17u, s))) return;
    int px = q_zh() ? 19 : 18; char b[128];
    text_begin(VP_W, 120);
    for (int i = 0; i < 4 && *s; i++) { const char *e = take_line(s, px, VP_W - 6, b); if (e == s) break; s = e; text_add(b, px, FACE_TEXT, 2, 21 + i * 27); }
    ink = colour; text_put(VP_X, 418, 225); ink = INK;
}
static void draw_studio_right(void)
{
    int en = !q_zh();
    if (changed(Y_LIVE, 1u | (u32)en << 1 | (u32)cfg.theme << 2)) {
        const char *lv = T("取景窗口 · 长按 DISP 全屏", "LIVE · Hold DISP full");
        int px = text_fit(lv, 16, 13, 212, FACE_TEXT);
        text_begin(216, 24); text_add(lv, px, FACE_TEXT, 2, 18); ink = SUB; text_put(VP_X + 12, 75, 220); ink = INK;
        put_line(SHOWN_VERSION, 18, VP_X + VP_W, 130, 8, 1, 215, LIME);
    }
    int id = now_id(); char b[96]; about_values(id, b);
    if (!b[0]) s_cat(b, id ? T("当前胶片与参数实时生效", "Active film & tuning live") : T("原厂直出色彩实时预览", "Original camera colour live"));
    u32 ck = key_of(key_of(HASH + (u32)id * 7u + (u32)cfg.theme * 31u + (u32)en * 3u, name_of(id)), b);
    if (changed(Y_CARD, ck)) {
        put_line(name_of(id), 22, VP_X + 2, 316, 334, 0, 255, INK);
        put_line(b, 16, VP_X + 2, 316, 370, 0, 195, SUB);
    }
}
static void draw_mini_ctl(const gate_row *r, int y, int live)
{
    enum { CX = 312, CW = 56 };
    wipe(CX - 2, y + 16, CW + 4, 24);
    if (!r || r->act || r->text || !r->k.val) return;
    u32 al = live ? 235u : 76u;
    if (r->words[0] && r->k.lo == 0 && r->k.hi == 1 && r->k.val != &cfg.lang && r->k.val != &cfg.rec_limit_off) {
        /* Crisp 34x16 toggle switch (stepped pixel LED cells in Dot Matrix; high-contrast ivory knob on light themes) */
        int on = *r->k.val != 0;
        if (g_style == BAG_DOT) {
            for (int k = 0; k < 5; k++) bar(CX + 10 + k * 7, y + 23, 5, 10, on ? LIME : BORDER, on ? (k >= 2 ? al : 90u) : (live ? 120u : 55u));
        } else {
            u32 knob_col = g_light ? 0xFFFDF8u : (on ? 0x101210u : INK);
            bar(CX + 10, y + 20, 34, 16, on ? LIME : BORDER, on ? al : (live ? 170u : 70u));
            bar(CX + (on ? 29 : 13), y + 22, 12, 12, knob_col, live ? 250u : 110u);
        }
    } else if (!r->words[0]) {
        /* Crisp 56px numeric progress bar anchored at 0 (or lo) */
        int lo = r->k.lo, hi = r->k.hi, v = clampi(*r->k.val, lo, hi);
        if (hi <= lo) return;
        int z = (lo < 0 && hi > 0) ? (0 - lo) * CW / (hi - lo) : 0;
        int p = (v - lo) * CW / (hi - lo);
        int a = p < z ? p : z, b = p < z ? z : p;
        if (g_style == BAG_DOT) {
            for (int ix = 0; ix < CW; ix += 6) {
                int lit = ix >= a && ix <= b;
                bar(CX + ix, y + 25, 4, 6, lit ? LIME : BORDER, lit ? al : (live ? 110u : 50u));
            }
            bar(CX + clampi(p - 2, 0, CW - 4), y + 22, 4, 12, 0xFFF2D6u, al);
        } else {
            bar(CX, y + 27, CW, 3, BORDER, live ? 160u : 70u);
            if (b > a) bar(CX + a, y + 26, b - a, 5, LIME, al);
            bar(CX + clampi(p - 1, 0, CW - 3), y + 23, 3, 11, INK, al);
        }
    }
}
static int full(void) { if (spent < 42000) return 0; more = 1; return 1; }       /* enough for one round: look at the keys first */
static void draw_rows(void)
{
    const gate_tab *g = &gate_tabs[tab]; int n = mix ? 8 : g->n, sel = mix ? mix_at : row_at[tab], en = !q_zh(); char b[48];
    for (int step_ = 0; step_ < M_ROWS; step_++) {
        int i = (sel + step_) % M_ROWS, y = M_TOP + i * M_ROW, on = i == sel;    /* the chosen one first */
        const gate_row *r = !mix && i < n ? &g->rows[i] : 0; int live = i < n && (mix || row_live(r));
        u32 al = !live ? 84 : on ? 255 : 182;
        const char *label = i >= n ? "" : mix ? (en ? COLOUR_EN[i] : COLOUR_ZH[i]) : r->label[en];
        u32 lkey = key_of(HASH + (u32)on + (u32)cfg.theme * 13u, label) + (al << 1);
        if (drawn[Y_LABEL + i] != lkey) {
            if (full()) return;
            drawn[Y_LABEL + i] = lkey;
            put_line(label, en ? 23 : 25, mix ? M_X + 34 : M_X, mix ? 196 : 260, y + 7, 0, al, INK);
            if (mix && i < n) bar(M_X, y + 18, 20, 20, COLOUR[i], on ? 255 : 200);
            if (g_style == BAG_CLASSIC) {
                bar(24, y + 11, 4, 34, LIME, on ? 255 : 0);
            } else {
                wipe(16, y + 16, 20, 24);
                if (on) bag_draw_here(26, y + 28);        /* real Brass Stud / Orange Pull / 3x3 Cells / Pearl / Daisy / Cherry! */
            }
            bar(36, y + 3, M_END - 36, 1, BORDER, on ? 165 : 0);
            bar(36, y + M_ROW - 4, M_END - 36, 1, BORDER, on ? 165 : 0);
        }
        for (int hue = 0; hue <= (mix != 0); hue++) {
            int hot = on && (!mix || mix_hue == hue), can = r ? !r->act && !r->text && r->k.val : i < n; b[0] = 0;
            if (r && r->text && r->k.val) can = 1;
            if (mix) { knob k = mix_knob(i, hue); gate_row t = { .k = k }; row_text(&t, b, sizeof b); } else if (r) row_text(r, b, sizeof b);
            u32 key = key_of(HASH + (u32)(hot + 2 * (hot && dialing)) + (u32)cfg.theme * 19u, b) + (al << 1) + (u32)can + (u32)(r && r->k.val ? (*r->k.val + 1024) * 37 : 0);
            int z = (hue ? Y_HUE : Y_VALUE) + i, right = mix && !hue ? M_SAT : M_END - 20;
            if (drawn[z] == key) continue;
            if (full()) return;
            drawn[z] = key;
            if (!mix) draw_mini_ctl(r, y, live);
            put_line(b, en ? 23 : 24, right, mix ? 124 : 180, y + 7, 1, mix && on && !hot ? 178 : al, hot && dialing ? LIME : INK);
            wipe(right + 6, y + 18, 14, 20);
            if (hot && can && live) { int px = text_fit(b, en ? 23 : 24, 15, mix ? 112 : 168, FACE_TEXT); arrows(right - text_w(b, px, FACE_TEXT) - 12, right + 10, y + 28, dialing ? 0 : 185); }
        }
    }
}
static void draw_head(void)
{
    int en = !q_zh();
    if (mix) {
        for (int i = 0; i < 2; i++) if (changed(Y_TABS + 1 + i, 2u | (u32)(mix_hue == i) | (u32)cfg.theme << 3)) put_line(i ? T("色相", "Hue") : T("饱和", "Colour"), 23, i ? M_END - 20 : M_SAT, 124, 10, 1, mix_hue == i ? 255 : 130, INK);
        if (changed(Y_TABS, 3u | (u32)cfg.theme << 3)) put_line(T("分色", "Eight colours"), 25, M_X, 200, 10, 0, 255, INK);
        return;
    }
    for (int i = 0; i < GATE_TABS; i++) if (changed(Y_TABS + i, 5u | (u32)(tab == i) << 3 | (u32)en << 4 | (u32)cfg.theme << 5)) {
        const char *s = gate_tabs[i].title[en]; int x = M_X + M_TAB_STEP * i; put_line(s, en ? 22 : 25, x, 102, 8, 0, tab == i ? 255 : 150, INK);
        bar(x, 51, 92, 3, LIME, 0); if (tab == i) bar(x, 51, text_w(s, en ? 22 : 25, FACE_TEXT), 3, LIME, 255);
    }
}
static void menu_paint(int fresh)
{
    static int page; int p = tab + 8 * mix;
    if (fresh) { ground(peek); evf_outer_dirty = 1; page = p; if (!peek) more = 1; return; }
    if (peek) return;
    if (page != p) {                                 /* another page: clean studio left panel */
        if ((page ^ p) & 8) { bar(M_X - 6, 8, M_W - M_X, 47, 0, 0); for (int i = 0; i < M_ROWS; i++) bar(16, M_TOP + i * M_ROW, 558, M_ROW, 0, 0); for (int i = 0; i < Y_HELP; i++) drawn[i] = 0; }
        page = p;
    }
    halo = 0; draw_head(); if (!full()) draw_studio_right(); if (!full()) draw_rows();
    if (!full()) draw_help(say_until ? say : mix ? T("左右键改数值，按 SET 切换饱和/色相列，Fn1 归零，Fn2 返回。", "Left/Right adjust, SET switches column, Fn1 resets, Fn2 goes back.") : row()->help[!q_zh()], say_until ? LIME : SUB);
    if (!full() && changed(Y_FOOT, 1u + (u32)!q_zh() + (u32)cfg.theme * 4u)) {
        const char *s = T("前拨轮 换页　　上下 选项　　左右 调整　　SET 确认　　Fn2 返回　　DISP 回胶片", "Front dial: page    Up/Down: row    Left/Right: value    SET: ok    Fn2: back    DISP: films");
        int px = text_fit(s, 17, 13, GW - 64, FACE_TEXT);
        text_begin(GW - 56, 28); text_add(s, px, FACE_TEXT, (GW - 56 - text_w(s, px, FACE_TEXT)) / 2, 20); ink = SUB; text_put(28, 604, 175); ink = INK;
    }
    halo = 118;
}

/* ---- input ---- */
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
static void menu_page(int d) { if (mix) { mix_hue = !mix_hue; return; } tab = (tab + d + GATE_TABS) % GATE_TABS; dialing = 0; sure = 0; say_until = 0; }
static void menu_row(int d)
{
    int *at = mix ? &mix_at : &row_at[tab], n = mix ? 8 : gate_tabs[tab].n;
    *at = (*at + d + n) % n; dialing = 0; sure = 0; say_until = 0;
}
static void menu_set(void)
{
    const gate_row *r = row();
    if (mix) { mix_hue = !mix_hue; return; }
    if (r->mixer) { mix = 1; mix_at = mix_hue = 0; say_until = 0; return; }
    if (r->act) {
        if (!sure) { sure = (p_ticks() + 4000) | 1u; return; }
        sure = 0; r->act(0); panel_open(); return;
    }
    if (r->words[0]) menu_step(1, 1); else if (r->k.val) dialing = !dialing;
}
static void menu_reset(void)                         /* the look of the picture has a clear default, the rest stays as it is */
{
    knob k = mix ? mix_knob(mix_at, mix_hue) : row()->k; if ((!mix && tab) || !k.val) return;
    int v = k.val == &film_wb_on; if (*k.val != v) turn(&k, v);
}
static void menu_keys(u32 k)
{
    if (sure && (int)(p_ticks() - sure) >= 0) sure = 0;
    if (k & K_FN2) { if (dialing) dialing = 0; else if (mix) mix = 0; else open_panel(); return; }
    if (k & K_MENU) menu_set();
    if (k & K_FN1) menu_reset();
    if (k & (K_GROUP_PREV | K_GROUP_NEXT)) menu_page(k & K_GROUP_NEXT ? 1 : -1);
    if (k & K_UP) menu_row(-1);
    if (k & K_DOWN) menu_row(1);
    if (k & K_LEFT) menu_step(-1, 0);
    if (k & K_RIGHT) menu_step(1, 0);
}
static void menu_finger(int x, int y, int state)
{
    if (state == 1) { t_down = 1; t_moved = 0; t_x = x; t_y = y; return; }
    if (!t_down) return;
    if (state == 3) {                                /* sliding on a value turns it */
        if (ABS(y - t_y) > 40) t_moved = 1;
        for (; ABS(x - t_x) >= 32 && y >= M_TOP && y < M_TOP + M_ROWS * M_ROW; t_moved = 1) { int d = x < t_x ? -1 : 1; t_x += d * 32; menu_step(d, 0); }
        return;
    }
    t_down = 0; if (t_moved) return;
    if (x >= VP_X - 8) { menu_close(); return; }      /* tap live-view cutout or right preview column -> shoot immediately */
    if (y < M_TOP) {
        if (mix) { if (x < 240) mix = 0; else mix_hue = x > 450; return; }
        int i = clampi((x - M_X + 10) / M_TAB_STEP, 0, GATE_TABS - 1); if (i != tab) menu_page(i - tab);
        return;
    }
    int i = (y - M_TOP) / M_ROW, n = mix ? 8 : gate_tabs[tab].n, *at = mix ? &mix_at : &row_at[tab]; if (i >= n) return;
    int was = *at; *at = i; if (mix) mix_hue = x > 430; if (was != i) { dialing = 0; sure = 0; say_until = 0; return; }
    if (mix || (!row()->words[0] && row()->k.val)) { if (x > 310) menu_step(x > (mix ? (mix_hue ? 520 : 370) : 480) ? 1 : -1, 0); } else menu_set();
}
