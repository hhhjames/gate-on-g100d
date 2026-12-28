/* The Gate menu: five pages, at most eight rows each, so nothing ever scrolls. It covers the left two thirds; the live
 * view stays bright on the right, where a change of colour can be seen at once. The rows are in gate_rows.inc.
 *
 *   rear dial, up / down      next row                     front dial   next page
 *   left / right              change the value             Fn1          this row back to its default (pictures only)
 *   SET                       switch, or turn a number with the rear dial until SET is pressed again
 *   Fn2                       one level back               DISP         back to the films; held: the picture alone
 *   PLAY, tap picture         done
 *
 * Eight colours is the one page behind a row: two numbers for each colour, SET or the front dial changes the column. */
enum { M_X = 48, M_END = 616, M_W = 640, M_TOP = 84, M_ROW = 56, M_ROWS = 8, M_SHADE = 204, M_SAT = 430 };
enum { Y_TABS, Y_LABEL = Y_TABS + GATE_TABS + 1, Y_VALUE = Y_LABEL + M_ROWS, Y_HUE = Y_VALUE + M_ROWS, Y_HELP = Y_HUE + M_ROWS, Y_FOOT, Y_N };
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
static void ground(int clear)                        /* dark on the left, fading out to the right */
{
    side_end = 0; for (int i = 0; i < GH; i++) shade[i] = clear ? 0 : M_SHADE;
    for (int y = 0; y < GH; y++) {
        u32 *p = osd + y * GSTRIDE; int x = 0, s = shade[y];
        for (; x < M_W; x++) p[x] = (u32)s;
        for (; x < M_W + 128; x++) p[x] = (u32)(s * (M_W + 128 - x) / 128);
        for (; x < GW; x++) p[x] = 0;
    }
    p_osd_clean(osd, GW, GH);
}
/* one line of text in a box of its own; right: x is its right end. The box stays as wide as the zone. */
static void put_line(const char *s, int px, int x, int w, int y, int right, u32 al, u32 colour)
{
    px = text_fit(s, px, 15, w - 12, FACE_TEXT); int tw = text_w(s, px, FACE_TEXT);
    text_begin(w, 42); text_add(s, px, FACE_TEXT, right ? w - 6 - tw : 6, 30); ink = colour; text_put(right ? x - cov_w + 6 : x - 6, y, al); ink = INK;
}
static void arrows(int x0, int x1, int y, u32 al)    /* left and right of a value that can be changed */
{
    for (int i = 0; i < 7; i++) { bar(x0 - 7 + i, y - i - 1, 1, 2 * i + 2, INK, al); bar(x1 + 7 - i, y - i - 1, 1, 2 * i + 2, INK, al); }
}
static const char *take_line(const char *s, int px, int room, char *b)      /* the longest start of s that fits; Latin words stay whole */
{
    const char *best = s; int n = 0;
    for (const char *p = s; *p;) {
        const char *q = p; unsigned c = next_char(&q); int k = (int)(q - s); if (k > 126) break;
        for (int i = 0; i < k; i++) b[i] = s[i];
        b[k] = 0; if (text_w(b, px, FACE_TEXT) > room) break;
        const char *t = q; unsigned d = *t ? next_char(&t) : ' ';
        if (d == ' ' || ((c > 0x2e80 || d > 0x2e80) && d != 0x3002 && d != 0xff0c && d != 0x3001 && d != 0xff1a)) { best = q; n = k; }     /* no line begins with a full stop or a comma */
        p = q;
    }
    b[n] = 0; while (*best == ' ') best++;
    return best;
}
static void draw_help(const char *s, u32 colour)
{
    if (!changed(Y_HELP, key_of(HASH + colour, s))) return;
    int px = q_zh() ? 21 : 20; char b[128];
    text_begin(M_END - M_X + 12, 62);
    for (int i = 0; i < 2 && *s; i++) { const char *e = take_line(s, px, M_END - M_X, b); if (e == s) break; s = e; text_add(b, px, FACE_TEXT, 6, 22 + i * 28); }
    ink = colour; text_put(M_X - 6, 540, 200); ink = INK;
}
static int full(void) { if (spent < 60000) return 0; more = 1; return 1; }       /* enough for one round: look at the keys first */
static void draw_rows(void)
{
    const gate_tab *g = &gate_tabs[tab]; int n = mix ? 8 : g->n, sel = mix ? mix_at : row_at[tab], en = !q_zh(); char b[48];
    for (int step_ = 0; step_ < M_ROWS; step_++) {
        int i = (sel + step_) % M_ROWS, y = M_TOP + i * M_ROW, on = i == sel;    /* the chosen one first */
        const gate_row *r = !mix && i < n ? &g->rows[i] : 0; int live = i < n && (mix || row_live(r));
        u32 al = !live ? 84 : on ? 255 : 178;
        const char *label = i >= n ? "" : mix ? (en ? COLOUR_EN[i] : COLOUR_ZH[i]) : r->label[en];
        if (drawn[Y_LABEL + i] != key_of(HASH + (u32)on, label) + (al << 1)) {
            if (full()) return;
            drawn[Y_LABEL + i] = key_of(HASH + (u32)on, label) + (al << 1);
            put_line(label, en ? 25 : 26, mix ? M_X + 38 : M_X, mix ? 220 : 300, y + 7, 0, al, INK);
            if (mix && i < n) bar(M_X, y + 18, 20, 20, COLOUR[i], on ? 255 : 200);
            bar(24, y + 13, 5, 30, LIME, on ? 255 : 0);
        }
        for (int hue = 0; hue <= (mix != 0); hue++) {
            int hot = on && (!mix || mix_hue == hue), can = r ? !r->act && !r->text && r->k.val : i < n; b[0] = 0;
            if (r && r->text && r->k.val) can = 1;
            if (mix) { knob k = mix_knob(i, hue); gate_row t = { .k = k }; row_text(&t, b, sizeof b); } else if (r) row_text(r, b, sizeof b);
            u32 key = key_of(HASH + (u32)(hot + 2 * (hot && dialing)), b) + (al << 1) + (u32)can; int z = (hue ? Y_HUE : Y_VALUE) + i, right = mix && !hue ? M_SAT : M_END - 20;
            if (drawn[z] == key) continue;
            if (full()) return;
            drawn[z] = key;
            put_line(b, en ? 25 : 26, right, mix ? 130 : 266, y + 7, 1, mix && on && !hot ? 178 : al, hot && dialing ? LIME : INK);
            wipe(right + 6, y + 18, 14, 20);
            if (hot && can && live) { int px = text_fit(b, en ? 25 : 26, 15, 254, FACE_TEXT); arrows(right - text_w(b, px, FACE_TEXT) - 12, right + 10, y + 28, dialing ? 0 : 150); }
        }
    }
}
static void draw_head(void)
{
    int en = !q_zh();
    if (mix) {
        for (int i = 0; i < 2; i++) if (changed(Y_TABS + 1 + i, 2u | (u32)(mix_hue == i))) put_line(i ? T("色相", "Hue") : T("饱和", "Colour"), 24, i ? M_END - 20 : M_SAT, 130, 26, 1, mix_hue == i ? 255 : 130, INK);
        if (changed(Y_TABS, 3)) put_line(T("分色", "Eight colours"), 26, M_X, 200, 26, 0, 255, INK);
        return;
    }
    for (int i = 0; i < GATE_TABS; i++) if (changed(Y_TABS + i, 5u | (u32)(tab == i) << 3 | (u32)en << 4)) {
        const char *s = gate_tabs[i].title[en]; int x = M_X + 118 * i; put_line(s, en ? 24 : 27, x, 112, 22, 0, tab == i ? 255 : 150, INK);
        bar(x, 66, 100, 4, LIME, 0); if (tab == i) bar(x, 66, text_w(s, en ? 24 : 27, FACE_TEXT), 4, LIME, 255);
    }
}
static void menu_paint(int fresh)
{
    static int page; int p = tab + 8 * mix;
    if (fresh) { ground(peek); page = p; if (peek) return; }
    if (peek) return;
    if (page != p) {                                 /* another page: the rows are drawn over the old ones, one by one */
        if ((page ^ p) & 8) { bar(M_X - 6, 18, M_W - M_X, 56, 0, 0); for (int i = 0; i < M_ROWS; i++) bar(M_X - 6, M_TOP + i * M_ROW, M_W - M_X, 50, 0, 0); for (int i = 0; i < Y_HELP; i++) drawn[i] = 0; }
        page = p;
    }
    halo = 0; draw_head(); draw_rows();
    if (!full()) draw_help(say_until ? say : mix ? T("左右键改数值，按 SET 换到另一列，Fn1 归零。", "Left and right change it, SET goes to the other column, Fn1 clears it.") : row()->help[!q_zh()], say_until ? LIME : INK);
    if (!full() && changed(Y_FOOT, 1u + (u32)!q_zh())) {
        const char *s = T("前拨轮换页　　SET 选定　　DISP 回胶片，按住看画面", "Front dial: page     SET: choose     DISP: films, hold for the picture");
        text_begin(M_END - M_X + 12, 26); text_add(s, 17, FACE_TEXT, 6, 19); text_put(M_X - 6, 610, 110);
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
    if (x >= M_W + 40) { menu_close(); return; }
    if (y < M_TOP) {
        if (mix) { if (x < 260) mix = 0; else mix_hue = x > 480; return; }
        int i = clampi((x - M_X + 10) / 118, 0, GATE_TABS - 1); if (i != tab) menu_page(i - tab);
        return;
    }
    int i = (y - M_TOP) / M_ROW, n = mix ? 8 : gate_tabs[tab].n, *at = mix ? &mix_at : &row_at[tab]; if (i >= n) return;
    int was = *at; *at = i; if (mix) mix_hue = x > 460; if (was != i) { dialing = 0; sure = 0; say_until = 0; return; }
    if (mix || (!row()->words[0] && row()->k.val)) { if (x > 340) menu_step(x > (mix ? (mix_hue ? 560 : 390) : 520) ? 1 : -1, 0); } else menu_set();
}
