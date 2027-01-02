/* The interface of the Gate edition. It stands in for NOVA's menu.c, ui.c and quick bar and offers the names the rest
 * of NOVA calls (menu.h):
 *   gate_stage.inc   how it draws: things, pieces, letters, lines, pictures
 *   gate_theme.inc   the eight themes; the stuff of the menu comes from the card, GATESKIN.BIN
 *   pick_g100d.inc   walking through films and LUTs
 *   gate_g100d.inc   the films and the values that belong to them
 *   gate_box.inc     the boxes of the films in every size
 *   gate_show.inc    every kind of thing that can stand there
 *   gate_films.inc   the first level: the films and their values, bare on the picture
 *   gate_menu.inc    the second level: the camera and five pockets of settings (the rows are in gate_rows.inc)
 *   gate_tables.inc  notes on the films, colours of the LUTs (gate_tables.py)
 * Only what changed is drawn, piece by piece, see gate_stage.inc. */
#include "gate.h"
#include "preview_version.h"
#include "feat.h"
#include "can.h"
#include "i18n.h"
#include "lutgroups.h"
int g100d_my_groups(void);
const char *g100d_lut_group_name(int g);
int g100d_lut_tone(int lut, u16 *t);
int g100d_my_box_load(int lut_idx, u8 *dst1572);      /* the cover in 48 x 64, or in 96 x 128; 0 = there is none */
int g100d_my_big_load(int lut_idx, u8 *dst6180);
const char *g100d_sound_name(void);
#define N(a) ((int)(sizeof(a) / sizeof *(a)))
#include "gate_tables.inc"

#define ABS(v) ((v) < 0 ? -(v) : (v))
#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
static inline int clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
static int s_eq(const char *a, const char *b) { while (*a && *a == *b) a++, b++; return *a == *b; }
char *s_cat(char *d, const char *s) { while (*d) d++; while ((*d = *s++)) d++; return d; }
int fmt_int(char *d, int v)
{
    char t[12]; int n = 0, k = 0; u32 u = v < 0 ? (u32)-v : (u32)v;
    do { t[n++] = (char)('0' + u % 10); u /= 10; } while (u);
    if (v < 0) d[k++] = '-';
    while (n) d[k++] = t[--n];
    d[k] = 0; return k;
}

int menu_touch_on, quick_first;                      /* settings of the other editions: kept in NOVA.CFG, not used here */
int ui_lut_strength;
static int g_open; static u32 now;                   /* the time of the last menu_tick */

/* ---- the films, shelf by shelf, and the LUTs with their groups ---- */
enum { MAXR = MAXLUT + 40, LR_OFF = 0, LR_HEADER, LR_LUT };
static struct { struct { u8 kinds[MAXR]; short values[MAXR]; } lut; } menu_rows; static int nlr;
static int sh_list[160], sh_n, sh_group;
static const char *film_name(int f) { if (f <= 0) return ""; const filmspec *s = can_spec(f); return s->stock[0] ? s->stock : look_get(f)->name; }
static const char *film_brand(int f) { return f > n_looks ? "MY LOOKS" : can_spec(f)->brand; }
static int brand_rank(const char *b)
{
    static const char *const order[] = { "KODAK", "FUJIFILM", "CINESTILL", "ILFORD", "AGFA", "LOMOGRAPHY", "ROLLEI", "POLAROID", "NOVA LAB", "LUMIX" };
    for (int i = 0; i < 10; i++) if (s_eq(order[i], b)) return i;
    return 10;
}
static int film_cmp(int a, int b)                    /* by brand, then stock, then source */
{
    if (!a || !b) return a ? 1 : b ? -1 : 0;
    const filmspec *x = can_spec(a), *y = can_spec(b); int r = brand_rank(x->brand) - brand_rank(y->brand); if (r) return r;
    const char *p = x->stock, *q = y->stock; while (*p && *p == *q) p++, q++;
    return *p != *q ? (u8)*p - (u8)*q : a - b;
}
static int shelf_of(int f) { return f > n_looks ? SH_CARD : f ? can_spec(f)->shelf : SH_LUMIX; }
static int shelf_bit(int g)
{
    if (g == SH_COLOUR)   return 1 << 0;
    if (g == SH_SLIDE)    return 1 << 1;
    if (g == SH_CINE)     return 1 << 2;
    if (g == SH_BW)       return 1 << 3;
    if (g == SH_LUMIX)    return 1 << 4;
    if (g == SH_CREATIVE) return 1 << 5;
    return 0;
}
static int shelf_visible(int g)
{
    if (g == SH_CARD) return look_count() > n_looks;
    int b = shelf_bit(g);
    return b ? ((gate_builtin_mask & b) != 0) : 0;
}
/* Curated zero-filler built-in selection: every kept roll is an undisputed classic (43 icons from 96).
 * Any older film ID stored in NOVA.CFG still loads seamlessly via `f == want`! */
static int film_curated(int f)
{
    static const u8 KEEP[] = {
        /* 彩色负片 (12): Portra 160/400/800, Ektar 100, Gold 200, UltraMax 400, Pro 400H, Reala 100, Superia 400/1600, Vista 200, Classic Neg */
        1, 4, 8, 9, 10, 11, 15, 17, 20, 22, 24, 26,
        /* 反转片 (8): Velvia 50/100, Provia 100F, Astia 100F, Classic Chrome, Kodachrome 64, Ektachrome E100GX, Precisa 100 */
        27, 28, 29, 32, 34, 36, 38, 43,
        /* 黑白 (5): Acros 100, Tri-X 400, HP5 Plus, T-MAX 400, L.Monochrome D */
        44, 45, 46, 48, 66,
        /* 电影卷 (8): CineStill 800T/50D, Vision3 250D/500T, Eterna 250D, Bleach Bypass, Vision 2383, Eterna-CP 3513 */
        67, 68, 69, 70, 71, 72, 73, 74,
        /* 创意 (4): Redscale 100, X-Pro Slide 200, Polaroid 600, Aerochrome */
        75, 78, 79, 80,
        /* LUMIX 格调 (6 pro unlocks only — cuts stock Photo Styles): Cinelike D/V, Like709, HLG, V-709, V-Log L */
        90, 91, 92, 93, 94, 95,
    };
    if (f > n_looks) return 1;
    for (unsigned i = 0; i < sizeof KEEP; i++) if (KEEP[i] == f) return 1;
    return 0;
}
__attribute__((noinline, used)) int shelf_fill(int g, int want)
{
    int at = 0; sh_group = g; sh_n = 0;
    for (int f = 1; f <= look_count() && sh_n < 160; f++) if (shelf_of(f) == g && (film_curated(f) || f == want)) {
        int j = sh_n++; while (j > 0 && film_cmp(sh_list[j - 1], f) > 0) { sh_list[j] = sh_list[j - 1]; j--; }
        sh_list[j] = f;
    }
    for (int i = 0; i < sh_n; i++) if (sh_list[i] == want) at = i;
    return at;
}
static int lut_group_keep(int g, int i)
{
    if (g >= N_LUT_GROUPS || g == LUT_GROUP_CARD) return 1;      /* all MYLUTS.BIN + direct SD .CUB/.VLT/.GX3 */
    const char *s = lut_name[i];
    if (g == 8) return s_eq(s, "X-T3 ProNeg Hi") || s_eq(s, "X-T3 ProNeg Std");                           /* 2 unique Fuji studio profiles */
    if (g == 5) return s_eq(s, "Fuji FP-100C") || s_eq(s, "Polaroid 669");                                /* 2 iconic peel-apart instant stocks */
    if (g == LUT_GROUP_RECIPES) return s_eq(s, "Ektar 100 Boost") || s_eq(s, "Velvia 100 Boost") || s_eq(s, "Precisa 100 Boost");
    return 0;
}
static void lut_row(int kind, int value) { menu_rows.lut.kinds[nlr] = (u8)kind; menu_rows.lut.values[nlr++] = (short)value; }
static void build_lut(void)                          /* user's own LUTs first, then curated colour groups (no B&W/test spam) */
{
    int own = g100d_my_groups(); nlr = 0; lut_row(LR_OFF, 0);
    for (int k = -own; k < N_LUT_GROUPS; k++) {
        int g = k < 0 ? N_LUT_GROUPS + own + k : k == 0 ? N_LUT_GROUPS - 1 : k - 1, first = 1;
        for (int i = 0; i < n_luts && nlr < MAXR - 1; i++) if (lut_group[i] == g && lut_group_keep(g, i)) { if (first) lut_row(LR_HEADER, g); first = 0; lut_row(LR_LUT, i); }
    }
}
static void load_film(int f) { feat_film_loading(); cfg.look = f; feat_apply_look(); }

#include "pick_g100d.inc"
#include "gate_stage.inc"
#include "gate_theme.inc"

void feat_state_set(int look, int var, int lut);
void feat_peek(int on);
void feat_note(const char *m, u32 ms);
u32 nova_raw_keys(void);
#define T(zh, en) (q_zh() ? (zh) : (en))
static int s_len(const char *s) { int n = 0; while (s[n]) n++; return n; }
static u32 key_of(u32 h, const char *s) { while (*s) h = (h ^ (u8)*s++) * 0x01000193u; return h | 1; }
#define HASH 0x811c9dc5u

/* ---- what both screens share ---- */
extern volatile u32 g_evf_mode;
extern u32 g_fb_h;
extern u32 g100d_eff_disp_mode(void);
static int in_menu, stale;                           /* the menu is shown, not the films; the whole layer has to be drawn */
static int evf_ox, evf_oy, evf_dm;                   /* 0 = the display, 1 = the viewfinder, 12 = the viewfinder with rows of double height */
static u32 disp_at; static int peek;                 /* DISP went down at; it is held: the picture alone */
static int opened_id;                                /* the film that was in the camera when Gate was opened */
static char say[80]; static u32 say_until;           /* a message */
static void tell(const char *m, u32 ms) { int i = 0; for (; m[i] && i < 79; i++) say[i] = m[i]; say[i] = 0; say_until = p_ticks() + ms; if (!say_until) say_until = 1; }
static int more;                                     /* something is left for the next round */
static void open_menu(void);
static void open_panel(void);

#include "gate_g100d.inc"
#include "gate_box.inc"
#include "gate_show.inc"
#include "gate_films.inc"
#include "gate_menu.inc"

/* from one level to the other the new one is uncovered: the menu rises from below, the films come back from above, a pocket
 * grows out of its place. Nothing is drawn twice for it, the cells only wait for their turn. */
enum { RISE = 300 };
static void open_menu(void) { apply(); tune_keep(); menu_enter(); boxes_drop(); skin_want(); in_menu = stale = 1; uncover(UP, 0, 0, 0, 0); }
static void open_panel(void) { menu_leave(); skin_drop(); boxes_drop(); in_menu = 0; stale = 1; enter_word(W_FILM); leaving = 0; away = 0; away_at = now - 1000; list_al = 1024; gal_pos = gal_sel * 256; low_in = 0; idle_at = p_ticks(); uncover(DOWN, 0, 0, 0, 0); }

/* ---- what the rest of NOVA calls ---- */
void menu_init(const page *const *tabs, int n) { (void)tabs; (void)n; can_init(); boxes_drop(); }
int menu_is_open(void) { return g_open; }
void menu_open(void) { g_open = 1; now = p_ticks(); in_menu = 0; stale = 1; t_down = 0; disp_at = say_until = 0; peek = 0; veil_kind = 0; skin_drop(); boxes_drop(); opened_id = now_id(); rest_make(); panel_open(); }
void menu_open_classic(void) { menu_open(); }
static void close_now(void)
{
    g_open = 0; leaving = 0; skin_drop(); boxes_drop();
    if (!gate_corner && now_id() != opened_id) feat_note(name_of(now_id()), 1500);
}
void menu_close(void)                                /* at once: the shutter is half pressed, the camera goes elsewhere */
{
    if (!g_open) return;
    if (in_menu) menu_leave(); else { apply(); unpeek(); tune_keep(); }
    rest_make(); close_now();
}
void menu_toast(const char *m, u32 ms) { if (g_open) tell(m, ms); else feat_note(m, ms); }
int menu_compact(void) { return 1; }                 /* the picture always shows through */
int menu_animating(void)
{
    if (!g_open) return 0;
    u32 t = p_ticks();
    return more || stale || disp_at || veil_kind || (say_until && (int)(t - say_until) >= 0) || (in_menu ? menu_busy(t) : panel_busy(t));
}
void menu_touch(int x, int y, int state)
{
    x = x * 4 / 3; y = y * 4 / 3;                    /* 720 x 480 -> pixels */
    if (evf_ox && !g_half_y) { x = clampi(x - evf_ox, 0, GW - 1); y = clampi(y - evf_oy, 0, GH - 1); }
    if (!g_open || peek) return;
    now = p_ticks();
    if (in_menu) menu_finger(x, y, state); else finger(x, y, state);
}
void menu_tick(u32 ms)
{
    now = ms;
    if (say_until && (int)(ms - say_until) >= 0) say_until = 0;
    if (disp_at) {                                   /* a tap goes to the other screen, holding it shows the picture alone */
        if (!(nova_raw_keys() & K_DISP)) { if (peek) unpeek(); else if (in_menu) open_panel(); else open_menu(); disp_at = 0; }
        else if (!peek && (int)(ms - disp_at) >= 300 && !(in_menu && (hub || les))) { if (!in_menu) apply(); peek = 1; if (in_menu) stale = 1; else { feat_peek(1); tell(T("原图", "Without film"), 60000); } }
    }
    if (in_menu) menu_time(ms); else panel_tick(ms);
}
int g100d_quick_open(void) { return g_open; }        /* the front dial has a meaning of its own */
int g100d_menu_dial_horiz(void) { return 0; }        /* so has the rear dial, see gate_port.py */
void g100d_menu_key(u32 pressed, u32 held)
{
    (void)held;
    if (!g_open) return;
    now = p_ticks();                                 /* what begins with this key begins now */
    if (peek) { if (in_menu) menu_peek_keys(pressed); return; }
#ifdef G100_MODEL                                    /* plat: the key that opens Gate was pressed again; the film goes home as with SET */
    if ((pressed & K_PLAY) && !in_menu && !leaving) { finish(); return; }
#endif
    if (pressed & K_PLAY) { menu_close(); return; }
    if ((pressed & K_DISP) && !leaving) { disp_at = p_ticks() | 1u; return; }      /* decided when it is let go, see menu_tick */
    if (in_menu) menu_keys(pressed); else if (pressed) key(pressed);
}
static FAST void clear_layer(u32 *base, int x0, int y0, int w, int h) { for (int y = y0; y < y0 + h; y++) { u32 *d = base + y * LAYER_W + x0; for (int x = 0; x < w; x++) d[x] = 0; } p_osd_clean(base + y0 * LAYER_W + x0, w, h); }
#ifdef G100_MODEL
void g100_clear_rows(int rows);                      /* plat: both buffers, in larger steps */
static void clear_all(u32 *front, int rows) { (void)front; g100_clear_rows(rows); }
#else
static void clear_all(u32 *front, int rows) { clear_layer(front, 0, 0, LAYER_W, rows); }
#endif
static void scene(void) { n_things = n_pool = 0; if (in_menu) scene_menu(); else scene_films(); }
/* plat: draw what changed since the last call; fresh = the layer holds something else */
void gate_paint(u32 *front, int fresh)
{
    if (!g_open) return;                             /* it closed in this round: the last picture stays until the layer is the camera's again */
    skin_sync(); more = 0; spent = 0; layer = front; round_no++;
    int dm = (int)g100d_eff_disp_mode(), hy = dm == 12;
    evf_ox = dm ? VIEW_X : 0; evf_oy = dm == 1 ? VIEW_Y : hy ? VIEW_Y / 2 : 0; g_half_y = hy;
    vx0 = -evf_ox; vy0 = dm ? -VIEW_Y : 0; vx1 = GW + evf_ox; vy1 = dm ? GH + VIEW_Y : GH;
    if (dm != evf_dm) { evf_dm = dm; clear_all(front, dm == 12 && g_fb_h < (u32)LAYER_H ? LAYER_H / 2 : LAYER_H); stale = more = 1; return; }      /* a round of its own */
#ifndef G100_MODEL                                   /* there the display shows nothing beside the canvas */
    if (fresh && !dm && g_fb_h >= (u32)LAYER_H) { clear_layer(front, GW, 0, LAYER_W - GW, GH); clear_layer(front, 0, GH, LAYER_W, LAYER_H - GH); stale = more = 1; return; }
#endif
    if (fresh || stale) { n_shown = 0; mark_dirty(vx0, vy0, vx1, vy1); stale = 0; }
    if (in_menu && sk_state == SK_READING) { more = 1; skin_read(); if (sk_state == SK_READING) return; veil_at = now; }      /* what is shown stays until the stuff of the menu is there */
    if (in_menu && les && shot_due && (int)(now - shot_due) >= 0 && !stale && shot_free()) { shot_read(); more = 1; }
    ground_clear = !in_menu || peek;
    rest_make(); move_on(now); scene();
    if (n_need) { more |= boxes_bring(); scene(); n_need = 0; }
    compare(); veil_set();
    more |= make_pieces(0, (vy1 - vy0) >> 4, veil_kind == UP);
    more |= veil_kind != 0;
}

/* ---- the line in the live view: the film in the camera, or a message ---- */
int feat_sscan_text(char *b);
int gate_line_text(char *b)
{
    b[0] = 0; if (gate_corner != 2) return 0;
    int lut = cfg.lut > 0 && cfg.lut <= n_luts ? CAN_LUT + cfg.lut - 1 : 0;
    if (cfg.sscan) feat_sscan_text(b);                /* the camera itself shows the nearest standard speed */
    if (cfg.look > 0) { if (b[0]) s_cat(b, " · "); s_cat(b, film_name(cfg.look)); }
    if (lut) { if (b[0]) s_cat(b, " · "); s_cat(b, name_of(lut)); }
    return b[0] != 0;
}
/* plat: the box that stands in the corner of the live view */
int gate_rest_make(void) { return rest_make(); }
const u16 *gate_rest(void) { return gate_corner == 1 && rest_id ? rest_pix(rest_front) : 0; }

/* Active film/LUT metadata for silent GATE_LOG.TXT shot logger (0 = Original / off -> skip) */
int gate_shot_info(const char **grp, const char **name, int *strength)
{
    int id = now_id();
    if (!id) return 0;
    if (id >= CAN_LUT) {
        int idx = id - CAN_LUT;
        *grp = tr(g100d_lut_group_name(lut_group[idx]));
        *name = lut_name[idx];
        *strength = ui_lut_strength;
    } else {
        *grp = tr(shelf_names[shelf_of(id)]);
        *name = film_name(id);
        *strength = cfg.look_strength;
    }
    return (*strength > 0 && *name && (*name)[0]) ? 1 : 0;
}
