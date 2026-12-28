/* The interface of the Gate edition. It stands in for NOVA's menu.c, ui.c and quick bar and offers the names the rest
 * of NOVA calls (menu.h):
 *   gate_text.inc    letters and rectangles, straight onto the LCD layer
 *   pick_g100d.inc   walking through films and LUTs
 *   gate_g100d.inc   the panel: the list of films, and one value at a time
 *   gate_menu.inc    the menu: five pages of settings (the rows are in gate_rows.inc)
 *   gate_tables.inc  notes on the films, colours of the LUTs (gate_tables.py)
 * No page scrolls, nothing is animated for its own sake, and only what changed is drawn. */
#include "gate.h"
#include "feat.h"
#include "can.h"
#include "i18n.h"
#include "lutgroups.h"
int g100d_my_groups(void);
const char *g100d_lut_group_name(int g);
int g100d_lut_tone(int lut, u16 *t);
/* can.c: painting a label */
extern int can_paints; int can_label_ink(int ramp, int level); int can_label_own(int i, u32 rgb); void can_label_rect(int v, int h, int k);
void can_label_cov(int v, const u8 *cov, int w, int h, int left, int k); void can_label_small(const char *s, int base, int k, int track);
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
static int shelf_visible(int g) { return g == SH_CARD ? look_count() > n_looks : g != SH_RECENT; }
static int bw_classic(int f) { return f == 44 || f == 45 || f == 46 || f == 48 || f == 66; } /* Acros, Tri-X, HP5, T-MAX 400, L.Mono D */
__attribute__((noinline, used)) int shelf_fill(int g, int want)
{
    int at = 0; sh_group = g; sh_n = 0;
    for (int f = 1; f <= look_count() && sh_n < 160; f++) if (shelf_of(f) == g && (g != SH_BW || bw_classic(f) || f == want)) {
        int j = sh_n++; while (j > 0 && film_cmp(sh_list[j - 1], f) > 0) { sh_list[j] = sh_list[j - 1]; j--; }
        sh_list[j] = f;
    }
    for (int i = 0; i < sh_n; i++) if (sh_list[i] == want) at = i;
    return at;
}
static int lut_group_keep(int g, int i)
{
    if (g >= N_LUT_GROUPS || g == LUT_GROUP_CARD) return 1;
    if (g == LUT_GROUP_RECIPES || g == 2 || g == 5) return 1;
    if (g == 8) { const char *s = lut_name[i]; return !(s[0] == 'X' && s[1] == '-' && s[5] == 'A' && s[6] == 'c'); }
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
static int in_menu, stale;                           /* the menu is shown, not the panel; the whole layer has to be drawn */
static u32 disp_at; static int peek;                 /* DISP went down at; it is held: the picture alone */
static char say[80]; static u32 say_until;           /* a message */
static void tell(const char *m, u32 ms) { int i = 0; for (; m[i] && i < 79; i++) say[i] = m[i]; say[i] = 0; say_until = p_ticks() + ms; if (!say_until) say_until = 1; }

enum { ZONES = 48 };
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
/* plat: draw what changed since the last call; fresh = the layer holds something else */
void gate_paint(u32 *front, int fresh)
{
    osd = front; gstride = 1024; ink = INK; more = 0; spent = 0;
    fresh |= stale; stale = 0;
    if (fresh) for (int i = 0; i < ZONES; i++) drawn[i] = 0;
    if (in_menu) menu_paint(fresh); else panel_paint(fresh);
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
    osd = sprite; gstride = w; ink = INK; halo = 215; stale = 1;
    int px = text_fit(s, 21, 15, w - 12, FACE_TEXT), tw = text_w(s, px, FACE_TEXT) + 12; if (tw > w) tw = w;
    text_begin(tw, h); text_add(s, px, FACE_TEXT, 6, h * 23 / 32); text_put(centre ? (w - cov_w) / 2 : 0, 0, 255);
    for (int i = 0; i < w * h; i++) if (!(sprite[i] >> 8)) sprite[i] = (u32)clampi((int)sprite[i] * 2, 0, 170);     /* it may stand on a white sky */
    halo = 118; osd = 0; gstride = 1024;
}
