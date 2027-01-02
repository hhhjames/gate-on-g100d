/* The films and their values: what is chosen, what belongs to a film, the user's case. How it looks is in gate_films.inc,
 * the keys too. The first series is the user's own (the case), then the others follow. Every film keeps the values that were set for it. Both are kept in NOVA.CFG (film=, tune=). */
enum { SETTLE = 120, ROWS = 7, G_MAX = 32 };
enum { W_FILM, W_AMOUNT, W_WARM, W_CONTRAST, W_HIGH, W_SHADOW, W_SAT, W_GRAIN, W_N };
static const char *const WORD_ZH[W_N] = { "胶片", "浓度", "冷暖", "对比", "高光", "阴影", "饱和", "颗粒" };
static const char *const WORD_EN[W_N] = { "Film", "Amount", "Warmth", "Contrast", "Lights", "Darks", "Colour", "Grain" };
static const char *tip_text(int w)                   /* what a value does */
{
    static const char *const ZH[W_N] = { "", "这款胶片上得多重。", "负数偏冷，正数偏暖。", "明暗差得大一些，或小一些。", "只动亮部。", "只动暗部。", "颜色浓淡。", "写进照片，取景里看不到。" };
    static const char *const EN[W_N] = { "", "How much of the film is laid on.", "Minus is cooler, plus is warmer.", "Lights and darks apart, or together.", "Only the bright parts.", "Only the dark parts.", "How strong the colours are.", "In the photo, not in the live view." };
    if (w == W_GRAIN && gate_soft) return T("柔光开着，颗粒不生效。", "No grain while soft light is on.");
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
/* Fourteen films are, or were up to Gate 1.2, in the LUT pack as well as built in. Who has chosen one that is not on the card any more gets
 * the built-in film. The names are kept as their key_of, Chinese and English. */
static int film_for(const char *name)
{
    static const u32 KEY_[27] = { 0x4D2B5591u, 0x14E525FBu, 0x7D999AC5u, 0x09D1FEDBu, 0x61C60DE9u, 0xCD0C41BFu, 0x78705355u, 0x91001B25u, 0x4ADF6CBBu, 0xFFE2F88Bu, 0x7D505417u, 0x0ABB6229u, 0x8ED30A3Fu, 0x40816CB9u, 0x90D3989Fu, 0x9B0C1C6Fu, 0x2281D1C5u, 0x31BF0355u, 0x7922880Bu, 0xB454C7C5u, 0x118CDB63u, 0x4101B703u, 0xE3C2AC05u, 0xFD2DB4A7u, 0x2F231967u, 0xD08AEAE5u, 0x212A7E57u };
    static const u8 FILM_[27] = { 4, 4, 10, 10, 11, 11, 36, 36, 67, 26, 26, 34, 34, 29, 29, 27, 27, 15, 15, 46, 46, 74, 74, 73, 73, 70, 70 };
    u32 h = key_of(HASH, name); for (int i = 0; i < N(KEY_); i++) if (KEY_[i] == h) return FILM_[i];
    return 0;
}

/* ---- the values that belong to a film ---- */
enum { T_VAR, T_AMOUNT, T_WARM, T_CONTRAST, T_HIGH, T_SHADOW, T_SAT, T_GRAIN, T_N, TUNES = 40, CASE = 11 };
static const signed char T_LO[T_N] = { 0, 0, -12, -50, -50, -50, -100, 0 }, T_HI[T_N] = { 4, 100, 12, 50, 50, 50, 60, 4 };
typedef struct { film_ref f; signed char v[T_N]; } tune_rec;
static tune_rec tunes[TUNES]; static int tune_n;
static film_ref mine[CASE]; static int mine_n;       /* the user's case; -1: nothing was ever chosen */
static short card_of[96];                            /* a film that the pack of the card has too: that LUT, from 1. It stands in the place of the built-in one */
static void card_films(void)
{
    p_memset(card_of, 0, sizeof card_of);
    for (int i = 0; i < n_luts; i++) if (lut_group[i] >= N_LUT_GROUPS && lut_group[i] < N_LUT_GROUPS + g100d_my_groups()) { int f = film_for(lut_name[i]); if (f) card_of[f] = (short)(i + 1); }
}
static int card_id(int f) { return card_of[f] ? CAN_LUT + card_of[f] - 1 : 0; }
int gate_film_for(const char *name) { int f = film_for(name), c; card_films(); c = card_id(f); return c ? c : f; }      /* 0: none of them */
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
    if (!gate_films && n_luts > 0) {
        int n = n_luts < 5 ? n_luts : 5;
        for (mine_n = 0; mine_n < n; mine_n++) ref_set(&mine[mine_n], CAN_LUT + mine_n);
        return;
    }
    card_films(); for (mine_n = 0; mine_n < 5; mine_n++) { int f = FIRST[mine_n], c = card_id(f); ref_set(&mine[mine_n], c ? c : f); }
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
static void take_film(film_ref *f, int look, const char *s)
{
    f->look = (short)look; take_name(s, f->lut); if (look || !f->lut[0] || ref_id(f) >= 0) return;
    if ((look = gate_film_for(f->lut)) != 0) ref_set(f, look);
}
int gate_cfg_line(const char *key, int n, const char *s)
{
    film_ref f; signed char v[T_N]; int x;
#define KEY(a, b, c, d) (key[0] == a && key[1] == b && key[2] == c && key[3] == d)
    if (n == 4 && KEY('c', 'a', 's', 'e')) { mine_n = 0; return 1; }
    if (n == 4 && KEY('f', 'i', 'l', 'm')) {
        if (!take_num(&s, &x) || x < 0 || x > look_count()) return 1;
        take_film(&f, x, s); if (mine_n >= 0 && (f.look > 0) != (f.lut[0] != 0)) mine_add(&f);
        return 1;
    }
    if (n == 4 && KEY('t', 'u', 'n', 'e')) {
        if (!take_num(&s, &x) || x < 0 || x > look_count()) return 1;
        int look = x;
        for (int t = 0; t < T_N; t++) { if (!take_num(&s, &x)) return 1; v[t] = (signed char)(x >= T_LO[t] && x <= T_HI[t] ? x : t_default(t)); }
        take_film(&f, look, s); if (!f.look || !f.lut[0]) tune_put(&f, v);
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
    if (n == 7 && KEY('b', 'u', 'i', 'l')) { gate_films = s[0] == '0' ? 0 : s[0] == '1' && s[1] == '6' ? 1 : 255; return 1; }       /* up to Gate 1.2: seven kinds of film */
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

/* ---- the series ----
 * Every film stands in one of them, and only there: first the user's own, then the series of the card in their order. A built-in
 * film joins the series of its kind; a kind the card does not have follows behind them by itself. Where the pack of the card has
 * the same film, the one of the card stands there alone. */
enum { G_FILMS, G_LUTS, G_MINE, G_CARD, GAL_ALL = 320 };
enum { S_LUMIX, S_KODAK, S_FUJI, S_FUJI_X, S_RARE, S_INSTANT, S_BW, S_CINE, S_N };                       /* the bits of gate_films, too */
static const struct { const char *zh, *en; u8 last, film[9]; } SERIES[S_N] = {      /* last: they stand behind the LUTs of the card */
    { "LUMIX", "LUMIX", 1, { 92, 90, 91, 93, 94, 95 } },                 /* Like709, Cinelike D, V, HLG, V-709, V-Log L */
    { "柯达", "Kodak", 0, { 4, 1, 8, 9, 10, 11, 36, 38 } },              /* Portra 400, 160, 800, Ektar 100, Gold 200, UltraMax 400, Kodachrome 64, Ektachrome E100GX */
    { "富士胶卷", "Fuji Film", 0, { 15, 17, 20, 22, 27, 28, 29, 32 } },  /* Pro 400H, Reala 100, Superia 400, 1600, Velvia 50, 100, Provia 100F, Astia 100F */
    { "富士直出", "Fuji X", 0, { 26, 34 } },                             /* Classic Neg, Classic Chrome */
    { "小众胶卷", "Rare Film", 1, { 24, 43, 75, 78, 80 } },              /* Vista 200, Precisa 100, Redscale 100, X-Pro Slide 200, Aerochrome */
    { "拍立得", "Instant", 1, { 79 } },                                  /* 600 */
    { "黑白", "Black & White", 0, { 45, 48, 46, 44, 66 } },              /* Tri-X 400, T-MAX 400, HP5 Plus, Acros 100, L.Monochrome D */
    { "电影", "Cinema", 0, { 67, 68, 70, 69, 71, 73, 74, 72 } },         /* 800T, 50D, Vision3 500T, 250D, Eterna 250D, 2383, 3513, Bleach Bypass */
};
typedef struct { u8 kind, gid; short start, count; } gal_grp_t;
static gal_grp_t gal_grp[G_MAX]; static short gal_ids[GAL_ALL];
static int gal_ng, gal_n, gal_g, gal_sel;

static int series_of(const char *name) { for (int s = 0; s < S_N; s++) if (s_eq(name, SERIES[s].zh) || s_eq(name, SERIES[s].en)) return s; return -1; }
static int series_lut(int i)                         /* where a LUT of NOVALUTS.BIN stands; -1: nowhere, the films have it or something better */
{
    const char *s = lut_name[i];
    if (lut_group[i] == 8) return s_eq(s, "X-T3 ProNeg Hi") || s_eq(s, "X-T3 ProNeg Std") ? S_FUJI_X : -1;
    return lut_group[i] == 5 && (s_eq(s, "Fuji FP-100C") || s_eq(s, "Polaroid 669")) ? S_INSTANT : -1;
}
static void gal_open(int kind, int gid)              /* a series that stayed empty makes room for the next */
{
    if (gal_ng && !gal_grp[gal_ng - 1].count) gal_ng--;
    gal_grp_t *g = &gal_grp[gal_ng++]; g->kind = (u8)kind; g->gid = (u8)gid; g->start = (short)gal_n; g->count = 0;
}
static void gal_put(int id) { if (gal_n < GAL_ALL) { gal_ids[gal_n++] = (short)id; gal_grp[gal_ng - 1].count++; } }
static void gal_luts(int group, int s)               /* s: the series it is, or -1; what stands among its films already is left out */
{
    for (int i = 0; i < n_luts; i++) if (lut_group[i] == group) {
        int there = 0; if (s >= 0 && gate_films >> s & 1) for (const u8 *f = SERIES[s].film; *f; f++) there |= card_id(*f) == CAN_LUT + i;
        if (!there) gal_put(CAN_LUT + i);
    }
}
static void gal_built_in(int s, int group)           /* group: the one of the card that is this series, or -1 */
{
    if (!(gate_films >> s & 1)) return;
    for (const u8 *f = SERIES[s].film; *f; f++) { int c = card_id(*f); if (!c) gal_put(*f); else if (lut_group[c - CAN_LUT] == group) gal_put(c); }
    for (int i = 0; i < n_luts; i++) if (series_lut(i) == s) gal_put(CAN_LUT + i);
}
static void gal_build(void)
{
    u32 done = 0; gal_ng = gal_n = 0; card_films(); mine_first();
    gal_open(G_MINE, 0); gal_put(0); for (int i = 0; i < mine_n; i++) { int id = ref_id(&mine[i]); if (id > 0) gal_put(id); }
    for (int g = 0; g < g100d_my_groups(); g++) {
        int s = series_of(g100d_lut_group_name(N_LUT_GROUPS + g)); if (s >= 0 && done >> s & 1) s = -1;
        gal_open(G_LUTS, g);
        if (s >= 0 && !SERIES[s].last) gal_built_in(s, N_LUT_GROUPS + g);
        gal_luts(N_LUT_GROUPS + g, s);
        if (s >= 0) { done |= 1u << s; if (SERIES[s].last) gal_built_in(s, N_LUT_GROUPS + g); }
    }
    gal_open(G_CARD, 0); gal_luts(LUT_GROUP_CARD, -1); for (int f = n_looks + 1; f <= look_count(); f++) gal_put(f);
    for (int s = 0; s < S_N; s++) if (!(done >> s & 1)) { gal_open(G_FILMS, s); gal_built_in(s, -1); }
    if (!gal_grp[gal_ng - 1].count) gal_ng--;
}
static int gal_item(int gi, int idx) { return gi < 0 || gi >= gal_ng || idx < 0 || idx >= gal_grp[gi].count ? 0 : gal_ids[gal_grp[gi].start + idx]; }
static const char *series_name(const char *name) { int s = series_of(name); return s < 0 ? tr(name) : T(SERIES[s].zh, SERIES[s].en); }
static const char *gal_title(int gi)
{
    const gal_grp_t *g = &gal_grp[gi];
    return g->kind == G_MINE ? T("片匣", "My case") : g->kind == G_CARD ? tr("On the card") : series_name(g->kind == G_LUTS ? g100d_lut_group_name(N_LUT_GROUPS + g->gid) : SERIES[g->gid].en);
}
static const char *title_of(int id)                  /* the series of a film, for the list of the pictures */
{
    if (id >= CAN_LUT) { int i = id - CAN_LUT, s = series_lut(i); return series_name(s < 0 ? g100d_lut_group_name(lut_group[i]) : SERIES[s].en); }
    for (int s = 0; s < S_N; s++) for (const u8 *f = SERIES[s].film; *f; f++) if (*f == id) return T(SERIES[s].zh, SERIES[s].en);
    return film_brand(id);
}
static int gal_find(int gi, int id) { for (int i = 0; i < gal_grp[gi].count; i++) if (gal_item(gi, i) == id) return i; return -1; }
static void gal_locate(int id)                       /* where the shelf is now, if the film is there; else the first case that has it */
{
    int g = gal_g, at; gal_build();
    if (g < gal_ng && (at = gal_find(g, id)) >= 0) { gal_sel = at; return; }
    for (int once = 0; once < 2; once++) {           /* a built-in film that was chosen before: where the one of the card stands now */
        for (g = 0; g < gal_ng; g++) if ((at = gal_find(g, id)) >= 0) { gal_g = g; gal_sel = at; return; }
        if (id <= 0 || id >= N(card_of) || !(id = card_id(id))) break;
    }
    gal_g = gal_sel = 0;
}

/* ---- choosing & applying ---- */
static int back_id;                                  /* Fn1: the film that comes back */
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
