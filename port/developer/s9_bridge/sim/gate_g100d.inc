/* The Gate panel. The films: the series by name along the top, seven films with their canisters and names on the left,
 * the canister that is in the camera at the foot of the picture, below it eight words. The other seven words show one
 * value each under the whole picture. The first series is the user's own (the case), then the LUTs of the user, the
 * built-in films and the LUTs of the pack.
 *
 *                      films                                   a value
 *   rear dial          next film, seen at once                 turn it
 *   up, down           next film                               next word
 *   < >                next series                             turn it
 *   front dial         next word                               next word
 *   Fn1                the original picture, and back          back to its default
 *   Fn2                close Gate (unified Back everywhere)    back to the films
 *   Touch pill         into/out of My Case (bottom-right)      —
 *   SET, PLAY, picture done          DISP  menu; held: the original picture          half press  done, and focuses
 *
 * Every film keeps the values that were set for it. Both are kept in NOVA.CFG (film=, tune=). */
enum { SETTLE = 120, RISE = 150, FRAME = 14, LOW = 156, HIGH = 188, FLOOR = 554, TALL = 160, HERO_X = 796, HERO_W = 152, HERO_CX = 46, ROWS = 7, G_MAX = 32, TABS = 12 };
enum { FAV_X = 616, FAV_Y = 510, FAV_W = 164, FAV_H = 42 };
enum { LIST_Y = 80, ROW_H = 62, NAME_X = 80, NAME_W = 248, CAN_X = 50, TOP_Y = 376, DOCK_Y = 568, TEXT_X = 32, TEXT_W = 396, SIDE_X = 436, TAPE_X = 688, MENU_X = 880, ENOUGH = 22000 };
enum { W_FILM, W_AMOUNT, W_WARM, W_CONTRAST, W_HIGH, W_SHADOW, W_SAT, W_GRAIN, W_N };
static const char *const WORD_ZH[W_N] = { "胶片", "浓度", "冷暖", "对比", "高光", "阴影", "饱和", "颗粒" };
static const char *const WORD_EN[W_N] = { "Film", "Amount", "Warmth", "Contrast", "Lights", "Darks", "Colour", "Grain" };
static const char *const ENDS[W_N][4] = { [W_AMOUNT] = { "淡", "足", "Less", "Full" }, [W_WARM] = { "冷", "暖", "Cool", "Warm" }, [W_CONTRAST] = { "柔", "硬", "Soft", "Hard" },
    [W_HIGH] = { "压低", "提亮", "Down", "Up" }, [W_SHADOW] = { "压暗", "提亮", "Down", "Up" }, [W_SAT] = { "淡", "浓", "Pale", "Rich" } };
#define WORD_X(i) (78 + 94 * (i))
#define CAN_LUT 0x4000                               /* a film is 1.., a LUT is CAN_LUT.., 0 is the camera's own picture */
static int id_of(int look, int lut) { return look > 0 ? look : lut > 0 ? CAN_LUT + lut - 1 : 0; }
static int now_id(void) { return id_of(cfg.look, cfg.lut > 0 && cfg.lut <= n_luts ? cfg.lut : 0); }
static const char *name_of(int id) { return id >= CAN_LUT ? lut_name[id - CAN_LUT] : id ? film_name(id) : T("原图", "Original"); }

/* ---- a film by name, so that it is found again whatever is on the card ---- */
typedef struct { short look; char lut[20]; } film_ref;
static void ref_set(film_ref *r, int id) { r->look = (short)(id < CAN_LUT ? id : 0); for (int k = 0; k < 20; k++) r->lut[k] = id >= CAN_LUT ? lut_name[id - CAN_LUT][k] : 0; }
static int ref_is(const film_ref *a, const film_ref *b) { return a->look == b->look && s_eq(a->lut, b->lut); }
static int ref_id(const film_ref *r)                 /* -1: not on this card */
{
    if (!r->lut[0]) return r->look <= look_count() ? r->look : -1;
    for (int i = 0; i < n_luts; i++) if (s_eq(lut_name[i], r->lut)) return CAN_LUT + i;
    return -1;
}

/* ---- the values that belong to a film ---- */
enum { T_VAR, T_AMOUNT, T_WARM, T_CONTRAST, T_HIGH, T_SHADOW, T_SAT, T_GRAIN, T_N, TUNES = 40, CASE = 11 };
static const signed char T_LO[T_N] = { 0, 0, -12, -50, -50, -50, -100, 0 }, T_HI[T_N] = { 4, 100, 12, 50, 50, 50, 60, 4 };
typedef struct { film_ref f; signed char v[T_N]; } tune_rec;
static tune_rec tunes[TUNES]; static int tune_n;
static film_ref mine[CASE]; static int mine_n;       /* the user's case; -1: nothing was ever chosen */
static int t_default(int t) { return t == T_AMOUNT ? 100 : 0; }
static int *t_live(int t, int id)
{
    static int *const L[T_N] = { &cfg.film_var, 0, &wb_shift_ab, &cfg.t_contrast, &cfg.t_highlights, &cfg.t_shadows, &cfg.look_sat, &cfg.grain };
    return t != T_AMOUNT ? L[t] : id >= CAN_LUT ? &ui_lut_strength : &cfg.look_strength;
}
static int tune_find(const film_ref *f) { for (int i = 0; i < tune_n; i++) if (ref_is(&tunes[i].f, f)) return i; return -1; }
static void tune_drop(int i) { for (tune_n--; i < tune_n; i++) p_memcpy(&tunes[i], &tunes[i + 1], sizeof *tunes); }
static void tune_put(const film_ref *f, const signed char *v)
{
    int i = tune_find(f), plain = 1; for (int t = 0; t < T_N; t++) plain &= v[t] == t_default(t);
    if (plain) { if (i >= 0) tune_drop(i); return; }
    if (i < 0) { if (tune_n == TUNES) tune_drop(0); i = tune_n++; p_memcpy(&tunes[i].f, f, sizeof *f); }
    p_memcpy(tunes[i].v, v, T_N);
}
static void tune_keep(void)                          /* what is set now belongs to the film that is loaded */
{
    int id = now_id(); film_ref f; signed char v[T_N];
    ref_set(&f, id); for (int t = 0; t < T_N; t++) v[t] = (signed char)*t_live(t, id);
    tune_put(&f, v);
}
static void load_id(int id)
{
    film_ref f; ref_set(&f, id); int i = tune_find(&f);
    cfg.look_strength = ui_lut_strength = 100; hdf_level = hal_level = 0;
    for (int t = 0; t < T_N; t++) *t_live(t, id) = i < 0 ? t_default(t) : tunes[i].v[t];
    feat_state_set(id < CAN_LUT ? id : 0, cfg.film_var, id < CAN_LUT ? 0 : id - CAN_LUT + 1);
}

/* ---- the user's case ---- */
static void mine_first(void)
{
    static const u8 FIRST[] = { 4, 36, 67, 45, 26 };     /* Portra 400, Kodachrome 64, 800T, Tri-X 400, Classic Neg */
    if (mine_n >= 0) return;
    if (gate_builtin_mask == 0 && n_luts > 0) {
        int n = n_luts < 5 ? n_luts : 5;
        for (mine_n = 0; mine_n < n; mine_n++) ref_set(&mine[mine_n], CAN_LUT + mine_n);
        return;
    }
    for (mine_n = 0; mine_n < 5; mine_n++) ref_set(&mine[mine_n], FIRST[mine_n]);
}
static int mine_find(int id) { film_ref f; mine_first(); ref_set(&f, id); for (int i = 0; id && i < mine_n; i++) if (ref_is(&mine[i], &f)) return i; return -1; }
static int mine_add(const film_ref *f)
{
    for (int i = 0; i < mine_n; i++) if (ref_is(&mine[i], f)) return 1;
    if (mine_n == CASE) return 0;
    p_memcpy(&mine[mine_n++], f, sizeof *f); return 1;
}

/* ---- NOVA.CFG ---- */
void gate_cfg_defaults(void) { mine_n = -1; tune_n = 0; }
static char *put_name(char *p, const char *s) { p = s_cat(p, s); *p++ = '\n'; *p = 0; return p; }
static char *put_num(char *p, int v) { p += fmt_int(p, v); *p++ = ','; *p = 0; return p; }
char *gate_cfg_save(char *p)
{
    mine_first(); tune_keep();
    p = s_cat(p, "case=1\n");
    for (int i = 0; i < mine_n; i++) p = put_name(put_num(s_cat(p, "film="), mine[i].look), mine[i].lut);
    for (int i = 0; i < tune_n; i++) {
        p = put_num(s_cat(p, "tune="), tunes[i].f.look);
        for (int t = 0; t < T_N; t++) p = put_num(p, tunes[i].v[t]);
        p = put_name(p, tunes[i].f.lut);
    }
    return p;
}
static int take_num(const char **s, int *v)          /* a number and its comma */
{
    int neg = **s == '-', x = 0, k = 0; *s += neg;
    for (; **s >= '0' && **s <= '9' && k < 5; k++) x = x * 10 + *(*s)++ - '0';
    if (!k || *(*s)++ != ',') return 0;
    *v = neg ? -x : x; return 1;
}
static void take_name(const char *s, char *b) { int k = 0; for (; k < 19 && *s && *s != '\n' && *s != '\r'; k++) b[k] = *s++; for (; k < 20; k++) b[k] = 0; }
int gate_cfg_line(const char *key, int n, const char *s)
{
    film_ref f; signed char v[T_N]; int x;
#define KEY(a, b, c, d) (key[0] == a && key[1] == b && key[2] == c && key[3] == d)
    if (n == 4 && KEY('c', 'a', 's', 'e')) { mine_n = 0; return 1; }
    if (n == 4 && KEY('f', 'i', 'l', 'm')) {
        if (!take_num(&s, &x) || x < 0 || x > look_count()) return 1;
        f.look = (short)x; take_name(s, f.lut); if (mine_n >= 0 && (x > 0) != (f.lut[0] != 0)) mine_add(&f);
        return 1;
    }
    if (n == 4 && KEY('t', 'u', 'n', 'e')) {
        if (!take_num(&s, &x) || x < 0 || x > look_count()) return 1;
        f.look = (short)x;
        for (int t = 0; t < T_N; t++) { if (!take_num(&s, &x)) return 1; v[t] = (signed char)(x >= T_LO[t] && x <= T_HI[t] ? x : t_default(t)); }
        take_name(s, f.lut); if (!f.look || !f.lut[0]) tune_put(&f, v);
        return 1;
    }
    if (n == 5 && KEY('r', 'o', 'l', 'l') && key[4] >= '0' && key[4] <= '4') {       /* up to Gate 0.4: five rolls, each a film with its values */
        static const signed char OLD[13] = { -1, T_VAR, -1, T_AMOUNT, T_AMOUNT, T_WARM, T_CONTRAST, T_HIGH, T_SHADOW, T_SAT, T_GRAIN, -1, -1 }; int look = 0, lut = 0;
        if (mine_n < 0) mine_n = 0;
        for (int t = 0; t < T_N; t++) v[t] = (signed char)t_default(t);
        for (int i = 0; i < 13; i++) {
            if (!take_num(&s, &x)) return 1;
            int t = OLD[i]; if (i == 0) look = x; else if (i == 2) lut = x;
            if (t >= 0 && x >= T_LO[t] && x <= T_HI[t] && (t != T_AMOUNT || (i == 3) == (look > 0))) v[t] = (signed char)x;
        }
        take_name(s, f.lut); if (look > 0 || !lut) f.lut[0] = 0;
        f.look = (short)look; if (look < 0 || look > look_count() || (!look && !f.lut[0])) return 1;
        mine_add(&f); tune_put(&f, v); return 1;
    }
    return n == 7 && KEY('r', 'o', 'l', 'l');
#undef KEY
}

/* ---- adjustment knobs ---- */
static int word;
static void relook(item *it) { (void)it; feat_apply_look(); }
static void relut(item *it) { (void)it; if (cfg.lut) feat_apply_engine(); }
static void regrain(item *it) { (void)it; feat_grain_changed(); }
static const knob KNOB[W_N] = {
    [W_AMOUNT]   = { &cfg.look_strength, 0, 100, 10, "%", relook },  [W_WARM] = { &wb_shift_ab, -12, 12, 1, 0, relook },
    [W_CONTRAST] = { &cfg.t_contrast, -50, 50, 5, 0, relook },       [W_HIGH] = { &cfg.t_highlights, -50, 50, 5, 0, relook },
    [W_SHADOW]   = { &cfg.t_shadows, -50, 50, 5, 0, relook },        [W_SAT]  = { &cfg.look_sat, -100, 60, 10, 0, relook },
    [W_GRAIN]    = { &cfg.grain, 0, 4, 0, 0, regrain },
};
static const knob LUT_AMOUNT = { &ui_lut_strength, 0, 100, 10, "%", relut };
static int lift, tape, tape_to;
static u32 lift_at, frame_at;

static const knob *value_of(int w) { return w == W_FILM ? 0 : w == W_AMOUNT && cfg.look <= 0 ? cfg.lut > 0 ? &LUT_AMOUNT : 0 : &KNOB[w]; }
static int usable(int w) { return w == W_FILM || value_of(w); }
static int preset(const knob *it) { return it->val == &cfg.look_strength || it->val == &ui_lut_strength ? 100 : 0; }
static int steps(const knob *it) { return (it->hi - it->lo) / (it->step ? it->step : 1) + 1; }
static int step_of(const knob *it, int v) { return it->step ? (v - it->lo) / it->step : v; }
static int at_step(const knob *it, int k) { return it->step ? it->lo + k * it->step : k; }
static void turn(const knob *it, int v) { *it->val = v; if (it->changed) it->changed(0); }
static void show_value(int w, const knob *it, int v, char *b)
{
    static const char *const GRAIN[2][5] = { { "随片", "关", "弱", "中", "强" }, { "Film", "Off", "Low", "Mid", "High" } };
    b[0] = 0;
    if (w == W_GRAIN) { s_cat(b, GRAIN[!q_zh()][clampi(v, 0, 4)]); return; }
    if (v < 0) s_cat(b, "−"); else if (v > 0 && it->lo < 0) s_cat(b, "+");
    fmt_int(b + s_len(b), v < 0 ? -v : v); if (it->unit) s_cat(b, it->unit);
}

/* ---- the cases on the shelf ---- */
enum { G_FILMS, G_LUTS, G_MINE };
typedef struct { u8 kind, gid; short start, count; } gal_grp_t;
static gal_grp_t gal_grp[G_MAX];
static short mine_id[CASE + 1];
static int gal_ng, gal_g, gal_sel, gal_sh_cached;

static void gal_fill_shelf(int gid) { if (gal_sh_cached != gid + 1) { shelf_fill(gid, 0); gal_sh_cached = gid + 1; } }
static void gal_group(int kind, int gid, int start, int count)
{
    if (count < 1 || gal_ng == G_MAX) return;
    gal_grp_t *g = &gal_grp[gal_ng++]; g->kind = (u8)kind; g->gid = (u8)gid; g->start = (short)start; g->count = (short)count;
}
static void gal_add_lut_groups(int user_only)
{
    for (int r = 0; r < nlr; ) {
        if (menu_rows.lut.kinds[r] != LR_HEADER) { r++; continue; }
        int gid = menu_rows.lut.values[r], st = ++r;
        while (r < nlr && menu_rows.lut.kinds[r] == LR_LUT) r++;
        if ((gid >= N_LUT_GROUPS || gid == LUT_GROUP_CARD) == user_only) gal_group(G_LUTS, gid, st, r - st);
    }
}
static void gal_build(void)
{
    static const u8 SHELF_ORD[] = { SH_COLOUR, SH_SLIDE, SH_CINE, SH_BW, SH_LUMIX, SH_CREATIVE, SH_CARD };
    int n = 0; build_lut(); gal_ng = gal_sh_cached = 0; mine_first();
    mine_id[n++] = 0; for (int i = 0; i < mine_n; i++) { int id = ref_id(&mine[i]); if (id > 0) mine_id[n++] = (short)id; }
    gal_group(G_MINE, 0, 0, n);
    gal_add_lut_groups(1);
    for (unsigned i = 0; i < sizeof SHELF_ORD; i++) if (shelf_visible(SHELF_ORD[i])) { gal_fill_shelf(SHELF_ORD[i]); gal_group(G_FILMS, SHELF_ORD[i], 0, sh_n); }
    if (gate_builtin_mask & (1 << 6)) gal_add_lut_groups(0);
}
static int gal_item(int gi, int idx)
{
    if (gi < 0 || gi >= gal_ng) return 0;
    const gal_grp_t *g = &gal_grp[gi];
    if (idx < 0 || idx >= g->count) return 0;
    if (g->kind == G_MINE) return mine_id[idx];
    if (g->kind == G_LUTS) return CAN_LUT + menu_rows.lut.values[g->start + idx];
    gal_fill_shelf(g->gid); return idx < sh_n ? sh_list[idx] : 0;
}
static const char *gal_title(int gi)
{
    static char b[40]; const gal_grp_t *g = &gal_grp[gi];
    if (g->kind == G_LUTS && g->gid < N_LUT_GROUPS && g->gid != LUT_GROUP_CARD) { b[0] = 0; s_cat(s_cat(b, "LUT · "), tr(g100d_lut_group_name(g->gid))); return b; }      /* the pack has names that the films have too */
    return g->kind == G_MINE ? T("片匣", "My case") : g->kind == G_LUTS ? tr(g100d_lut_group_name(g->gid)) : tr(shelf_names[g->gid]);
}
static int gal_find(int gi, int id) { for (int i = 0; i < gal_grp[gi].count; i++) if (gal_item(gi, i) == id) return i; return -1; }
static void gal_locate(int id)                       /* where the shelf is now, if the film is there; else the first case that has it */
{
    int g = gal_g, at; gal_build();
    if (g < gal_ng && (at = gal_find(g, id)) >= 0) { gal_sel = at; return; }
    for (g = 0; g < gal_ng; g++) if ((at = gal_find(g, id)) >= 0) { gal_g = g; gal_sel = at; return; }
    gal_g = gal_sel = 0;
}

/* ---- choosing & applying ---- */
static int back_id, back_g;                          /* Fn1: the film that comes back */
static void later(void) { say_until = 0; q_due = p_ticks() + SETTLE; if (!q_due) q_due = 1; }
static void choose(int id)
{
    if (id == now_id()) return;
    int was = now_id(); tune_keep(); load_id(id); lift = 0; lift_at = now;
    if (now_id() != id) { tell(tr(feat_status()), 2500); load_id(was); gal_locate(now_id()); }      /* a LUT that cannot be read: the film stays */
}
static void apply(void) { if (!q_due) return; q_due = 0; if (word == W_FILM && gal_ng) choose(gal_item(gal_g, gal_sel)); }
static void tape_aim(int now_)
{
    int at = 0;
    if (word != W_FILM) { const knob *it = value_of(word); at = step_of(it, *it->val); }
    tape_to = at * 256; if (now_) tape = tape_to;
}
static void enter_word(int w)
{
    word = w; q_due = 0; say_until = 0;
    if (w == W_FILM) { gal_locate(now_id()); lift = 256; }
    tape_aim(1);
}
static void go(int w) { apply(); if (usable(w)) enter_word(w); }
static void go_by(int d) { apply(); int w = word; do w = (w + d + W_N) % W_N; while (!usable(w)); enter_word(w); }
static void gal_move(int d)
{
    if (!gal_ng) return;
    gal_sel += d;
    if (gal_sel < 0) { gal_g = (gal_g + gal_ng - 1) % gal_ng; gal_sel = gal_grp[gal_g].count - 1; }
    else if (gal_sel >= gal_grp[gal_g].count) { gal_g = (gal_g + 1) % gal_ng; gal_sel = 0; }
    later();
}
static void gal_show(int g)                          /* the first film of a series; in the user's own the first after "original" */
{
    if (g < 0 || g >= gal_ng) return;
    gal_g = g; int at = gal_find(gal_g, now_id());
    gal_sel = at >= 0 ? at : gal_grp[gal_g].kind == G_MINE && gal_grp[gal_g].count > 1; later();
}
static void gal_hop(int d) { if (gal_ng) gal_show((gal_g + d + gal_ng) % gal_ng); }
static void step(int d)
{
    say_until = 0;
    if (word == W_FILM) { gal_move(d); return; }
    const knob *it = value_of(word); int v = at_step(it, clampi(step_of(it, *it->val) + d, 0, steps(it) - 1));
    if (v == *it->val) return;
    turn(it, v); tape_aim(0);
}
static void original(void)                           /* the picture without a film, and back */
{
    apply(); int id = now_id();
    if (id) { back_id = id; back_g = gal_g; choose(0); gal_g = gal_sel = 0; }
    else if (back_id) { choose(back_id); if (back_g < gal_ng) gal_g = back_g; gal_locate(now_id()); }
}
static void in_or_out(void)                          /* the film goes into the user's case, or out of it */
{
    apply(); int id = now_id(), at = mine_find(id); film_ref f;
    if (!id) return;
    if (at >= 0) { for (mine_n--; at < mine_n; at++) p_memcpy(&mine[at], &mine[at + 1], sizeof *mine); tell(T("已从片匣取出", "Out of the case"), 1500); }
    else { ref_set(&f, id); tell(mine_add(&f) ? T("已放进片匣", "In the case") : T("片匣满了，先取出一卷", "The case is full"), 1500); }
    gal_locate(id);
}
static void reset_value(void) { say_until = 0; const knob *it = value_of(word); turn(it, preset(it)); tape_aim(0); }
static void unpeek(void) { disp_at = 0; if (peek) { peek = 0; say_until = 0; if (!in_menu) feat_peek(0); else stale = 1; } }

/* ---- drawing ---- */
enum { Z_WORDS, Z_MENU = Z_WORDS + W_N, Z_HINT, Z_BODY, Z_GROUP = Z_BODY, Z_NAME, Z_LINE, Z_TAPE, Z_ENDS,
       Z_TABS = Z_BODY, Z_ROWS = Z_TABS + TABS, Z_CANS = Z_ROWS + ROWS, Z_HERO = Z_CANS + ROWS, Z_NOTE, Z_BAR, Z_COUNT, Z_FAV, Z_N };
static int drawn_page;
void gate_theme_changed(void) { stale = 1; }
void gate_shelves_changed(void) { gal_locate(now_id()); stale = 1; }
static void put_box(const char *s, int px, int least, int x, int y, int w, int h, int base, u32 al, u32 colour)      /* one line in a box of its own: it covers what was there */
{
    px = text_fit(s, px, least, w - 12, FACE_TEXT); text_begin(w, h); text_add(s, px, FACE_TEXT, 4, base);
    ink = colour; text_put(x, y, al); ink = INK;
}
static void draw_word(int i)
{
    int on = i == word, dim = !usable(i), mark = i && !dim && *value_of(i)->val != preset(value_of(i)), x = WORD_X(i), px = q_zh() ? 24 : 18;
    if (!changed(Z_WORDS + i, 1u | (u32)on << 1 | (u32)dim << 2 | (u32)mark << 3 | (u32)q_zh() << 4 | (u32)cfg.theme << 5)) return;
    const char *s = T(WORD_ZH[i], WORD_EN[i]);
    text_begin(84, 34); text_add(s, px, FACE_TEXT, (84 - text_w(s, px, FACE_TEXT)) / 2, 25); text_put(x - 42, 574, on ? 255 : dim ? 84 : 172);
    bar(x + 28, 574, 6, 6, LIME, mark ? 235 : 0);
    if (g_style == BAG_CLASSIC) {
        bar(x - 14, 609, 28, 3, LIME, on ? 255 : 0);
    } else if (g_style == BAG_DOT) {
        wipe(x - 16, 607, 32, 6);
        if (on) for (int k = 0; k < 5; k++) bar(x - 14 + k * 6, 608, 4, 4, k == 2 ? 0xFFF2D6u : LIME, 255);
    } else {
        wipe(x - 16, 607, 32, 6);
        if (on) { bar(x - 16, 609, 32, 3, LIME, 255); bar(x - 2, 607, 4, 5, LIME, 255); }
    }
}
static void draw_menu_word(void)
{
    if (!changed(Z_MENU, 1u | (u32)q_zh() << 1 | (u32)cfg.theme << 2)) return;
    const char *s = T("菜单", "Menu"); int px = q_zh() ? 24 : 18;
    if (g_style == BAG_CLASSIC) bar(32, 568, GW - 64, 1, BORDER, 130);
    bar(808, 580, 1, 24, BORDER, 150);
    text_begin(84, 34); text_add(s, px, FACE_TEXT, (84 - text_w(s, px, FACE_TEXT)) / 2, 25); text_put(MENU_X - 42, 574, 185);
}
static void draw_hint(void)
{
    int none = word == W_FILM && !now_id();
    if (!changed(Z_HINT, 1u | (u32)(word == W_FILM) << 1 | (u32)none << 2 | (u32)q_zh() << 3 | (u32)gate_hint << 4 | (u32)cfg.theme << 5)) return;
    const char *s = !gate_hint ? "" : word != W_FILM
        ? T("左右 调整　　上下 换一项　　Fn1 归零　　Fn2 返回　　SET 完成", "Left/Right: adjust     Up/Down: next     Fn1: reset     Fn2: back     SET: done")
        : none ? T("上下 选片　　左右 换系列　　前拨轮 调校　　Fn2 返回　　DISP 菜单", "Up/Down: film     Left/Right: series     Front dial: adjust     Fn2: back     DISP: menu")
        : T("上下 选片　　左右 换系列　　前拨轮 调校　　Fn1 原图　　Fn2 返回　　DISP 菜单", "Up/Down: film     Left/Right: series     Front dial: adjust     Fn1: original     Fn2: back     DISP: menu");
    int px = text_fit(s, 16, 13, GW - 80, FACE_TEXT);
    text_begin(GW - 64, 24); text_add(s, px, FACE_TEXT, (GW - 64 - text_w(s, px, FACE_TEXT)) / 2, 17); text_put(32, 615, 140);
}
static void tone_text(u32 c, char *b)                /* what tools/lut_tone.py measured, in words */
{
    static const char *const TINT[6][2] = { { "", "" }, { "暖调", "warm" }, { "冷调", "cool" }, { "偏绿", "green" }, { "偏品红", "magenta" }, { "暗冷亮暖", "cool shadows, warm lights" } };
    static const char *const COLOR[4][2] = { { "黑白", "black and white" }, { "淡彩", "pale colour" }, { "自然色", "natural colour" }, { "浓彩", "rich colour" } };
    static const char *const HARD[4][2] = { { "低反差", "soft" }, { "", "" }, { "高反差", "hard" }, { "", "" } };
    int en = !q_zh(); const char *part[4] = { TINT[(c >> 2 & 7) % 6][en], COLOR[c >> 5 & 3][en], HARD[c & 3][en], c & 0x80 ? T("灰黑位", "lifted blacks") : "" };
    for (int i = 0; i < 4; i++) if (part[i][0]) { if (b[0]) s_cat(b, " · "); s_cat(b, part[i]); }
    if (b[0] >= 'a' && b[0] <= 'z') b[0] = (char)(b[0] - 32);
}
static u32 tone_of(int lut, u16 *t)                  /* three bands of colour and the words; 0 = not measured */
{
    u16 b[4]; int own = g100d_lut_tone(lut, b); if (!own) return 0;
    for (int i = 0; i < 4; i++) t[i] = own > 1 ? lut < N(PACK_TONE) ? PACK_TONE[lut][i] : 0 : b[i];
    return t[3] & 0x8000 ? t[3] : 0;
}
static void about(int id, char *b)
{
    u16 t[4]; b[0] = 0;
    if (!id) s_cat(b, T("相机自己的颜色", "The camera's own colours"));
    else if (id >= CAN_LUT) { u32 c = tone_of(id - CAN_LUT, t); if (c) tone_text(c, b); else s_cat(b, T("你放在卡里的 LUT", "A LUT of your own")); }
    else if (q_zh() && id <= n_looks && id <= N(FILM_ZH)) s_cat(b, FILM_ZH[id - 1]);
    else s_cat(b, id <= n_looks && can_spec(id)->desc[0] ? can_spec(id)->desc : film_brand(id));
}
static void about_values(int id, char *b)            /* what is set for this film */
{
    film_ref f; b[0] = 0; ref_set(&f, id); int live = id == now_id(), at = live ? 0 : tune_find(&f), k = 0; if (at < 0) return;
    for (int w = W_AMOUNT; w < W_N && k < 4; w++) {
        const knob *it = w == W_AMOUNT && id >= CAN_LUT ? &LUT_AMOUNT : &KNOB[w]; if (w == W_AMOUNT && !id) continue;
        int v = live ? *it->val : tunes[at].v[w - W_AMOUNT + T_AMOUNT]; if (v == preset(it)) continue;
        if (k++) s_cat(b, q_zh() ? "　" : "   ");
        s_cat(b, T(WORD_ZH[w], WORD_EN[w])); s_cat(b, " "); show_value(w, it, v, b + s_len(b));
    }
}

/* a canister of its own colour for a LUT: one colour for every case, the measured bands, the name */
static int label_px(const char *s, int cjk, int most) { while (most > 14 && text_w(s, most, cjk ? FACE_TEXT : FACE_LABEL) > 108) most--; return most; }
static void label_line(const char *s, int cjk, int px, int v, int k)       /* v: the middle of the line */
{
    int face = cjk ? FACE_TEXT : FACE_LABEL, w = text_w(s, px, face), h = px + 8; text_begin(w + 8, h); text_add(s, px, face, 4, cjk ? px * 88 / 100 + 3 : px * 35 / 100 + h / 2);
    can_label_cov(v - h / 2, cov, cov_w, h, (cov_w - w) / 2 - 4, k);
}
void gate_label(int lut)
{
    static const u32 FIELD[8] = { 0x1D5B45, 0x8A2A27, 0x2B2D31, 0x2C4A69, 0xAF7427, 0x573F60, 0x28686E, 0x67553F };
    char line[3][20]; u8 cjk[3]; int size[3], n = 0, k = 0, all = 0, g = lut_group[lut]; u16 t[4]; u32 c = tone_of(lut, t), bw = c && !(c >> 5 & 3);
    g = g >= N_LUT_GROUPS ? g - N_LUT_GROUPS : g + 3;
    u32 base_rgb = bw ? 0x1C1D20 : FIELD[g & 7];
    /* If this LUT carries a custom GBOX cover, harmonize the canister body colour directly from the box cover's top colour! */
    u32 slen; u8 *sc = (u8 *)p_scratch(&slen);
    if (g100d_my_box_load(lut, sc)) {
        u8 b = sc[36 + (1 * 48 + 24) / 2]; u16 p565 = (u16)(sc[4 + 2 * (b & 15)] | (sc[5 + 2 * (b & 15)] << 8));
        u32 r = (u32)(p565 >> 11), gr = (u32)((p565 >> 5) & 63), bl = (u32)(p565 & 31);
        u32 cov_rgb = ((r << 3) | (r >> 2)) << 16 | ((gr << 2) | (gr >> 4)) << 8 | ((bl << 3) | (bl >> 2));
        /* Keep canister label dark enough for bright cream lettering to stay razor-legible */
        int lum = (int)((cov_rgb >> 16 & 255) * 3 + (cov_rgb >> 8 & 255) * 6 + (cov_rgb & 255)) / 10;
        if (lum > 140) cov_rgb = (((cov_rgb >> 16 & 255) * 140 / lum) << 16) | (((cov_rgb >> 8 & 255) * 140 / lum) << 8) | ((cov_rgb & 255) * 140 / lum);
        base_rgb = cov_rgb;
    }
    can_label_leader((int)bw);
    int field = can_label_own(3, base_rgb), paper = can_label_ink(R_GRAY, 232);
    can_label_rect(0, 150, field); can_label_rect(0, 21, paper); can_label_small("GATE", 15, field, 72);
    for (const char *s = lut_name[lut]; *s; ) {      /* Chinese and Latin words on lines of their own */
        const char *q = s; unsigned u = next_char(&q); int zh = u >= 0x2e80, len = 0, alone;
        if (u == ' ' || u == 0x3000) { s = q; continue; }
        if (n == 3) break;
        for (const char *p = s; *p; len++) { const char *o = p; unsigned x = next_char(&p); if (x == ' ' || x == 0x3000 || (x >= 0x2e80) != zh) { alone = !*o; break; } alone = !*p; }
        int take = !zh || len < 4 || n == 2 || (len == 4 && (n || !alone)) ? len : len == 6 ? 4 : 2;      /* four signs: a square of their own, or one small line */
        for (k = 0; take && k < 19; take--) { q = s; next_char(&q); while (s < q && k < 19) line[n][k++] = *s++; }
        line[n][k] = 0; if (!zh) for (int i = 0; i < k; i++) if (line[n][i] >= 'a' && line[n][i] <= 'z') line[n][i] = (char)(line[n][i] - 32);
        cjk[n++] = (u8)zh;
    }
    int room = c ? 82 : 104, at = 24;                 /* as large as they fit, then all of them a little smaller */
    for (int i = 0; i < n; i++) all += size[i] = label_px(line[i], cjk[i], cjk[i] ? 46 : 54) * (cjk[i] ? 17 : 13) / 16;
    if (all > room) for (int i = 0; i < n; i++) size[i] = size[i] * room / all; else at += (room - all) / 2;
    for (int i = 0; i < n; at += size[i++]) label_line(line[i], cjk[i], size[i] * 16 / (cjk[i] ? 17 : 13), at + size[i] / 2, paper);
    if (c) for (int i = 0; i < 3; i++) { u32 x = t[i]; can_label_rect(108 + 8 * i, 8, can_label_own(i, (x >> 11 << 19 | (x >> 5 & 63) << 10 | (x & 31) << 3) + 0x040204u)); }
    can_label_small("LUT 135-36", 145, paper, 16);
}
static int enough(void) { if (spent < ENOUGH) return 0; more = 1; return 1; }
static u32 behind(int x, int y) { return at_x(x, shade[y]); }
#include "gate_box.inc"
static FAST void draw_hero(void)                     /* solo authentic 35mm film canister + protruding leader tongue at bottom-right; rises when loaded */
{
    int id = now_id(), top = FLOOR - TALL, h = g_style == BAG_CLASSIC ? TALL + 8 : TALL + 2, x = HERO_X;
    if (!changed(Z_HERO, (u32)(id + 2) << 12 | (u32)lift << 3 | (u32)cfg.theme)) return;
    int was = can_paints; u32 n;
    can_frame(); if (!can_want(id)) { drawn[Z_HERO] = 0; return; }
    int scale = LOW + ((HIGH - LOW) * lift >> 8), light = 156 + (100 * lift >> 8);
    int leader = (id > 0 && !(id < CAN_LUT && shelf_of(id) == SH_LUMIX)) ? 256 : 0;
    spent += (u32)(HERO_W * h) / 2u + (was != can_paints ? 30000u : 0u);
    u32 *t = (u32 *)p_scratch(&n);
    /* Render in 2 horizontal bands (each 152 x 84 x 4 = 51 KB, comfortably inside p_scratch!) */
    int rx = scale * 54 / 256, ry = g_style == BAG_CLASSIC ? 6 : 4, cx = HERO_CX;
    int base_y = g_style == BAG_CLASSIC ? h - 8 : h - 5;
    can_pose p = { cx * 256, base_y, scale, 0, light, leader, 0, 0 };
    for (int y0 = 0; y0 < h; y0 += 84) {
        int bh = h - y0 < 84 ? h - y0 : 84;
        u32 *q = t;
        for (int j = 0; j < bh; j++) for (int i = 0; i < HERO_W; i++) {
            u32 s = bg_osd(behind(x + i, top + y0 + j));
            *q++ = (s & 255u) << 24 | s >> 8;
        }
        /* Soft grounded shadow beneath canister cylinder */
        for (int j = -ry; j < ry; j++) {
            int rj = base_y - 1 + j - y0;
            if (rj < 0 || rj >= bh) continue;
            for (int i = -rx; i < rx; i++) {
                if (cx + i < 0 || cx + i >= HERO_W) continue;
                int d = i * i * 256 / (rx * rx) + j * j * 256 / (ry * ry);
                if (d < 256) { u32 *px = t + rj * HERO_W + cx + i; *px = g_mix(*px, 0xff000000u, (u32)((256 - d) * 155 >> 8)); }
            }
        }
        g_target(t, 0, y0, HERO_W, bh, HERO_W); g_noclip();
        can_draw(id, &p);
        u32 *s = t;
        for (int j = 0; j < bh; j++) {
            int ly = top + y0 + j;
            if (g_half_y && (ly & 1)) { s += HERO_W; continue; }
            u32 *d = osd + (g_half_y ? (ly >> 1) : ly) * GSTRIDE + x;
            for (int i = 0; i < HERO_W; i++, s++) d[i] = *s << 8 | *s >> 24;
        }
    }
    if (g_half_y) p_osd_clean(osd + (top >> 1) * GSTRIDE + x, HERO_W, (h + 2) >> 1);
    else p_osd_clean(osd + top * GSTRIDE + x, HERO_W, h);
}
static void draw_row(int i, int id, int on)
{
    int y = LIST_Y + i * ROW_H, own = id > 0 && gal_grp[gal_g].kind != G_MINE && mine_find(id) >= 0;
    int can_pin = id > 0 && gal_grp[gal_g].kind != G_MINE;
    char b[96];
    if (!changed(Z_ROWS + i, id < 0 ? 1u + (u32)cfg.theme : key_of(HASH + (u32)(on | own << 1 | q_zh() << 2 | cfg.theme << 3) + (u32)id * 8, name_of(id)))) return;
    if (g_style == BAG_CLASSIC) {
        bar(22, y + 7, 4, ROW_H - 14, LIME, on ? 255 : 0);
    } else {
        wipe(4, y + 18, 22, 26);
        if (on && id >= 0) bag_draw_here(14, y + 31);     /* Brass Stud / Orange Pull / 3x3 Cells / Pearl / Daisy / Cherry! */
    }
    bar(30, y + 1, 302, 1, BORDER, on ? 175 : 0);
    bar(30, y + ROW_H - 2, 302, 1, BORDER, on ? 175 : 0);
    if (id < 0) { wipe(NAME_X, y + 2, NAME_W, ROW_H - 4); return; }
    if (!on) put_box(name_of(id), 24, 16, NAME_X, y + 2, NAME_W - 18, ROW_H - 4, 37, 205, INK);
    else { put_box(name_of(id), 28, 18, NAME_X, y + 2, NAME_W - 18, 34, 26, 255, INK); about(id, b); put_box(b, 17, 13, NAME_X, y + 36, NAME_W, ROW_H - 38, 18, 220, SUB); }
    /* Right-edge pin indicator (solid LIME square = in My Case; subtle hollow frame on selected row = tap or Fn2 to pin) */
    int px = NAME_X + NAME_W - 14, py = y + 15;
    wipe(px - 4, y + 2, 20, ROW_H - 4);
    if (own) {
        bar(px, py, 8, 8, LIME, 245);
    } else if (on && can_pin) {
        bar(px, py, 8, 1, SUB, 135); bar(px, py + 7, 8, 1, SUB, 135);
        bar(px, py + 1, 1, 6, SUB, 135); bar(px + 7, py + 1, 1, 6, SUB, 135);
    }
}
enum { TAB_L = 32, TAB_R = 928, TAB_GAP = 30 };
static int tab_px(void) { return q_zh() ? 21 : 19; }
static int tab_from, tab_to; static short tab_x[TABS + 1];
static void lay_tabs(void)                           /* the page of names on which the series is: they stay in their places while it is walked through */
{
    int px = tab_px(), g = 0;
    for (;;) {
        int x = TAB_L, k = 0; tab_from = g;
        for (; g < gal_ng && k < TABS; g++, k++) { int w = text_w(gal_title(g), px, FACE_TEXT); if (k && x + w > TAB_R) break; tab_x[k] = (short)x; x += w + TAB_GAP; }
        tab_x[k] = (short)x; tab_to = g; if (gal_g < g || g >= gal_ng) return;
    }
}
static int draw_tabs(void)                           /* 1: more to do */
{
    int px = tab_px(); lay_tabs();
    static int shown; if (!drawn[Z_TABS] || shown != tab_from) { wipe(0, 8, GW, 48); for (int i = 0; i < TABS; i++) drawn[Z_TABS + i] = 0; shown = tab_from; }
    for (int i = 0; i < tab_to - tab_from; i++) {
        int g = tab_from + i, on = g == gal_g, x = tab_x[i], w = tab_x[i + 1] - TAB_GAP - x;
        if (!changed(Z_TABS + i, 2u + (u32)on + (u32)cfg.theme * 4u)) continue;
        text_begin(w + 12, 34); text_add(gal_title(g), px, FACE_TEXT, 6, 24); text_put(x - 6, 12, on ? 255 : 165);
        bar(x, 48, w, 3, LIME, on ? 255 : 0);
        if (enough()) return 1;
    }
    for (int i = 0; i < 6; i++) { if (tab_from) bar(12 + i, 29 - i - 1, 1, 2 * i + 2, INK, 165); if (tab_to < gal_ng) bar(947 - i, 29 - i - 1, 1, 2 * i + 2, INK, 165); }
    return 0;
}
static void draw_fav_btn(int id)                     /* dedicated touch favorite pill beside bottom-right canister */
{
    int own = id > 0 && mine_find(id) >= 0;
    if (!changed(Z_FAV, 1u | (u32)(id > 0) << 1 | (u32)own << 2 | (u32)q_zh() << 3 | (u32)cfg.theme << 4)) return;
    wipe(FAV_X, FAV_Y, FAV_W, FAV_H);
    if (id <= 0) return;
    if (own) {
        /* Solid 2px theme-accent pill border + crisp filled bookmark/star tab on left */
        bar(FAV_X, FAV_Y, FAV_W, 2, LIME, 250);
        bar(FAV_X, FAV_Y + FAV_H - 2, FAV_W, 2, LIME, 250);
        bar(FAV_X, FAV_Y + 2, 2, FAV_H - 4, LIME, 250);
        bar(FAV_X + FAV_W - 2, FAV_Y + 2, 2, FAV_H - 4, LIME, 250);
        bar(FAV_X + 2, FAV_Y + 2, 32, FAV_H - 4, LIME, 245);
        /* High-contrast geometric 4-point star inside left accent tab */
        u32 sc = g_light ? 0xFFFDF8u : 0x101210u;
        int cx = FAV_X + 18, cy = FAV_Y + FAV_H / 2;
        bar(cx - 1, cy - 6, 2, 12, sc, 255);
        bar(cx - 6, cy - 1, 12, 2, sc, 255);
        bar(cx - 3, cy - 3, 6, 6, sc, 255);
        put_box(T("已在片匣", "In case"), 20, 15, FAV_X + 40, FAV_Y + 5, FAV_W - 44, FAV_H - 10, 23, 255, LIME);
    } else {
        /* Crisp translucent darkroom glass button + '+' icon */
        bar(FAV_X, FAV_Y, FAV_W, 1, BORDER, 225);
        bar(FAV_X, FAV_Y + FAV_H - 1, FAV_W, 1, BORDER, 225);
        bar(FAV_X, FAV_Y + 1, 1, FAV_H - 2, BORDER, 225);
        bar(FAV_X + FAV_W - 1, FAV_Y + 1, 1, FAV_H - 2, BORDER, 225);
        int cx = FAV_X + 18, cy = FAV_Y + FAV_H / 2;
        bar(cx - 5, cy - 1, 10, 2, LIME, 245);
        bar(cx - 1, cy - 5, 2, 10, LIME, 245);
        put_box(T("放进片匣", "Add case"), 20, 15, FAV_X + 36, FAV_Y + 5, FAV_W - 40, FAV_H - 10, 23, 235, INK);
    }
}
static void draw_list(void)
{
    if (!gal_ng) gal_locate(now_id());
    int cnt = gal_grp[gal_g].count, first = gal_sel / ROWS * ROWS, id = gal_item(gal_g, gal_sel); char b[96];
    draw_row(gal_sel - first, id, 1); if (enough()) return;
    if (draw_tabs()) return;
    for (int i = 0; i < ROWS; i++) if (first + i != gal_sel) { draw_row(i, first + i < cnt ? gal_item(gal_g, first + i) : -1, 0); if (enough()) return; }
    draw_hero(); if (enough()) return;
    draw_fav_btn(id); if (enough()) return;
    if (say_until) { b[0] = 0; s_cat(b, say); } else {
        about_values(id, b);
        const char *sn = g100d_sound_name();
        if (sn && sn[0]) { if (b[0]) s_cat(b, " · "); s_cat(b, sn); }
    }
    if (changed(Z_NOTE, key_of(HASH + (say_until != 0) + (u32)cfg.theme * 7u, b))) { put_box(b, 18, 13, NAME_X, 520, NAME_W, 30, 21, say_until ? 255 : 225, say_until ? LIME : SUB); if (enough()) return; }
    if (changed(Z_COUNT, 1u | (u32)gal_sel << 1 | (u32)cnt << 12 | (u32)cfg.theme << 24)) {
        char cb[16]; cb[0] = 0; fmt_int(cb, gal_sel + 1); s_cat(cb, "/"); fmt_int(cb + s_len(cb), cnt);
        put_box(cb, 15, 13, 28, 522, 48, 26, 18, 175, SUB); if (enough()) return;
    }
    if (changed(Z_BAR, 1u | (u32)first << 1 | (u32)cnt << 16 | (u32)cfg.theme << 28)) {
        int h = ROWS * ROW_H, n = cnt - first < ROWS ? cnt - first : ROWS; wipe(340, LIST_Y, 3, h);
        if (cnt > ROWS) { bar(341, LIST_Y, 1, h, BORDER, 120); bar(340, LIST_Y + h * first / cnt, 3, h * n / cnt, LIME, 220); }
    }
    for (int i = 0; i < ROWS; i++) { draw_mini_box(i, first + i < cnt ? gal_item(gal_g, first + i) : -1, first + i == gal_sel); if (enough()) return; }
}
static FAST void draw_tape(int n, int gap, int zero, int half)
{
    enum { TAPE_Y = 440 };
    if (!changed(Z_TAPE, (u32)(tape * gap / 256 + 4096) << 12 | (u32)(n & 0xff) | (u32)cfg.theme << 8)) return;
    int five = zero < 0 ? 0 : zero, x0 = TAPE_X - half, w = 2 * half, off = half - tape * gap / 256, end = off + (n - 1) * gap, k0 = off < 0 ? -off / gap : 0;
#define FADE(i, v) ((i) < 90 ? (v) * (i) / 90 : (i) > w - 90 ? (v) * (w - (i)) / 90 : (v))
    for (int r = 0; r < 44; r++) {
        int y = TAPE_Y + r;
        if (g_half_y && (y & 1) && r != 33) continue;
        u32 *d = osd + (g_half_y ? (y >> 1) : y) * GSTRIDE + x0, s = shade[y], bg = bg_osd(s);
        for (int i = 0; i < w; i++) d[i] = bg;
        if (r == 33) for (int i = 10; i < w - 10; i++) d[i] = over(BORDER, (u32)FADE(i, 120), s);
        if (r >= 12 && r < 34) for (int k = k0; k < n; k++) {
            int x = off + k * gap, big = gap > 60 || !((k - five) % 5); if (x >= w - 1) break;
            if (x > 0 && (big || r >= 21)) d[x - 1] = d[x] = over(INK, (u32)FADE(x, big ? 235 : 150), s);
        }
        if (r >= 21 && r < 34 && zero >= 0) for (int side = 0; side < 2; side++) for (int e = 14 + (y + side * 4) % 9; e < 76; e += 9) for (int j = 0; j < 3; j++) {
            int i = side ? end + 88 - e + j : off - e + j; if (i > 0 && i < w) d[i] = over(INK, (u32)FADE(i, 90), s); }
        if (r >= 39 && r < 42 && zero >= 0) for (int i = off + zero * gap - 9; i < off + zero * gap + 9; i++) if (i > 0 && i < w) d[i] = over(SUB, (u32)FADE(i, 210), s);
        /* Machined theme-accent center needle with precision diamond pointer cap */
        if (r >= 2 && r < 8) { int hw = 7 - r; for (int i = half - hw; i < half + hw; i++) d[i] = over(LIME, 255, 0); }
        else if (r >= 8 && r < 35) for (int i = half - 2; i < half + 2; i++) d[i] = over(LIME, 255, 0);
    }
#undef FADE
    if (g_half_y) p_osd_clean(osd + (TAPE_Y >> 1) * GSTRIDE + x0, w, 22);
    else p_osd_clean(osd + TAPE_Y * GSTRIDE + x0, w, 44);
}
static void draw_adjust(void)
{
    enum { HALF = 248 }; char b[24]; const knob *it = value_of(word); int en = !q_zh();
    draw_tape(steps(it), it->step ? 24 : 96, step_of(it, preset(it)), HALF);
    show_value(word, it, *it->val, b);
    if (changed(Z_NAME, key_of(HASH + (u32)word, b))) put_box(b, it->step || en ? 78 : 66, 40, TEXT_X, 410, TEXT_W, 88, it->step || en ? 72 : 70, 255, INK);
    if (enough()) return;
    if (changed(Z_GROUP, key_of(HASH, name_of(now_id())))) put_box(name_of(now_id()), 21, 15, TEXT_X, 380, TEXT_W, 30, 23, 235, INK);
    const char *s = say_until ? say : word == W_GRAIN
        ? (gate_grain_all == 1 ? T("全局颗粒已关闭（菜单 → 画面可改回）", "Global grain is Off (Menu -> Picture)")
           : gate_grain_all >= 2 ? T("全局颗粒生效中（菜单 → 画面可改回）", "Global grain active (Menu -> Picture)")
           : T("只写进照片，取景里看不到", "In the photo only, not in the live view"))
        : "";
    if (changed(Z_LINE, key_of(HASH + (say_until != 0) + (u32)gate_grain_all * 5u, s))) put_box(s, 20, 15, TEXT_X, 500, TEXT_W, 34, 24, (say_until || (word == W_GRAIN && gate_grain_all)) ? 255 : 200, (say_until || (word == W_GRAIN && gate_grain_all)) ? LIME : INK);
    if (changed(Z_ENDS, 1u | (u32)word << 1 | (u32)en << 5)) for (int i = 0; i < 2; i++) {
        s = ENDS[word][i + 2 * en]; if (!s) s = "";
        text_begin(80, 32); text_add(s, 20, FACE_TEXT, i ? 74 - text_w(s, 20, FACE_TEXT) : 6, 23); text_put(i ? TAPE_X + HALF - 80 : TAPE_X - HALF, 486, 190);
    }
}
static void panel_paint(int fresh)
{
    int page = word != W_FILM;
    if (fresh || page != drawn_page) {
        shade_init(!page); wipe(0, 0, GW, GH);
        if (g_style != BAG_CLASSIC) {
            if (!page) {
                if (g_cur_skin->tile) bag_tile_rect(g_cur_skin->tile, 0, 0, GW, 8, 0, 0, 0, 0);
                else if (g_style == BAG_DOT) for (int ix = 10; ix < GW - 10; ix += 8) bar(ix, 2, 4, 4, LIME, ((ix / 8) % 3 == 0) ? 235u : 85u);
            }
            if (g_cur_skin->trim) bag_trim_h(g_cur_skin->trim, 0, 572 - g_cur_skin->trim->h, GW);
            else if (g_style == BAG_DOT) for (int ix = 10; ix < GW - 10; ix += 8) bar(ix, 564, 4, 4, LIME, ((ix / 8) % 3 == 0) ? 245u : 95u);
        }
        evf_outer_dirty = 1;
        for (int i = 0; i < Z_N; i++) drawn[i] = 0;
        drawn_page = page; more = 1; return;
    }
    halo = g_light ? 0 : 150;
    for (int i = 0; i < W_N; i++) draw_word(i);
    draw_menu_word();
    if (spent >= ENOUGH) { more = 1; halo = 118; return; }
    if (page) draw_adjust(); else draw_list();
    if (!more) draw_hint();
    halo = 118;
}

/* ---- input ---- */
static void key(u32 k)
{
    if (k & K_MENU) { menu_close(); return; }
    if (k & K_FN2) { if (word != W_FILM) go(W_FILM); else menu_close(); return; }
    if (k & K_FN1) { if (word == W_FILM) original(); else reset_value(); }
    if (k & K_GROUP_PREV) go_by(-1);
    if (k & K_GROUP_NEXT) go_by(1);
    if (k & (K_UP | K_DOWN)) { int d = k & K_UP ? -1 : 1; if (word == W_FILM) gal_move(d); else go_by(d); }
    if (k & (K_LEFT | K_RIGHT)) { int d = k & K_LEFT ? -1 : 1; if (word == W_FILM) gal_hop(d); else step(d); }
}
static int t_down, t_x, t_y, t_x0, t_y0, t_moved;
static void list_finger(int x, int y, int state)
{
    int left = t_x0 < 368 && t_y0 >= LIST_Y - 16 && t_y0 < DOCK_Y;
    if (state == 3) {
        if (!left) { if (ABS(x - t_x0) > 32 || ABS(y - t_y0) > 32) t_moved = 1; return; }
        if (!t_moved && ABS(x - t_x0) >= 70 && ABS(x - t_x0) > 2 * ABS(y - t_y0)) { gal_hop(x < t_x0 ? 1 : -1); t_moved = 2; return; }      /* one series for one stroke */
        if (t_moved != 2) for (; ABS(y - t_y) >= ROW_H / 2; t_moved = 1) { int d = y < t_y ? -1 : 1; t_y += d * ROW_H / 2; gal_move(d); }      /* the mark goes with the finger */
        return;
    }
    if (y < LIST_Y - 16) { for (int i = 0; i < tab_to - tab_from; i++) if (x < tab_x[i + 1] - TAB_GAP / 2) { gal_show(tab_from + i); return; } if (tab_to < gal_ng) gal_show(tab_to); return; }
    if (!left) {
        if (gal_item(gal_g, gal_sel) > 0 && x >= FAV_X - 8 && x < FAV_X + FAV_W + 8 && y >= FAV_Y - 8 && y < FAV_Y + FAV_H + 8) { in_or_out(); return; } /* tap favorite pill: into/out of My Case! */
        if (x >= HERO_X - 8 && y >= FLOOR - TALL && y < DOCK_Y) { original(); return; } /* tap bottom-right canister: instant A/B original toggle! */
        menu_close(); return;
    }
    int at = gal_sel / ROWS * ROWS + clampi((y - LIST_Y) / ROW_H, 0, ROWS - 1); if (at >= gal_grp[gal_g].count) return;
    if (at == gal_sel && gal_item(gal_g, at) == now_id()) {
        if (x >= 294 && x < 344 && gal_grp[gal_g].kind != G_MINE && now_id() > 0) { in_or_out(); return; } /* tap pin badge: favorite/unfavorite! */
        menu_close(); return;
    }
    gal_sel = at; later(); q_due = p_ticks() | 1u; apply();
}
static void finger(int x, int y, int state)
{
    if (state == 1) { t_down = 1; t_moved = 0; t_x = t_x0 = x; t_y = t_y0 = y; return; }
    if (!t_down) return;
    if (state != 3) { t_down = 0; if (t_moved) return; if (y >= DOCK_Y) { if (x > 808) open_menu(); else go(clampi((x - 31) / 94, 0, W_N - 1)); return; } }
    if (word == W_FILM) { list_finger(x, y, state); return; }
    if (state == 3) {
        int px = value_of(word)->step ? 24 : 96;
        if (t_y0 < TOP_Y || t_y0 >= DOCK_Y) { if (ABS(x - t_x) > 32 || ABS(y - t_y) > 32) t_moved = 1; return; }
        for (; ABS(x - t_x) >= px; t_moved = 1) { int d = x < t_x ? -1 : 1; t_x += d * px; step(-d); }
        return;
    }
    if (y < TOP_Y) menu_close(); else if (x >= SIDE_X) step(x < TAPE_X ? -1 : 1);
}

/* ---- opening, time ---- */
static void panel_open(void) { gal_g = 0; enter_word(W_FILM); }
static int panel_busy(u32 t) { return (word == W_FILM && lift < 256) || tape != tape_to || (q_due && (int)(t - q_due) >= 0); }
static void panel_tick(u32 ms)
{
    if (q_due && (int)(ms - q_due) >= 0) apply();
    if (lift < 256) { int t = (int)(ms - lift_at); if (t >= RISE) lift = 256; else if (ms - frame_at >= FRAME) { int k = 256 - t * 256 / RISE; lift = 256 - (k * k >> 8) * k / 256; } }
    if (tape != tape_to && ms - frame_at >= FRAME) { int d = tape_to - tape, dt = clampi((int)(ms - frame_at), 14, 40); tape = ABS(d) < 24 ? tape_to : tape + d * dt / 48; }
    if (ms - frame_at >= FRAME) frame_at = ms;
}
