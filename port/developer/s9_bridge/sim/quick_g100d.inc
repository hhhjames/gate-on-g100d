/* Quick bar: a strip at the bottom of the live view to choose the film, the LUT and their strengths while the whole
 * picture stays visible. Included at the end of menu_g100d_port.c; the names the rest of NOVA calls (menu_draw, ...)
 * are defined here and pass on to the menu when the bar is not shown.
 *
 *   dial, left / right   next film, LUT or value        front dial   next group of films or LUTs
 *   up / down            next tab                       Fn1          this tab back to off / default
 *   SET, PLAY            done                           Fn2          put everything back and close
 *   DISP                 NOVA's full menu               touch        tabs, arrows, drag sideways; the picture = done */
#include "pick_g100d.inc"

#define Q_Y     366                                  /* the strip */
#define Q_MID   404                                  /* below the tabs */
#define Q_SETTLE 140                                 /* ms without a click before a film or LUT is read from the card */
#define Q_MENU_X 624

static int q_tab, q_touch, q_moved, q_ref;

enum { Q_FILM, Q_LUT, Q_FILM_S, Q_LUT_S, Q_N = 12 };
static const struct { const char *zh, *en; int *val; } Q_TAB[Q_N] = {
    { "胶片", "Film", &cfg.look }, { "LUT", "LUT", &cfg.lut }, { "胶片强度", "Film %", &cfg.look_strength }, { "LUT 强度", "LUT %", &ui_lut_strength },
    { "冷暖", "Warmth", &wb_shift_ab }, { "对比", "Contrast", &cfg.t_contrast }, { "高光", "Highlights", &cfg.t_highlights }, { "阴影", "Shadows", &cfg.t_shadows },
    { "饱和", "Saturation", &cfg.look_sat }, { "颗粒", "Grain", &cfg.grain }, { "柔光", "Diffusion", &hdf_level }, { "光晕", "Halation", &hal_level },
};
static item *q_item[Q_N]; static int q_old[Q_N], q_old_var;

static const char *q_label(int t) { return q_zh() ? Q_TAB[t].zh : Q_TAB[t].en; }
static int q_default(int t) { return t == Q_FILM_S || t == Q_LUT_S ? 100 : 0; }
static int q_shown(int t) { return t == Q_FILM_S ? cfg.look > 0 : t == Q_LUT_S ? cfg.lut > 0 : t < Q_FILM_S || q_item[t]; }

static void q_enter(int t)
{
    q_tab = t; q_due = 0;
    if (t == Q_FILM) { int f = cfg.look; if (f > 0 && f <= look_count()) { q_group = shelf_of(f); q_at = shelf_fill(q_group, f); } else { q_group = -1; q_at = 0; } }
    if (t == Q_LUT) { build_lut(); q_at = 0; for (int r = 0; r < nlr; r++) if (q_kind(r) == LR_LUT && menu_rows.lut.values[r] == cfg.lut - 1) q_at = r; }
}
static void q_apply(void)                            /* load what the bar shows */
{
    if (!q_due) return;
    q_due = 0;
    if (q_tab == Q_FILM) { if (q_film() != cfg.look) load_film(q_film()); }
    else if (q_tab == Q_LUT) { int want = q_lut(); if (want != cfg.lut) feat_lut_select(want); if (cfg.lut != want) { ui_toast_show(feat_status(), 2500, now); q_enter(Q_LUT); } lp_idx = -2; }
}
static void q_step(int d, int group)
{
    if (q_tab == Q_FILM) {
        if (group) q_film_group(d, 0);
        else if (q_group < 0 || q_at + d < 0 || q_at + d >= sh_n) q_film_group(d, d < 0);
        else q_at += d;
    } else if (q_tab == Q_LUT) { if (group) q_lut_group(d); else q_lut_step(d); }
    else { change(q_item[q_tab], d); ui_toast_show("", 0, now); return; }        /* the bar shows the value itself */
    q_due = p_ticks() + Q_SETTLE; if (!q_due) q_due = 1;
}
static void q_go(int d) { q_apply(); int t = q_tab; do t = (t + d + Q_N) % Q_N; while (!q_shown(t)); q_enter(t); }
static void q_reset(void)
{
    if (q_tab == Q_FILM) { q_group = -1; q_at = 0; q_due = p_ticks() | 1; }
    else if (q_tab == Q_LUT) { q_at = 0; q_due = p_ticks() | 1; }
    else { item *it = q_item[q_tab]; *it->val = q_default(q_tab); it->changed(it); ui_toast_show("", 0, now); }
}
static void q_cancel(void)
{
    int changed = q_old_var != cfg.film_var; q_due = 0;
    for (int t = 0; t < Q_N; t++) changed |= *Q_TAB[t].val != q_old[t];
    if (changed) {
        feat_lut_select(0); for (int t = 0; t < Q_N; t++) *Q_TAB[t].val = q_old[t];
        cfg.film_var = q_old_var; feat_lut_select(q_old[Q_LUT]); feat_grain_changed();
    }
    menu_close();
}
static void q_full(void) { q_apply(); q_on = 0; compact = 0; sp = 0; enter(0); }
static void q_open(void)
{
    q_on = 1; q_touch = 0;
    for (int t = Q_FILM_S; t < Q_N; t++) if (!q_item[t]) q_item[t] = q_item_of(Q_TAB[t].val);
    for (int t = 0; t < Q_N; t++) q_old[t] = *Q_TAB[t].val;
    q_old_var = cfg.film_var;
    q_enter(q_shown(q_tab) ? q_tab : Q_FILM);
}

/* ---- drawing ---- */
static short q_x[Q_N], q_w[Q_N];                     /* the tabs on screen, w = 0: not shown */
static void q_layout(void)                           /* once per frame: keeps the current tab in view */
{
    int x = 12, view = Q_MENU_X - 8;
    for (int t = 0; t < Q_N; t++) { q_x[t] = (short)x; q_w[t] = (short)(q_shown(t) ? g_textb_w(&F_SM, q_label(t), 0) + 28 : 0); x += q_w[t]; }
    int off = clampi(q_x[q_tab] + q_w[q_tab] / 2 - view / 2, 0, x > view ? x - view : 0);
    for (int t = 0; t < Q_N; t++) q_x[t] = (short)(q_x[t] - off);
}
static void q_arrow(int cx, int cy, int d) { for (int k = -1; k < 2; k += 2) g_line8((cx - d * 6) * 256, (cy + k * 12) * 256, (cx + d * 6) * 256, cy * 256, 800, C_TEXT2); }
static void q_side(int right, const char *s) { if (s) g_textb_cfit(&F_SM, right ? 596 : 124, Q_MID + 50, s, C_TEXT2, 0, 128); }
static void q_draw(void)
{
    char big[64], top[64], idx[24]; big[0] = top[0] = idx[0] = 0; int n = 0, at = 0, cy = Q_MID + 38;
    g_clear(0);
    if (!band_vis(Q_Y, SCR_H)) return;
    g_fill(0, Q_Y, SCR_W, SCR_H - Q_Y, ALPHA(ui_gray(10), 208));
    if (band_vis(Q_Y, Q_MID)) {
        g_clip(0, Q_Y, Q_MENU_X - 8, Q_MID - Q_Y);
        for (int t = 0; t < Q_N; t++) {
            int x = q_x[t], w = q_w[t]; if (!w || x + w < 0 || x > Q_MENU_X) continue;
            g_textb_c(&F_SM, x + w / 2, Q_Y + 25, q_label(t), t == q_tab ? C_ACCENT : C_TEXT2, 0);
            if (t == q_tab) g_fill(x + 14, Q_Y + 33, w - 28, 3, C_ACCENT);
            else if (*Q_TAB[t].val != q_default(t)) g_fill(x + w / 2 - 3, Q_Y + 33, 6, 3, C_TEXT);        /* in use */
        }
        g_noclip();
        g_rrect(Q_MENU_X, Q_Y + 5, 84, 28, 14, ui_gray(56));
        g_textb_c(&F_SM, Q_MENU_X + 42, Q_Y + 25, q_zh() ? "菜单" : "Menu", C_TEXT, 0);
    }
    g_fill(0, Q_MID, SCR_W, 1, ALPHA(C_LINE, 160));
    if (!band_vis(Q_MID, SCR_H)) return;

    q_arrow(32, cy, -1); q_arrow(SCR_W - 32, cy, 1);
    if (q_tab == Q_FILM) {
        int f = q_film(); s_cat(big, f ? film_name(f) : tr("Camera style"));
        if (q_group < 0) s_cat(top, q_zh() ? "不加胶片" : "No film");
        else {
            s_cat(top, tr(shelf_names[q_group])); if (f) { s_cat(top, " · "); s_cat(top, tr(film_brand(f))); }
            n = sh_n; at = q_at;
            q_side(0, q_at ? film_name(sh_list[q_at - 1]) : 0); q_side(1, q_at + 1 < sh_n ? film_name(sh_list[q_at + 1]) : 0);
        }
    } else if (q_tab == Q_LUT) {
        int l = q_lut(); s_cat(big, l ? lut_name[l - 1] : tr("Off"));
        s_cat(top, l ? tr(g100d_lut_group_name(lut_group[l - 1])) : q_zh() ? "不加 LUT" : "No LUT");
        if (l) {
            int a = q_at, b = q_at; while (!q_starts(a)) a--; while (q_kind(b + 1) == LR_LUT) b++;
            n = b - a + 1; at = q_at - a;
            q_side(0, at ? lut_name[menu_rows.lut.values[q_at - 1]] : 0); q_side(1, q_at < b ? lut_name[menu_rows.lut.values[q_at + 1]] : 0);
        }
    } else {
        const item *it = q_item[q_tab]; value_text(it, big);
        if (it->type == IT_INT) ui_slider(200, 320, Q_MID + 60, ((*it->val - it->min) << 12) / (it->max - it->min), it->min < 0 ? (-it->min << 12) / (it->max - it->min) : 0, 0, 1);
        else s_cat(top, q_zh() ? "只影响 JPEG 照片" : "JPEG photos only");
    }
    if (n) { int k = fmt_int(idx, at + 1); idx[k] = '/'; fmt_int(idx + k + 1, n); s_cat(top, "   "); s_cat(top, idx); }
    if (top[0]) g_textb_cfit(&F_XS, 360, Q_MID + 23, top, C_TEXT2, 0, 420);
    g_textb_cfit(&F_LG, 360, Q_MID + (top[0] ? 56 : 38), big, q_due ? C_TEXT2 : C_TEXT, 0, 320);
}

/* ---- input ---- */
static void q_key(u32 k)
{
    if (k & (K_MENU | K_PLAY)) { menu_close(); return; }
    if (k & K_FN2) { q_cancel(); return; }
    if (k & K_DISP) { q_full(); return; }
    if (k & K_FN1) q_reset();
    if (k & K_UP) q_go(-1);
    if (k & K_DOWN) q_go(1);
    if (k & K_LEFT) q_step(-1, 0);
    if (k & K_RIGHT) q_step(1, 0);
    if (k & K_GROUP_PREV) q_step(-1, 1);
    if (k & K_GROUP_NEXT) q_step(1, 1);
}
static void q_finger(int x, int y, int state)
{
    if (state == 1) { q_touch = y >= Q_MID ? 3 : y >= Q_Y - 24 ? 2 : 1; q_moved = 0; q_ref = x; return; }
    if (!q_touch) return;                            /* the finger was down before the bar opened */
    if (state == 3) {
        int px = q_tab <= Q_LUT ? 80 : 28;           /* drag sideways: the row follows the finger */
        if (q_touch == 3) for (; ABS(x - q_ref) >= px; q_moved = 1) { int d = x < q_ref ? -1 : 1; q_ref += d * px; q_step(q_tab <= Q_LUT ? -d : d, 0); }
        else if (ABS(x - q_ref) > 24) q_moved = 1;
        return;
    }
    int z = q_touch; q_touch = 0;
    if (q_moved) return;
    if (z == 1) { menu_close(); return; }
    if (z == 3) { if (x < 200) q_step(-1, 0); else if (x > SCR_W - 200) q_step(1, 0); return; }
    if (x >= Q_MENU_X - 8) { q_full(); return; }
    for (int t = 0; t < Q_N; t++) if (x >= q_x[t] && x < q_x[t] + q_w[t]) { q_apply(); q_enter(t); return; }
}

/* ---- what the rest of NOVA calls ---- */
void menu_open_classic(void) { core_menu_open_classic(); q_on = 0; if (quick_first && g_open) q_open(); }
void menu_open(void) { core_menu_open(); q_on = 0; if (quick_first && g_open && !s9_enabled) q_open(); }
void menu_close(void) { if (q_active()) q_apply(); core_menu_close(); }
int menu_compact(void) { return q_active() || core_menu_compact(); }
int menu_top(void) { return q_active() && !ui_toast_active(now) ? Q_Y : 0; }
int menu_animating(void) { return q_active() ? (q_due && (int)(p_ticks() - q_due) >= 0) || ui_toast_active(now) : core_menu_animating(); }
void menu_draw(void) { if (q_active()) { q_draw(); ui_toast_draw(now); } else core_menu_draw(); }
void menu_touch(int x, int y, int state) { if (q_active()) q_finger(x, y, state); else core_menu_touch(x, y, state); }
void menu_tick(u32 ms)
{
    if (!q_active()) { core_menu_tick(ms); return; }
    g_open = 0; core_menu_tick(ms); g_open = 1;      /* only the clock and the theme: the home screen behind stays asleep */
    if (toast_pending) { ui_toast_show(toast_pending, 1500, now); toast_pending = 0; }
    if (q_due && (int)(p_ticks() - q_due) >= 0) q_apply();
    q_layout();
}
int g100d_quick_open(void) { return q_active(); }
int g100d_menu_dial_horiz(void) { return q_active() || core_dial_horiz(); }
void g100d_menu_key(u32 pressed, u32 held)
{
    if (!menu_is_open()) return;
    if (q_active()) { q_key(pressed); return; }
    if ((pressed & K_PLAY) && (stk[sp].scr != SC_SHELF || compact)) { menu_close(); return; }
    menu_key(pressed, pressed & K_PLAY ? K_PLAY : held);
}
