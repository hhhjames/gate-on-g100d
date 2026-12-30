/* The interface of the Gate edition. It stands in for NOVA's menu.c, ui.c and quick bar and offers the names the rest
 * of NOVA calls (menu.h):
 *   gate_text.inc    letters and rectangles, straight onto the LCD layer
 *   pick_g100d.inc   walking through films and LUTs
 *   gate_g100d.inc   the panel: the list of films, and one value at a time
 *   gate_menu.inc    the menu: five pages of settings (the rows are in gate_rows.inc)
 *   gate_tables.inc  notes on the films, colours of the LUTs (gate_tables.py)
 * No page scrolls, nothing is animated for its own sake, and only what changed is drawn. */
#include "gate.h"
#include "preview_version.h"
#include "feat.h"
#include "can.h"
#include "i18n.h"
#include "lutgroups.h"
int g100d_my_groups(void);
const char *g100d_lut_group_name(int g);
int g100d_lut_tone(int lut, u16 *t);
int g100d_my_box_load(int lut_idx, u8 *dst1572);
const char *g100d_sound_name(void);
/* can.c: painting a label */
extern int can_paints; int can_label_ink(int ramp, int level); int can_label_own(int i, u32 rgb); void can_label_rect(int v, int h, int k);
void can_label_cov(int v, const u8 *cov, int w, int h, int left, int k); void can_label_small(const char *s, int base, int k, int track);
void can_label_leader(int bw);
#define N(a) ((int)(sizeof(a) / sizeof *(a)))
#include "gate_tables.inc"

#define ABS(v) ((v) < 0 ? -(v) : (v))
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
#include "gate_text.inc"

void feat_state_set(int look, int var, int lut);
void feat_peek(int on);
void feat_note(const char *m, u32 ms);
u32 nova_raw_keys(void);
#define T(zh, en) (q_zh() ? (zh) : (en))
static int s_len(const char *s) { int n = 0; while (s[n]) n++; return n; }

/* ---- what both screens share ---- */
extern volatile u32 g_evf_mode;
extern u32 g_fb_h;
extern u32 g100d_eff_disp_mode(void);
static int in_menu, stale;                           /* the menu is shown, not the panel; the whole layer has to be drawn */
static int evf_ox, evf_oy, evf_dm, evf_outer_dirty;  /* EVF layout (0=LCD 960x640, 1=EVF 1024x768, 12=EVF 1024x384) */
static u32 disp_at; static int peek;                 /* DISP went down at; it is held: the picture alone */
static char say[80]; static u32 say_until;           /* a message */
static void tell(const char *m, u32 ms) { int i = 0; for (; m[i] && i < 79; i++) say[i] = m[i]; say[i] = 0; say_until = p_ticks() + ms; if (!say_until) say_until = 1; }

enum { ZONES = 60 };
static u32 drawn[ZONES]; static int more;            /* what every zone shows; more: something is left for the next round */
static int changed(int z, u32 key) { if (drawn[z] == key) return 0; drawn[z] = key; return 1; }
static u32 key_of(u32 h, const char *s) { while (*s) h = (h ^ (u8)*s++) * 0x01000193u; return h | 1; }
#define HASH 0x811c9dc5u
static void open_menu(void);
static void open_panel(void);

#include "gate_g100d.inc"
#include "gate_menu.inc"

static void open_menu(void) { apply(); tune_keep(); menu_enter(); in_menu = stale = 1; }
static void open_panel(void) { menu_leave(); enter_word(word); in_menu = 0; stale = 1; }

/* ---- what the rest of NOVA calls ---- */
void menu_init(const page *const *tabs, int n) { (void)tabs; (void)n; can_init(); }
int menu_is_open(void) { return g_open; }
static int opened_id;
void menu_open(void) { g_open = 1; now = p_ticks(); in_menu = 0; stale = 1; t_down = 0; disp_at = say_until = 0; peek = 0; panel_open(); opened_id = now_id(); }
void menu_open_classic(void) { menu_open(); }
void menu_close(void)
{
    if (!g_open) return;
    if (in_menu) menu_leave(); else { apply(); unpeek(); tune_keep(); }
    g_open = 0;
    if (!cfg.hud && now_id() != opened_id) feat_note(name_of(now_id()), 1500);
}
void menu_toast(const char *m, u32 ms) { if (g_open) tell(m, ms); else feat_note(m, ms); }
int menu_compact(void) { return 1; }                 /* the picture always shows through */
int menu_animating(void)
{
    if (!g_open) return 0;
    u32 t = p_ticks();
    return more || stale || disp_at || (say_until && (int)(t - say_until) >= 0) || (in_menu ? menu_busy(t) : panel_busy(t));
}
void menu_touch(int x, int y, int state)
{
    x = x * 4 / 3; y = y * 4 / 3;                    /* 720 x 480 -> pixels */
    if (evf_ox && !g_half_y) { x = clampi(x - evf_ox, 0, GW - 1); y = clampi(y - evf_oy, 0, GH - 1); }
    if (!g_open || peek) return;
    if (in_menu) menu_finger(x, y, state); else finger(x, y, state);
}
void menu_tick(u32 ms)
{
    now = ms;
    if (say_until && (int)(ms - say_until) >= 0) say_until = 0;
    if (disp_at) {                                   /* a tap goes to the other screen, holding it shows the picture alone */
        if (!(nova_raw_keys() & K_DISP)) { if (peek) unpeek(); else if (in_menu) open_panel(); else open_menu(); disp_at = 0; }
        else if (!peek && (int)(ms - disp_at) >= 300) { if (!in_menu) apply(); peek = 1; if (in_menu) stale = 1; else { feat_peek(1); tell(T("原图", "Without film"), 60000); } }
    }
    if (!in_menu) panel_tick(ms);
}
int g100d_quick_open(void) { return g_open; }        /* the front dial has a meaning of its own */
int g100d_menu_dial_horiz(void) { return in_menu ? dialing : word != W_FILM; }
void g100d_menu_key(u32 pressed, u32 held)
{
    (void)held;
    if (!g_open || peek) return;
    if (pressed & K_PLAY) { menu_close(); return; }
    if (pressed & K_DISP) { disp_at = p_ticks() | 1u; return; }      /* decided when it is let go, see menu_tick */
    if (in_menu) menu_keys(pressed); else key(pressed);
}
/* Paint outer 1024x768 EVF margins seamlessly around the centered (32, 64) 960x640 canvas,
 * or clear off-screen margin pixels when on 960x640 LCD over a 1024x768 surface. */
static void evf_fill_rect(u32 *base, int x0, int y0, int w, int h, u32 px)
{
    for (int y = y0; y < y0 + h; y++) {
        u32 *d = base + y * 1024 + x0;
        for (int x = 0; x < w; x++) d[x] = px;
    }
    p_osd_clean(base + y0 * 1024 + x0, w, h);
}
static void evf_trim_seg(u32 *base, const bag_sprite *sp, int x0, int y0, int w, int phase_x, int half_y)
{
    if (!sp) return;
    u32 pal[16];
    for (int k = 0; k < 16; k++) pal[k] = (bag_565(sp->pal[k]) << 8) | 0xFFu;
    int sw = sp->w, sh = sp->h, tr = sp->transp;
    if (half_y) {
        int py0 = y0 >> 1, py1 = (y0 + sh - 1) >> 1;
        for (int py = py0; py <= py1; py++) {
            int j = (py << 1) - y0; if (j < 0) j = 0; if (j >= sh) j = sh - 1;
            u32 *d = base + py * 1024 + x0;
            const u8 *row = sp->pix + (j * sw) / 2;
            for (int i = 0; i < w; i++) {
                int sx = (phase_x + i) % sw; if (sx < 0) sx += sw;
                u8 b = row[sx >> 1]; int ci = (sx & 1) ? (b >> 4) : (b & 15);
                if (tr && !ci) continue;
                d[i] = pal[ci];
            }
        }
        p_osd_clean(base + py0 * 1024 + x0, w, py1 - py0 + 1);
        return;
    }
    for (int j = 0; j < sh; j++) {
        u32 *d = base + (y0 + j) * 1024 + x0;
        const u8 *row = sp->pix + (j * sw) / 2;
        for (int i = 0; i < w; i++) {
            int sx = (phase_x + i) % sw; if (sx < 0) sx += sw;
            u8 b = row[sx >> 1];
            int ci = (sx & 1) ? (b >> 4) : (b & 15);
            if (tr && !ci) continue;
            d[i] = pal[ci];
        }
    }
    p_osd_clean(base + y0 * 1024 + x0, w, sh);
}
static void evf_paint_outer(u32 *base, int is_menu, int is_list, int is_peek)
{
    if (!evf_ox) {
        if (g_fb_h >= 768u) {
            evf_fill_rect(base, 960, 0, 64, 640, 0u);
            evf_fill_rect(base, 0, 640, 1024, 128, 0u);
        }
        return;
    }
    int hy = g_half_y, top_h = hy ? 32 : 64, bot_y = hy ? 352 : 704, mid_h = hy ? 320 : 640;
    if (is_peek) {
        evf_fill_rect(base, 0, 0, 1024, top_h, 0u);
        evf_fill_rect(base, 0, bot_y, 1024, top_h, 0u);
        evf_fill_rect(base, 0, top_h, 32, mid_h, 0u);
        evf_fill_rect(base, 992, top_h, 32, mid_h, 0u);
        return;
    }
    if (is_menu) {
        u32 bg = bg_osd(M_SHADE);
        if (g_style != BAG_CLASSIC && g_cur_skin->tile && g_cur_skin->tile->w == 32 && g_cur_skin->tile->h == 32) {
            u32 slen; u32 *tile = (u32 *)p_scratch(&slen);
            u32 pal[16];
            for (int k = 0; k < 16; k++) pal[k] = (bag_565(g_cur_skin->tile->pal[k]) << 8) | 0xFFu;
            for (int i = 0; i < 512; i++) { u8 b = g_cur_skin->tile->pix[i]; tile[2 * i] = pal[b & 15]; tile[2 * i + 1] = pal[b >> 4]; }
            for (int y = 0; y < top_h; y++) { const u32 *tr = tile + (((hy ? y << 1 : y) & 31) << 5); u32 *d = base + y * 1024; for (int x = 0; x < 1024; x++) d[x] = tr[x & 31]; }
            for (int y = bot_y; y < bot_y + top_h; y++) { const u32 *tr = tile + (((hy ? y << 1 : y) & 31) << 5); u32 *d = base + y * 1024; for (int x = 0; x < 1024; x++) d[x] = tr[x & 31]; }
            for (int y = top_h; y < bot_y; y++) {
                int ly = hy ? ((y - top_h) << 1) : (y - top_h);
                const u32 *tr = tile + (((hy ? y << 1 : y) & 31) << 5); u32 *d = base + y * 1024;
                int flat = (ly < 56) || (ly >= 596);
                for (int x = 0; x < 32; x++) d[x] = flat ? bg : tr[x & 31];
                for (int x = 992; x < 1024; x++) d[x] = flat ? bg : tr[x & 31];
            }
            p_osd_clean(base, 1024, top_h);
            p_osd_clean(base + bot_y * 1024, 1024, top_h);
            p_osd_clean(base + top_h * 1024, 32, mid_h);
            p_osd_clean(base + top_h * 1024 + 992, 32, mid_h);
            if (g_cur_skin->trim) {
                int ty1 = 64 + 56, ty2 = 64 + 596 - g_cur_skin->trim->h;
                evf_trim_seg(base, g_cur_skin->trim, 0, ty1, 32, 0, hy);
                evf_trim_seg(base, g_cur_skin->trim, 992, ty1, 32, 960, hy);
                evf_trim_seg(base, g_cur_skin->trim, 0, ty2, 32, 0, hy);
                evf_trim_seg(base, g_cur_skin->trim, 992, ty2, 32, 960, hy);
            }
        } else {
            evf_fill_rect(base, 0, 0, 1024, top_h, bg);
            evf_fill_rect(base, 0, bot_y, 1024, top_h, bg);
            evf_fill_rect(base, 0, top_h, 32, mid_h, bg);
            evf_fill_rect(base, 992, top_h, 32, mid_h, bg);
        }
        return;
    }
    /* Film Picker / Value Adjust: seamlessly extend top bar, bottom dock, left glass & live-view right edge */
    evf_fill_rect(base, 0, 0, 1024, top_h, bg_osd(shade[0]));
    evf_fill_rect(base, 0, bot_y, 1024, top_h, bg_osd(shade[GH - 1]));
    for (int y = 0; y < mid_h; y++) {
        int ly = hy ? (y << 1) : y;
        u32 lc = bg_osd(at_x(0, shade[ly])), rc = bg_osd(shade[ly]);
        u32 *d = base + (top_h + y) * 1024;
        for (int x = 0; x < 32; x++) d[x] = lc;
        for (int x = 992; x < 1024; x++) d[x] = rc;
    }
    p_osd_clean(base + top_h * 1024, 32, mid_h);
    p_osd_clean(base + top_h * 1024 + 992, 32, mid_h);
    if (g_style != BAG_CLASSIC) {
        if (is_list && g_cur_skin->tile && g_cur_skin->tile->w == 32 && g_cur_skin->tile->h == 32) {
            u32 slen; u32 *tile = (u32 *)p_scratch(&slen);
            u32 pal[16];
            for (int k = 0; k < 16; k++) pal[k] = (bag_565(g_cur_skin->tile->pal[k]) << 8) | 0xFFu;
            for (int i = 0; i < 512; i++) { u8 b = g_cur_skin->tile->pix[i]; tile[2 * i] = pal[b & 15]; tile[2 * i + 1] = pal[b >> 4]; }
            int strip = hy ? 4 : 8;
            for (int y = 0; y < strip; y++) {
                const u32 *tr = tile + (((hy ? y << 1 : y) & 31) << 5); u32 *d = base + (top_h + y) * 1024;
                for (int x = 0; x < 32; x++) d[x] = tr[x & 31];
                for (int x = 992; x < 1024; x++) d[x] = tr[x & 31];
            }
            p_osd_clean(base + top_h * 1024, 32, strip);
            p_osd_clean(base + top_h * 1024 + 992, 32, strip);
        }
        if (g_cur_skin->trim) {
            int ty = 64 + 572 - g_cur_skin->trim->h;
            evf_trim_seg(base, g_cur_skin->trim, 0, ty, 32, 0, hy);
            evf_trim_seg(base, g_cur_skin->trim, 992, ty, 32, 960, hy);
        }
    }
}
/* plat: draw what changed since the last call; fresh = the layer holds something else */
void gate_paint(u32 *front, int fresh)
{
    skin_sync();
    int dm = (int)g100d_eff_disp_mode();
    int hy = (dm == 12);
    int ox = dm ? 32 : 0, oy = dm == 1 ? 64 : hy ? 32 : 0;
    if (dm != evf_dm || ox != evf_ox || oy != evf_oy || hy != g_half_y) {
        if (evf_dm == 1 || dm == 1 || g_fb_h >= 768u) evf_fill_rect(front, 0, 0, 1024, 768, 0u);
        else evf_fill_rect(front, 0, 0, 1024, 384, 0u);
        evf_dm = dm; evf_ox = ox; evf_oy = oy; g_half_y = hy; fresh = 1;
    }
    osd = front + oy * 1024 + ox; gstride = 1024; ink = INK; more = 0; spent = 0;
    fresh |= stale; stale = 0;
    if (fresh) { for (int i = 0; i < ZONES; i++) drawn[i] = 0; evf_outer_dirty = 1; }
    if (in_menu) menu_paint(fresh); else panel_paint(fresh);
    if (evf_outer_dirty) { evf_outer_dirty = 0; evf_paint_outer(front, in_menu, !in_menu && word == W_FILM, peek); }
}

/* ---- the line in the live view: the film in the camera, or a message ---- */
int feat_sscan_text(char *b);
int gate_line_text(char *b)
{
    b[0] = 0; if (!cfg.hud) return 0;
    int lut = cfg.lut > 0 && cfg.lut <= n_luts ? CAN_LUT + cfg.lut - 1 : 0;
    if (cfg.sscan) feat_sscan_text(b);                /* the camera itself shows the nearest standard speed */
    if (cfg.look > 0) { if (b[0]) s_cat(b, " · "); s_cat(b, film_name(cfg.look)); }
    if (lut) { if (b[0]) s_cat(b, " · "); s_cat(b, name_of(lut)); }
    return b[0] != 0;
}
void gate_line(u32 *sprite, int w, int h, const char *s, int centre)      /* layer pixels, premultiplied; nothing behind it */
{
    for (int i = 0; i < w * h; i++) sprite[i] = 0;
    side_end = 0; for (int i = 0; i < h; i++) shade[i] = 0;
    u32 saved_g = g_ground; g_ground = 0;
    osd = sprite; gstride = w; ink = 0xF3F4EFu; halo = 215; stale = 1;
    int px = text_fit(s, 21, 15, w - 12, FACE_TEXT), tw = text_w(s, px, FACE_TEXT) + 12; if (tw > w) tw = w;
    text_begin(tw, h); text_add(s, px, FACE_TEXT, 6, h * 23 / 32); text_put(centre ? (w - cov_w) / 2 : 0, 0, 255);
    for (int i = 0; i < w * h; i++) if (!(sprite[i] >> 8)) sprite[i] = (u32)clampi((int)sprite[i] * 2, 0, 170);     /* it may stand on a white sky */
    g_ground = saved_g; halo = 118; osd = 0; gstride = 1024;
}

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
