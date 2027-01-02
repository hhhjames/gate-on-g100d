/* The films and their values: what is chosen, what belongs to a film, the user's case. How it looks is in gate_films.inc,
 * the keys too. The first series is the user's own (the case), then the LUTs of the user, the built-in films and the LUTs
 * of the pack. Every film keeps the values that were set for it. Both are kept in NOVA.CFG (film=, tune=). */
enum { SETTLE = 120, ROWS = 7, G_MAX = 32 };
enum { W_FILM, W_AMOUNT, W_WARM, W_CONTRAST, W_HIGH, W_SHADOW, W_SAT, W_GRAIN, W_N };
static const char *const WORD_ZH[W_N] = { "胶片", "浓度", "冷暖", "对比", "高光", "阴影", "饱和", "颗粒" };
static const char *const WORD_EN[W_N] = { "Film", "Amount", "Warmth", "Contrast", "Lights", "Darks", "Colour", "Grain" };
static const char *tip_text(int w)                   /* what a value does */
{
    static const char *const ZH[W_N] = { "", "这款胶片上得多重。", "负数偏冷，正数偏暖。", "明暗拉开或收拢。", "只动亮部。", "只动暗部。", "颜色浓淡。", "写进照片，取景里看不到。" };
    static const char *const EN[W_N] = { "", "How much of the film is laid on.", "Minus is cooler, plus is warmer.", "Lights and darks apart, or together.", "Only the bright parts.", "Only the dark parts.", "How strong the colours are.", "In the photo, not in the live view." };
    if (w == W_GRAIN && gate_grain_all) return gate_grain_all == 1 ? T("菜单里关掉了全部颗粒。", "All grain is off in the menu.") : T("菜单里定了统一的颗粒。", "The menu sets one grain for all films.");
    return T(ZH[w], EN[w]);
}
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
    for (int i = n_luts; i-- > 0;) if (s_eq(lut_name[i], r->lut)) return CAN_LUT + i;      /* from the end: a LUT of the user may be called like a built-in one */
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
static int tape, tape_to;                            /* the needle: where it is and where it goes, 1/256 of a step */
static int turning;                                  /* the scale of the value is shown, not its word */
static int raw;                                      /* Fn1: the picture without the film that is chosen */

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
    const gal_grp_t *g = &gal_grp[gi];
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
static int back_id;                                  /* Fn1: the film that comes back */
static void hop(int dir);
static void later(void) { raw = 0; say_until = 0; q_due = p_ticks() + SETTLE; if (!q_due) q_due = 1; }
static void choose(int id)
{
    if (id == now_id()) return;
    int was = now_id(); tune_keep(); load_id(id);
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
    word = w; q_due = 0; say_until = 0; turning = raw = 0;
    if (w == W_FILM) gal_locate(now_id());
    tape_aim(1);
}
static void gal_move(int d)
{
    if (!gal_ng) return;
    gal_sel += d;
    if (gal_sel < 0) { hop(-1); gal_g = (gal_g + gal_ng - 1) % gal_ng; gal_sel = gal_grp[gal_g].count - 1; }
    else if (gal_sel >= gal_grp[gal_g].count) { hop(1); gal_g = (gal_g + 1) % gal_ng; gal_sel = 0; }
    later();
}
static void gal_show(int g)                          /* the first film of a series; in the user's own the first after "original" */
{
    if (g < 0 || g >= gal_ng) return;
    int d = (g - gal_g + gal_ng) % gal_ng; if (d) hop(2 * d <= gal_ng ? 1 : -1);
    gal_g = g; int at = gal_find(gal_g, now_id());
    gal_sel = at >= 0 ? at : gal_grp[gal_g].kind == G_MINE && gal_grp[gal_g].count > 1; later();
}
static void gal_hop(int d) { if (gal_ng) gal_show((gal_g + d + gal_ng) % gal_ng); }
static void step(int d)
{
    say_until = 0;
    if (word == W_FILM) { gal_move(d); return; }
    turning = 1; const knob *it = value_of(word); int v = at_step(it, clampi(step_of(it, *it->val) + d, 0, steps(it) - 1));
    if (v == *it->val) return;
    turn(it, v); tape_aim(0);
}
static void original(void)                           /* the picture without a film, and back; the list stays where it is */
{
    apply(); int id = now_id();
    if (id) { back_id = id; choose(0); raw = gal_item(gal_g, gal_sel) != 0; }
    else if (back_id) { choose(back_id); raw = 0; if (now_id() != gal_item(gal_g, gal_sel)) gal_locate(now_id()); }
}
static void in_or_out(void)                          /* the film goes into the user's case, or out of it */
{
    apply(); int id = now_id(), at = mine_find(id); film_ref f;
    if (!id) return;
    if (at >= 0) { for (mine_n--; at < mine_n; at++) p_memcpy(&mine[at], &mine[at + 1], sizeof *mine); tell(T("已从片匣取出", "Out of the case"), 1500); }
    else { ref_set(&f, id); tell(mine_add(&f) ? T("已放进片匣", "In the case") : T("片匣满了，先取出一盒", "The case is full"), 1500); }
    gal_locate(id);
}
static void reset_value(void) { say_until = 0; turning = 1; const knob *it = value_of(word); turn(it, preset(it)); tape_aim(0); }
static void unpeek(void) { disp_at = 0; if (peek) { peek = 0; say_until = 0; if (!in_menu) feat_peek(0); else stale = 1; } }

/* ---- what a film is, in words ---- */
void gate_theme_changed(void) { stale = 1; skin_sync(); if (in_menu) skin_want(); }
void gate_shelves_changed(void) { gal_locate(now_id()); stale = 1; }
static void tone_text(u32 c, char *b)                /* what tools/lut_tone.py measured, in words */
{
    static const char *const TINT[6][2] = { { "", "" }, { "暖调", "warm" }, { "冷调", "cool" }, { "偏绿", "green" }, { "偏品红", "magenta" }, { "暗冷亮暖", "cool shadows, warm lights" } };
    static const char *const COLOR[4][2] = { { "黑白", "black and white" }, { "淡彩", "pale colour" }, { "自然色", "natural colour" }, { "浓彩", "rich colour" } };
    static const char *const HARD[4][2] = { { "低反差", "soft" }, { "", "" }, { "高反差", "hard" }, { "", "" } };
    int en = !q_zh(); const char *part[4] = { TINT[(c >> 2 & 7) % 6][en], COLOR[c >> 5 & 3][en], HARD[c & 3][en], c & 0x80 ? T("灰黑位", "lifted blacks") : "" };
    for (int i = 0; i < 4; i++) if (part[i][0]) { if (b[0]) s_cat(b, T("，", ", ")); s_cat(b, part[i]); }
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
