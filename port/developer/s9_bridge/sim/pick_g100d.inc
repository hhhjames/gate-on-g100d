/* Choosing a film, a LUT or a value: shared by the quick bar (S9 edition) and the Gate panel (standard edition). */
#ifndef GATE_UI
#undef menu_open
#undef menu_close
#undef menu_open_classic
#undef menu_compact
#undef menu_tick
#undef menu_animating
#undef menu_draw
#undef menu_touch
#endif

#define K_GROUP_PREV 0x10000u
#define K_GROUP_NEXT 0x20000u
#define K_REAR_PREV 0x100000u              /* the rear dial, in the Gate edition apart from up and down */
#define K_REAR_NEXT 0x200000u

void menu_close(void);
extern int hdf_level, hal_level, wb_shift_ab;
static int q_group, q_at;                      /* q_group: the film shelf, -1 = off; q_at: place on the shelf, or row of the LUT list */
static u32 q_due;                                    /* when to read what is shown from the card; 0 = it is loaded */
static int q_zh(void) { return i18n_lang() == 0; }
#ifndef GATE_UI
int quick_first = 1;
static int q_on;
static int q_active(void) { return q_on && g_open; }
static void q_engine(item *it) { (void)it; feat_apply_look(); }
static item q_sat = { "Saturation", IT_INT, 0, -1, &cfg.look_sat, 0, 0, -100, 60, 10, 0, q_engine, 0, 0, 0 };

static item *q_find(const page *p, const int *val, int depth)
{
    for (int i = 0; i < p->n; i++) {
        item *it = &p->items[i];
        if ((it->type == IT_INT || it->type == IT_CHOICE) && it->val == val) return it;
        if (it->type == IT_SUB && it->sub && depth < 2) { item *r = q_find(it->sub, val, depth + 1); if (r) return r; }
    }
    return 0;
}
#endif

/* ---- films: "off", then every shelf ---- */
static int q_film(void) { return q_group < 0 ? 0 : sh_list[q_at]; }
static void q_film_group(int d, int last)
{
    do {
        q_group += d; if (q_group >= SH_COUNT) q_group = -1; if (q_group < -1) q_group = SH_COUNT - 1;
        if (q_group < 0) { q_at = 0; return; }
        sh_n = 0; if (shelf_visible(q_group)) shelf_fill(q_group, 0);
    } while (!sh_n);
    q_at = last ? sh_n - 1 : 0;
}
/* ---- LUTs: the rows of the Live LUT list ---- */
static int q_kind(int r) { return r >= 0 && r < nlr ? menu_rows.lut.kinds[r] : LR_HEADER; }
static int q_starts(int r) { return q_kind(r) == LR_LUT && q_kind(r - 1) != LR_LUT; }
static int q_lut(void) { return q_kind(q_at) == LR_LUT ? menu_rows.lut.values[q_at] + 1 : 0; }
static void q_lut_step(int d) { do q_at = (q_at + d + nlr) % nlr; while (q_kind(q_at) != LR_LUT && q_kind(q_at) != LR_OFF); }
static void q_lut_group(int d)
{
    int r = q_at;
    if (d > 0) { while (++r < nlr && !q_starts(r)) ; q_at = r < nlr ? r : 0; return; }
    if (!r) r = nlr; else while (r > 0 && !q_starts(r)) r--;
    while (--r > 0 && !q_starts(r)) ;
    q_at = r > 0 ? r : 0;
}

#ifndef GATE_UI
static item *q_item_of(int *val)                     /* the menu's own row for a setting: range, step and what to do after a change */
{
    item *r = 0;
    for (int i = 0; i < g_ntabs && !r; i++) r = q_find(g_tabs[i], val, 0);
    return r ? r : val == &ui_lut_strength ? &lut_op_item : val == &cfg.look_sat ? &q_sat : 0;
}
#endif
