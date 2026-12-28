/* How much of the camera's own display stays in the live view.
 *
 *   full      as built: nothing here runs, every frame goes its usual way
 *   compact   the row of exposure values at the foot stays, the icons along the top and the sides go
 *   picture   the row goes too; a half press or a dial brings it back for two seconds
 *
 * The values always are the camera's own pixels, so they are never wrong. The camera keeps drawing its whole display
 * into the back buffer; its swap is held back (as while the panel is open) and only the cells that may be seen are
 * copied to the front. Nothing is known about where the icons stand: when the user switches, the display is measured in
 * cells of 32 x 16 pixels, and exactly the cells that hold something then are hidden. Whatever turns up later, an AF
 * frame, a warning, a message, is therefore seen. And everything is shown while a recording runs, in every other mode
 * than shooting, for three seconds after any key but the dials, the shutter and DISP, and when large areas are filled
 * that were empty before (menus, Q.MENU). In doubt the display is whole.
 *
 * view_swap runs in the camera's display thread, everything else in NOVA's task. */
#include "gate.h"
enum { VC = 30, VR = 40, VALL = 0x3fffffff };
static struct { u32 near[VR]; int known, foot, solid; } v_m;     /* measured: cells around the icons; first row of the exposure values; filled cells */
static u32 v_hide[VR], v_front;                      /* cells hidden now; the buffer on the LCD */
static volatile u32 v_on, v_held, v_fresh, v_again;  /* cut every frame; the LCD shows a cut display; ... which lost its text; measure again */
static volatile u32 v_full_until, v_show_until;      /* everything, the exposure row is wanted until then */
static volatile u32 v_judge, v_tap;                  /* a short DISP: 1 whose is it? 2 ours 3 the camera's; one arrived */
static volatile u32 v_missed;                        /* frames that came while the display was locked */
static u32 v_try, v_drawn, v_placed, v_odd, v_lost;  /* ... icons where there were none, seen once; swaps that got away */

static int v_live(void)
{
    return *(volatile u32 *)0x06A41D8Cu == 1u && !p_recording() &&
        !(g_evf_swap_calls && g_ticks_ms - g_last_evf_ms < 500u && g_ticks_ms - g_last_lcd_ms > 500u);
}
static int bits(u32 v) { int n = 0; for (; v; v &= v - 1u) n++; return n; }
/* Looks at every n-th pixel of every n-th line: the cells with at least a few hits, and the ones largely filled.
 * NOVA's own frame guide and what it darkens do not count. */
static __attribute__((noinline, optimize("O2"))) void v_cells(u32 fb, int n, int few, u32 *some, int many, u32 *full)
{
    u32 dim = cfg.guides ? s43_to_osd((u32)cfg.guide_dim * 51u << 24) : 0u, line = cfg.guides ? s43_to_osd(feat_guide_colour()) : 0u, safe = cfg.safe ? s43_to_osd(RGBA(255, 255, 255, 140)) : 0u;
    for (int r = 0; r < VR; r++) {
        u8 hit[VC]; u32 a = 0u, b = 0u;
        for (int c = 0; c < VC; c++) hit[c] = 0;
        for (int y = r * 16 + n / 2; y < r * 16 + 16; y += n) {
            const volatile u32 *p = (const volatile u32 *)fb + y * (int)G100D_OSD_STRIDE;
            dcache_clean_inv((void *)p, G100D_SCR_W * 4u);
            for (int c = 0; c < VC; c++, p += 32) for (int x = 0; x < 32; x += n) { u32 v = p[x]; hit[c] = (u8)(hit[c] + ((v & 0xffu) > 40u && v != dim && v != line && v != safe)); }
        }
        for (int c = 0; c < VC; c++) { if (hit[c] >= few) a |= 1u << c; if (hit[c] >= many) b |= 1u << c; }
        if (some) some[r] = a;
        full[r] = b;
    }
}
static u32 v_zone(int r) { return r < 8 ? VALL : 0xfu | 0xfu << 26; }      /* where the camera puts its icons: the top fifth and the sides */
static void v_measure(u32 fb)                        /* learn where the icons stand; nothing if this is not the plain live view */
{
    u32 s[VR], full[VR], across = VALL; int n = 0, mid = 0, r;
    v_cells(fb, 2, 3, s, 36, full);
    for (r = 0; r < VR; r++) n += bits(full[r]);
    for (r = 10; r < 28; r++) { mid += bits(full[r] & 0x01ffffe0u); across &= s[r]; }
    v_m.known = n < 420 && mid < 90; if (!v_m.known) return;
    for (r = 0; r < VR; r++) {                       /* the lines of the grid run through all of it: they are no icons */
        u32 lines = across | (r >= 8 && r < 30 && bits(s[r] & 0x01ffffe0u) >= 18 ? VALL : 0u);
        s[r] &= ~lines | full[r];
    }
    for (r = VR - 1; r > 29 && !s[r]; r--) ;          /* the exposure row: the lowest filled rows in one piece */
    int top = r; while (top > 0 && s[top - 1]) top--;
    v_m.foot = r > 29 && r - top < 9 ? top - 1 : 34;
    for (r = 0; r < VR; r++) { u32 m = s[r] | (r ? s[r - 1] : 0u) | (r < VR - 1 ? s[r + 1] : 0u); v_m.near[r] = (m | m << 1 | m >> 1) & VALL; }
    v_cells(fb, 8, 9, 0, 5, s); v_m.solid = 0; for (r = 0; r < VR; r++) v_m.solid += bits(s[r]);
}
static int v_calm(u32 fb)                            /* still the display that was measured? */
{
    u32 s[VR]; int more = 0, same = 0; v_cells(fb, 8, 9, 0, 5, s);
    for (int r = 0; r < VR; r++) { more += bits(s[r] & ~v_m.near[r]); same += bits(s[r] & v_m.near[r]); }
    if (v_m.solid >= 60 && same < v_m.solid / 3 && more < 100) v_again = 1u;   /* measured with a menu on it */
    return more < 100;
}
static void v_map(u32 *hide)
{
    int row = gate_view != VIEW_PICTURE || (int)(v_show_until - g_ticks_ms) > 0 || (g_prev_held & (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL));
    for (int r = 0; r < VR; r++) hide[r] = r >= v_m.foot ? (row ? 0u : VALL) : v_m.near[r] & v_zone(r);
    for (int r = 0; r < 3; r++) hide[r] |= 0x3ffu | 7u << 27;             /* the film and the battery stand here */
}
static __attribute__((noinline, optimize("O2"))) void v_move(u32 dst, u32 src, const u32 *map, u32 flip)    /* copy cells; src 0: empty them */
{
    for (int r = 0; r < VR; r++) {
        u32 m = (map[r] ^ flip) & VALL, off = (u32)r * 16u * G100D_OSD_STRIDE * 4u, size = 16u * G100D_OSD_STRIDE * 4u; if (!m) continue;
        if (src) dcache_clean_inv((void *)(src + off), size);
        for (int c = 0; c < VC;) {
            if (!(m >> c & 1u)) { c++; continue; }
            int e = c; while (e < VC && (m >> e & 1u)) e++;
            for (int y = 0; y < 16; y++) {
                u32 at = off + ((u32)y * G100D_OSD_STRIDE + (u32)c * 32u) * 4u, len = (u32)(e - c) * 128u;
                if (src) fw_memcpy((void *)(dst + at), (const void *)(src + at), len); else { u32 *p = (u32 *)(dst + at); for (u32 i = 0; i < len / 4u; i++) p[i] = 0u; }
            }
            c = e;
        }
        dcache_clean((void *)(dst + off), size);
    }
}
static int v_extra(u32 fb)                           /* cells with something new where the icons are */
{
    u32 s[VR], full[VR]; int n = 0; v_cells(fb, 2, 3, s, 36, full);
    for (int r = 0; r < v_m.foot; r++) n += bits((r < 8 ? s[r] : full[r]) & ~v_m.near[r] & v_zone(r));
    return n;
}
static void v_unchip(u32 fb)                         /* the film moves from the middle to the corner */
{
    u32 at[VR]; int r = (int)(v_chip_y ? v_chip_y : HUD_CHIP_Y) / 16;
    for (int i = 0; i < VR; i++) at[i] = i == r || i == r + 1 ? 0xffc00u : 0u;
    if (g_chip_ready) v_move(fb, 0u, at, 0u);
}
static void v_place(void)                            /* a new line on the whole display: right under the camera's icons */
{
    u32 front, s[VR], full[VR]; int r, own = (int)(v_chip_y ? v_chip_y : HUD_CHIP_Y) / 16;
    if (v_held || g_ticks_ms < 10000u || !v_live() || !get_lcd_fbs(&front, 0, 0)) return;       /* not before all icons are there */
    v_cells(front, 2, 3, s, 36, full); if (g_chip_ready) s[own] = s[own + 1] = 0u;
    for (r = 3; r < HUD_CHIP_Y / 16 && ((s[r - 1] | s[r] | s[r + 1]) & 0x7f800u); r++) ;
    v_chip_y = (u32)r * 16u;
}
static void v_text(u32 fb, int x, int y)
{
    const u32 *s = chip_slot_ptr(g_chip_front); u32 *d = (u32 *)fb + y * (int)G100D_OSD_STRIDE + x;
    for (int j = 0; j < HUD_CHIP_H; j++, d += G100D_OSD_STRIDE) for (int i = 0; i < HUD_CHIP_W; i++, s++) if ((*s & 0xffu) && (!(d[i] & 0xffu) || (*s & 0xffu) > 128u)) d[i] = *s;
    dcache_clean((void *)(fb + (u32)y * G100D_OSD_STRIDE * 4u), HUD_CHIP_H * G100D_OSD_STRIDE * 4u);
}
static void v_guides(u32 fb) { if (cfg.guides || cfg.safe) hud_g100d_draw((u32 *)fb, G100D_OSD_STRIDE, 1, 0); }

/* the swap hook, guides already in the back buffer: 1 = this frame is dealt with */
static u32 view_swap(void *surf, u32 *idxp)
{
    u32 front, back, mgr = *(volatile u32 *)(G100D_UI_LCD_MGR_RAM + 0x2Cu); u16 fidx = 0u;
    if ((!v_on && !v_held) || !get_lcd_fbs(&front, &back, &fidx) || front == back || *(volatile u32 *)(mgr + 4u) != (u32)surf) return 0u;
    if (v_on && v_live() && (int)(g_ticks_ms - v_full_until) >= 0 && v_calm(back)) {
        if (!v_held) { v_unchip(front); v_unchip(back); v_move(front, 0u, v_hide, 0u); v_guides(front); v_front = front; v_fresh = 1u; v_held = 1u; }
        v_move(front, back, v_hide, VALL);
        if (idxp) *idxp = fidx;
        return 1u;
    }
    if (!v_held) return 0u;
    ((u32 (*)(void *, u32 *))0x054F3253u)(surf, idxp);       /* the whole display again: the camera's own swap ... */
    if (idxp) *(volatile u16 *)(mgr + 0x0Eu) = (u16)*idxp;
    if (get_lcd_fbs(&front, &back, 0)) v_move(back, front, v_hide, 0u);    /* ... and its next canvas gets the icons back */
    v_held = 0u;
    return 1u;
}

/* ---- NOVA's task ---- */
static u32 v_lock(void) { u32 n = v_missed; g_disp_st = DISP_FREEZING; __asm__ volatile("dmb sy" ::: "memory"); gd_wait_gui(); return n; }
static void v_unlock(u32 n, u32 front, u32 back)     /* a frame that came in the meantime is shown now */
{
    for (;;) {
        while (v_missed != n) {
            n = v_missed;
            if (v_held) v_move(front, back, v_hide, VALL); else osd_copy_rows_clean(front, back, 0u, G100D_SCR_H);
            v_guides(front);
        }
        g_disp_st = DISP_STOCK; __asm__ volatile("dmb sy" ::: "memory");
        if (v_missed == n) return;
        g_disp_st = DISP_FREEZING; __asm__ volatile("dmb sy" ::: "memory"); gd_wait_gui();
    }
}
static void view_set(const u32 *hide)                /* 0 = show everything */
{
    u32 front, back, show[VR], gone[VR], n = v_lock();
    if (!get_lcd_fbs(&front, &back, 0) || front == back) { v_held = 0u; g_disp_st = DISP_STOCK; return; }
    for (int r = 0; r < VR; r++) { u32 was = v_held ? v_hide[r] : 0u, will = hide ? hide[r] : 0u; show[r] = was & ~will; gone[r] = will & ~was; v_hide[r] = will; }
    if (!v_held) { v_unchip(front); v_move(back, front, gone, 0u); v_unchip(back); }     /* the camera's own buffer stays whole */
    v_move(front, back, show, 0u); v_move(front, 0u, gone, 0u);
    v_front = front; v_held = hide != 0; v_fresh = v_held;
    if (v_held) v_guides(front);
    v_unlock(n, front, back);
}
/* the panel closes: straight to the cut display, without the whole one in between */
static int view_resume(void)
{
    u32 front, back, n;
    v_held = 0u;
    if (!gate_view || v_lost > 3 || !v_live() || g_disp_st != DISP_OWN || !get_lcd_fbs(&front, &back, 0) || front == back) return 0;
    n = v_missed;
    if (!v_m.known) v_measure(back);
    if (!v_m.known || !v_calm(back)) return 0;
    v_map(v_hide); v_move(front, back, v_hide, VALL); v_move(front, 0u, v_hide, 0u); v_guides(front);
    v_front = front; v_full_until = g_ticks_ms; v_fresh = v_held = v_on = 1u; g_disp_rel = 0u;
    v_unlock(n, front, back);
    return 1;
}
static void v_fill(u32 fb, int x, int y, int w, int h, u32 c)
{
    for (int j = y; j < y + h; j++) for (int i = x; i < x + w; i++) ((u32 *)fb)[j * (int)G100D_OSD_STRIDE + i] = c;
}
static void view_words(void)                         /* the film on the left, the battery on the right */
{
    static const u32 CORNERS[VR] = { 0x3ffu | 7u << 27, 0x3ffu | 7u << 27, 0x3ffu | 7u << 27 };
    enum { WHITE = (int)0xF3F4EFFF, RED = (int)0xFF5A46FF, DARK = 0x00000078 };
    int bars = p_battery_bars(), batt = gate_view == VIEW_ROW || bars <= 1, text = g_chip_ready && (gate_view == VIEW_ROW || (g_chip_prev_k & 0xff) != 1);
    u32 key = 1u | (u32)(batt ? bars + 1 : 0) << 1 | (text ? 8u + g_chip_front : 0u) << 4;
    if (!v_fresh && key == v_drawn) return;
    u32 front, back, n = v_lock();
    if (v_held && get_lcd_fbs(&front, &back, 0) && front == v_front) {
        v_fresh = 0u; v_drawn = key; v_move(front, 0u, CORNERS, 0u); v_guides(front);
        if (text) v_text(front, 16, 8);
        if (batt) {
            u32 c = bars <= 1 ? (u32)RED : (u32)WHITE;
            v_fill(front, 894, 14, 40, 22, DARK); v_fill(front, 896, 16, 34, 18, c); v_fill(front, 930, 21, 3, 8, c); v_fill(front, 898, 18, 30, 14, DARK);
            for (int i = 0; i < bars; i++) v_fill(front, 900 + 9 * i, 20, 8, 10, c);
        }
        dcache_clean((void *)front, 48u * G100D_OSD_STRIDE * 4u);
    }
    if (get_lcd_fbs(&front, &back, 0)) v_unlock(n, front, back); else g_disp_st = DISP_STOCK;
}
static void view_step(void)                          /* every round while the panel is closed */
{
    u32 now = g_ticks_ms, front, back, hide[VR];
    if (!get_lcd_fbs(&front, &back, 0) || front == back) return;
    if (v_held && front != v_front) { v_held = 0u; v_lost++; }              /* the swap did not come through our hook: after three times leave it alone */
    if (v_judge == 1u) {
        int n = 0; if (v_live()) { v_measure(front); if (v_m.known) for (int r = 0; r < VR; r++) n += bits(v_m.near[r] & (r >= v_m.foot ? VALL : v_zone(r))); }
        v_judge = n < 12 || v_lost > 3 ? 3u : 2u;    /* nothing to hide: the camera has its DISP */
    }
    if (v_tap) { v_tap = 0u; if (!gate_view || v_held) gate_view = (gate_view + 1) % 3; v_full_until = now; }
    int want = gate_view && v_lost <= 3 && v_live() && (int)(now - v_full_until) >= 0;
    if (v_again) { v_again = 0u; v_m.known = 0; }    /* back to the whole display, which is then measured in the next round */
    else if (want && !v_held && !v_m.known && now - v_try >= 200u) { v_try = now; v_measure(front); }
    else if (want && v_held && now < 15000u && now - v_try >= 1000u) {      /* icons come one by one after power-on */
        u32 was[VR]; for (int r = 0; r < VR; r++) was[r] = v_m.near[r];
        int foot = v_m.foot, solid = v_m.solid; v_try = now; v_measure(back);
        if (v_m.known) for (int r = 0; r < VR; r++) v_m.near[r] |= was[r]; else v_m.known = 1;
        if (v_m.foot > foot) v_m.foot = foot;
        if (v_m.solid < solid) v_m.solid = solid;
    } else if (v_held && now - v_try >= 3000u) {     /* the camera shows more icons than it did then, and goes on doing so */
        u32 odd = v_extra(back) >= 12; v_try = now; if (odd && v_odd) { v_again = 1u; odd = 0u; } v_odd = odd;
    }
    if (!v_placed && !v_held && g_chip_ready && now >= 10000u && v_live()) {        /* the first line was written before the icons were there */
        u32 n = v_lock(); v_placed = 1u; v_unchip(front); v_unchip(back); v_place(); v_text(front, (HUD_W - HUD_CHIP_W) / 2, (int)v_chip_y); v_unlock(n, front, back);
    }
    want = want && v_m.known;
    if (!want) { v_on = 0u; __asm__ volatile("dmb sy" ::: "memory"); if (v_held) view_set(0); return; }
    v_map(hide);
    if (v_held) { int same = 1; for (int r = 0; r < VR; r++) same &= hide[r] == v_hide[r]; if (!same) view_set(hide); }
    else if (v_calm(front)) view_set(hide);
    else for (int r = 0; r < VR; r++) v_hide[r] = hide[r];
    v_on = 1u;
    if (v_held) view_words();
}
static void view_handed(void) { v_again = 1u; v_full_until = g_ticks_ms + 800u; }        /* the camera got its DISP: it may show something else now */
static void view_keys(u32 held, u32 turned)          /* the key hook, panel closed */
{
    if (turned || (held & SHUTTER_BITS)) v_show_until = g_ticks_ms + 2000u;
    if ((held & GKEY_DISP) && !gate_view_key && cfg.open_combo != 1) view_handed();
    if (held & ~(DIAL_BITS | SHUTTER_BITS | GKEY_DISP | g_blocked)) v_full_until = g_ticks_ms + 3000u;
}
/* for the author: with PROBE.REQ on the card the camera's own display is saved once, a third of its size: OSD.BIN,
 * 320 x 213 bytes, 0 = empty, else 1 + RGB 3-2-2 */
static u32 v_dump;                                   /* 1 = wanted */
static void view_dump(void)
{
    u32 front, back; if (v_dump != 1u || g_ticks_ms < 8000u || v_held || !v_live() || !nova_fs_ok() || !get_lcd_fbs(&front, &back, 0)) return;
    v_dump = 2u; u8 *o = (u8 *)g_band_buf; dcache_clean_inv((void *)front, G100D_SCR_H * G100D_OSD_STRIDE * 4u);
    for (int y = 0; y < 213; y++) for (int x = 0; x < 320; x++) { u32 c = ((u32 *)front)[(3 * y + 1) * (int)G100D_OSD_STRIDE + 3 * x + 1]; *o++ = (c & 0xffu) < 24u ? 0u : (u8)(1u + ((c >> 29) << 4 | (c >> 22 & 3u) << 2 | (c >> 14 & 3u))); }
    p_file_write("a:\\OSD.BIN", (const u8 *)g_band_buf, 320u * 213u);
}
