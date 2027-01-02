"""The camera side of the Gate edition: crisp vector panel/menu, EVF 1024x768 full-screen adaptation,
clean boot/switch toast, and optional read-only OSD.BIN dump."""


def gate_port(s):
    def edit(old, new):
        nonlocal s
        assert s.count(old) == 1, (s.count(old), old[:90])
        s = s.replace(old, new)

    # Toast slot (288x32) positioned cleanly below top icon bar, centered for both LCD (960) and EVF (1024)
    edit('#include "hud_g100d.h"\n', '#define HUD_CHIP_W 288\n#include "hud_g100d.h"\nextern void gate_line(u32 *sprite, int w, int h, const char *s, int centre);\n')
    edit('''    g_target(buf, 0, 0, HUD_CHIP_W, HUD_CHIP_H, HUD_CHIP_W);
    feat_draw_chip(HUD_CHIP_W, HUD_CHIP_H, ctxt, ck);
    g_noclip();
''', '''    gate_line(buf, HUD_CHIP_W, HUD_CHIP_H, ctxt, 1);
''')
    edit('int ox = (HUD_W - HUD_CHIP_W) / 2;', 'u32 _cdm = g100d_eff_disp_mode(); int ox = ((_cdm ? 1024 : HUD_W) - HUD_CHIP_W) / 2;')
    edit('''            for (int j = 0; j < HUD_CHIP_H; j++) {
                u32 *dst = fb + (HUD_CHIP_Y + j) * (int)G100D_OSD_STRIDE + ox;
                const u32 *src = sprite + j * HUD_CHIP_W;
                dcache_clean_inv((void *)dst, (u32)HUD_CHIP_W * 4u);
                for (int i = 0; i < HUD_CHIP_W; i++) {
                    u32 c = src[i];
                    if (c >> 24) dst[i] = s43_to_osd(c);
                }
                dcache_clean((void *)dst, (u32)HUD_CHIP_W * 4u);
            }''', '''            int ch = (_cdm == 12u) ? (HUD_CHIP_H / 2) : HUD_CHIP_H;
            int cy0 = (_cdm == 12u) ? 44 : (_cdm == 1u ? 88 : 72);
            for (int j = 0; j < ch; j++) {
                u32 *dst = fb + (cy0 + j) * (int)G100D_OSD_STRIDE + ox;
                const u32 *src = sprite + ((_cdm == 12u) ? (2 * j) : j) * HUD_CHIP_W;
                dcache_clean_inv((void *)dst, (u32)HUD_CHIP_W * 4u);
                for (int i = 0; i < HUD_CHIP_W; i++) {
                    u32 c = src[i];
                    if ((c & 0xffu) && (!(dst[i] & 0xffu) || (c & 0xffu) > 128u)) dst[i] = c;
                }
                dcache_clean((void *)dst, (u32)HUD_CHIP_W * 4u);
            }''')

    edit('static u8  g_lease_pool[96256] FAR', 'static u8  g_lease_pool[118784] FAR')     # gate.h: GATE_POOL, the stuff of the menu or the boxes of the films, and the box that stays

    # Shared 1024x768 OSD framebuffer support with authoritative G100D hardware display-mode register:
    # 0x084753F4: 0 = LCD (960x640), 1 = EVF (1024x768), 12 = EVF half-height (1024x384).
    edit('''static void osd_copy_rows_clean(u32 dst_fb, u32 src_fb, u32 y0, u32 y1)
{
    if (!dst_fb || !src_fb || dst_fb == src_fb || y1 <= y0) return;
    if (y1 > G100D_SCR_H) y1 = G100D_SCR_H;''', '''u32 g_fb_w = G100D_SCR_W, g_fb_h = G100D_SCR_H;
volatile u32 g_evf_mode, g_last_disp_mode, g_evf_max_h;
extern int gate_evf_ui;
static inline u32 g100d_disp_mode(void)
{
    return *(volatile u32 *)0x084753F4u;
}
u32 g100d_eff_disp_mode(void)
{
    if (gate_evf_ui == 1) return 0u;
    if (gate_evf_ui == 2) return 1u;
    u32 dm = g100d_disp_mode();
    return (dm == 1u || dm == 12u) ? dm : 0u;
}
static void sync_fb_dims(void)
{
    u32 mgr = *(volatile u32 *)(G100D_UI_LCD_MGR_RAM + 0x2Cu);
    if (mgr >= 0x04000000u && mgr < 0x10000000u && !(mgr & 3u)) {
        u32 w = *(volatile u16 *)(mgr + 8u);
        u32 h = *(volatile u16 *)(mgr + 10u);
        u32 st = *(volatile u16 *)(mgr + 12u);
        if (w >= 1024u && h >= 768u && st >= 4096u) { g_fb_w = 1024u; g_fb_h = 768u; }
        else { g_fb_w = G100D_SCR_W; g_fb_h = G100D_SCR_H; }
    }
    u32 dm = g100d_eff_disp_mode();
    g_evf_mode = (dm != 0u) ? 1u : 0u;
    if (dm == 1u && g_evf_max_h < 768u) g_evf_max_h = 768u;
    else if (g_evf_max_h < G100D_SCR_H) g_evf_max_h = G100D_SCR_H;
}
void g100d_evf_sync_now(void)
{
    sync_fb_dims();
}
static void osd_copy_rows_clean(u32 dst_fb, u32 src_fb, u32 y0, u32 y1)
{
    if (!dst_fb || !src_fb || dst_fb == src_fb || y1 <= y0) return;
    if (y1 > 768u) y1 = 768u;''')
    edit('osd_copy_rows_clean(front, back, 0u, G100D_SCR_H);',
         'u32 rh = g_evf_max_h > G100D_SCR_H ? g_evf_max_h : G100D_SCR_H;\n        if (g_fb_h >= 768u) rh = 768u;\n        g_evf_max_h = 0u;\n        osd_copy_rows_clean(front, back, 0u, rh);')
    edit('hud_g100d_draw((u32 *)back, G100D_OSD_STRIDE, 1, 0);',
         '{\n            u32 _hdm = g100d_eff_disp_mode();\n            hud_g100d_draw_wh((u32 *)back, G100D_OSD_STRIDE, _hdm ? 1024 : HUD_W, _hdm ? 768 : HUD_H, 1, 0, _hdm == 12u);\n        }')
    edit('''            gd_disp_own();
            g_state.menu_open = 1u;''', '''            gd_disp_own();
            sync_fb_dims();
            g_last_disp_mode = g100d_eff_disp_mode();
            g_state.menu_open = 1u;''')
    edit('            if (menu_is_open() && g_need_vis_sync) {',
         '            if (menu_is_open()) { u32 _dm = g100d_eff_disp_mode(); if (_dm != g_last_disp_mode) { g_last_disp_mode = _dm; sync_fb_dims(); g_hash_valid = 0; g_ui_dirty = 1u; } }\n            if (menu_is_open() && g_need_vis_sync) {')

    # Gate draws directly onto the LCD (960x640) or EVF (1024x768) OSD layer: no bands, no scaling
    a = s.index('    if (front != g_hash_front) g_hash_valid = 0;\n#ifdef GATE_UI')
    b = s.index('/* Double-buffered 260x32 chip slots')
    s = s[:a] + '''    if (front != g_hash_front) g_hash_valid = 0;
    u32 t0 = (g_task_id && *(volatile u32 *)0x06A4C3B4u == 0x7F020020u) ? *(volatile u32 *)0x7F020024u : 0u;
    gate_paint((u32 *)front, !g_hash_valid);
    if (t0) { g_render_last_ticks = t0 - *(volatile u32 *)0x7F020024u; if (g_render_last_ticks > g_render_max_ticks) g_render_max_ticks = g_render_last_ticks; }
    g_need_prewarm = 0u; g_hash_front = front; g_hash_valid = 1; g_state.menu_renders++;
    return 1;
}

''' + s[b:]

    # Clean read-only OSD.BIN dump helper placed after get_lcd_fbs & g_band_buf declarations
    edit('''/* ---- Trampoline 3: disp_swap_should_freeze (0x054BEB94) ----''', '''/* ---- Silent LUT shot logger (A:\GATE_LOG.TXT): RAM-buffered during burst, flushed only when nova_fs_ok() ---- */
extern int gate_shot_info(const char **grp, const char **name, int *strength);
typedef struct {
    u8  yr, mon, day, hr, min, sec, str, pad;
    u32 shot;
    char grp[20];
    char name[20];
} gate_shot_t;
#define SHOT_Q_SZ 16u
static gate_shot_t g_shot_q[SHOT_Q_SZ];
static u32 g_shot_head, g_shot_tail;
static u32 g_shot_last_jc, g_shot_last_sc, g_shot_last_sf;
static u32 g_shot_last_ms, g_shot_last_src, g_shot_retry;
static u8  g_shot_init, g_shot_fail;

static void shot_copy_clean(char *dst, const char *src, int max)
{
    int i = 0;
    if (src) for (; i < max - 1 && src[i]; i++) {
        char c = src[i];
        dst[i] = (c == ',' || c == '\\r' || c == '\\n') ? ' ' : c;
    }
    dst[i] = 0;
}

static void shot_log_push(u32 sc, u32 now, u32 src)
{
    const char *grp = 0, *name = 0;
    int st = 0;
    if (!gate_shot_info(&grp, &name, &st)) return;
    u32 h = g_shot_head;
    u32 nxt = (h + 1u) & (SHOT_Q_SZ - 1u);
    if (nxt == g_shot_tail) g_shot_tail = (g_shot_tail + 1u) & (SHOT_Q_SZ - 1u);
    gate_shot_t *e = &g_shot_q[h];
    volatile const u8 *rb = (volatile const u8 *)G100D_RTC_BUF_RAM;
    volatile const u8 *rh = (volatile const u8 *)G100D_RTC_HMS_RAM;
    u8 yr = rb[0], mo = rb[1], dy = rb[2], hr = rb[3], mi = rb[4], se = rb[5];
    if (yr > 99u || mo < 1u || mo > 12u || dy < 1u || dy > 31u || hr >= 24u || mi >= 60u || se >= 60u) {
        yr = 0u; mo = 1u; dy = 1u;
        hr = rh[0] < 24u ? rh[0] : 0u;
        mi = rh[1] < 60u ? rh[1] : 0u;
        se = rh[2] < 60u ? rh[2] : 0u;
    }
    e->yr = yr; e->mon = mo; e->day = dy; e->hr = hr; e->min = mi; e->sec = se;
    e->str = (u8)(st > 100 ? 100 : st);
    e->shot = sc;
    shot_copy_clean(e->grp, grp, 20);
    shot_copy_clean(e->name, name, 20);
    g_shot_head = nxt;
    g_shot_last_ms = now ? now : 1u;
    g_shot_last_src = src;
}

static void shot_log_poll(void)
{
    if (p_recording() || !gd_card_ok()) return;
    u32 jc = g_jpeg_select_calls;
    u32 sc = g100d_shutter_count();
    u32 sf = g_shutter_full_edges;
    if (!g_shot_init) {
        g_shot_init = 1u;
        g_shot_last_jc = jc;
        g_shot_last_sc = sc;
        g_shot_last_sf = sf;
        return;
    }
    u32 now = g_ticks_ms ? g_ticks_ms : 1u;
    if (jc != g_shot_last_jc) {
        g_shot_last_jc = jc;
        g_shot_last_sc = sc;
        g_shot_last_sf = sf;
        if (g_shot_last_src >= 2u && g_shot_last_ms && (now - g_shot_last_ms) < 700u) {
            g_shot_last_src = 1u;
        } else {
            shot_log_push(sc, now, 1u);
        }
    } else if (sc != g_shot_last_sc) {
        g_shot_last_sc = sc;
        g_shot_last_sf = sf;
        if (!g_shot_last_ms || (now - g_shot_last_ms) >= 700u) shot_log_push(sc, now, 2u);
    } else if (sf != g_shot_last_sf) {
        g_shot_last_sf = sf;
        if (!g_shot_last_ms || (now - g_shot_last_ms) >= 700u) shot_log_push(sc, now, 3u);
    }
}

static char *shot_put2(char *p, u32 v) { *p++ = (char)('0' + (v / 10u) % 10u); *p++ = (char)('0' + (v % 10u)); return p; }
static char *shot_putu(char *p, u32 v)
{
    char t[12]; int n = 0;
    do { t[n++] = (char)('0' + (v % 10u)); v /= 10u; } while (v);
    while (n) *p++ = t[--n];
    return p;
}
static char *shot_puts(char *p, const char *s) { while (*s) *p++ = *s++; return p; }

static void shot_log_flush(void)
{
    if (g_shot_head == g_shot_tail) return;
    u32 now = g_ticks_ms ? g_ticks_ms : 1u;
    if (g_shot_last_ms && (now - g_shot_last_ms) < 3000u) return;
    if (g_shot_retry && (int)(now - g_shot_retry) < 0) return;
    if (!nova_fs_ok()) return;
    static const char HDR[] = "# GATE_LOG v1\\n";
    static const char PATH[] = "a:\\\\GATE_LOG.TXT";
    char *buf = (char *)g_band_buf;
    const u32 cap = 32768u;
    int n = p_file_read(PATH, buf, cap - 1024u);
    if (n < 14 || buf[0] != '#' || buf[1] != ' ') {
        for (int i = 0; i < 14; i++) buf[i] = HDR[i];
        n = 14;
    } else {
        if (n > 0 && buf[n - 1] != '\\n') buf[n++] = '\\n';
        if ((u32)n > 28672u) {
            int cut = n - 24576;
            while (cut < n && buf[cut] != '\\n') cut++;
            if (cut < n) cut++;
            int keep = n - cut;
            for (int i = 0; i < keep; i++) buf[14 + i] = buf[cut + i];
            n = 14 + keep;
        }
    }
    char *p = buf + n;
    char *end = buf + cap - 96u;
    u32 tail = g_shot_tail, head = g_shot_head;
    while (tail != head && p < end) {
        const gate_shot_t *e = &g_shot_q[tail];
        *p++ = '2'; *p++ = '0';
        p = shot_put2(p, e->yr); *p++ = '-';
        p = shot_put2(p, e->mon); *p++ = '-';
        p = shot_put2(p, e->day); *p++ = ' ';
        p = shot_put2(p, e->hr); *p++ = ':';
        p = shot_put2(p, e->min); *p++ = ':';
        p = shot_put2(p, e->sec); *p++ = ',';
        p = shot_putu(p, e->shot); *p++ = ',';
        p = shot_puts(p, e->grp); *p++ = ',';
        p = shot_puts(p, e->name); *p++ = ',';
        p = shot_putu(p, e->str); *p++ = '\\n';
        tail = (tail + 1u) & (SHOT_Q_SZ - 1u);
    }
    int total = (int)(p - buf);
    if (p_file_write(PATH, buf, (u32)total) == total) {
        g_shot_tail = tail;
        g_shot_fail = 0u;
        g_shot_retry = 0u;
    } else {
        g_shot_retry = now + 2000u;
        if (++g_shot_fail >= 3u) { g_shot_tail = tail; g_shot_fail = 0u; }
    }
}

static u32 g_osd_dump;
static void osd_probe_dump(void)
{
    u32 front, back;
    if (g_osd_dump != 1u || g_ticks_ms < 8000u || !gd_card_ok() || !nova_fs_ok() || !get_lcd_fbs(&front, &back, 0)) return;
    g_osd_dump = 2u;
    u8 *o = (u8 *)g_band_buf;
    dcache_clean_inv((void *)front, G100D_SCR_H * G100D_OSD_STRIDE * 4u);
    for (int y = 0; y < 213; y++) for (int x = 0; x < 320; x++) {
        u32 c = ((u32 *)front)[(3 * y + 1) * (int)G100D_OSD_STRIDE + 3 * x + 1];
        *o++ = (c & 0xffu) < 24u ? 0u : (u8)(1u + ((c >> 29) << 4 | (c >> 22 & 3u) << 2 | (c >> 14 & 3u)));
    }
    p_file_write("a:\\\\OSD.BIN", (const u8 *)g_band_buf, 320u * 213u);
}

/* ---- Trampoline 3: disp_swap_should_freeze (0x054BEB94) ----''')

    # Run optional read-only OSD.BIN dump, silent shot log poll/flush, & periodic idle EVF check (~200ms) while menu closed
    edit('''                /* Update double-buffered boot/status chip sprite */
                update_boot_chip_sprite();
            }''', '''                /* Update double-buffered boot/status chip sprite */
                shot_log_poll();
                if ((hud_div & 7u) == 0u) { sync_fb_dims(); gate_rest_make(); (void)gd_rest_alt(); g_rest_ready = 1u; }
                update_boot_chip_sprite();
                osd_probe_dump();
            }''')
    edit('                        g100d_probe_poll(g_ticks_ms, hm, 0);',
         '                        g100d_probe_poll(g_ticks_ms, hm, 0);\n                        shot_log_flush();')

    # The one box that stays in the corner of the live view, 48 x 64 pixels of the layer. Where the camera itself writes in
    # that corner (the count of the pictures, the touch tabs) it stands a little higher and further in.
    edit('static void restore_stock_fb_if_needed(void)\n{', '''unsigned char *gate_pool(void) { return g_lease_pool; }
static unsigned char g_shot_mem[22528] __attribute__((aligned(64)));
unsigned char *gate_shot_mem(void) { return g_shot_mem; }
extern const u16 *gate_rest(void); extern int gate_rest_make(void);
static u32 g_rest_alt;
#include "gate.h"
/* Does the camera write in this field of its own picture? Letters cover rows and columns; a line of the frame guide covers one
 * of them, and what it darkens has no colour. */
static int rest_used(u32 fb, u32 x0, u32 x1, u32 y0, u32 y1, u32 dy)
{
    u32 dm = g100d_eff_disp_mode(), half = dm == 12u, rows = 0u, cols = 0u;
    if (dm) { x0 = x0 * 16u / 15u & ~3u; x1 = x1 * 16u / 15u; y0 = y0 * 16u / 15u + 42u; y1 = y1 * 16u / 15u + 42u; }      /* the finder: the same signs, a little larger */
    for (u32 y = y0; y < y1; y += dy) {
        u32 *p = (u32 *)fb + (y >> half) * G100D_OSD_STRIDE, hit = 0u; dcache_clean_inv(p + x0, (x1 - x0) * 4u);
        for (u32 x = x0; x < x1; x += 4u) if ((p[x] & 0xffu) > 96u && p[x] >> 8) hit |= 1u << ((x - x0) >> 2);
        rows += hit != 0u; cols |= hit;
    }
    return rows > 2u && (cols & (cols - 1u));
}
int gd_rest_alt(void)
{
    u32 front, back;
    if (get_lcd_fbs(&front, &back, 0) && back) g_rest_alt = rest_used(back, 808u, 888u, 590u, 626u, 4u) || rest_used(back, 916u, 956u, 276u, 548u, 8u);
    return (int)g_rest_alt;
}
static volatile u32 g_rest_ready; static u32 g_rest_was;      /* it may stand there; where it was drawn last: 1, 2, 0 = nowhere */
static void rest_rows(u32 fb, u32 alt, const u16 *s)      /* s = 0: take it away */
{
    u32 dm = g100d_eff_disp_mode(), half = dm == 12u, x = (u32)rest_x(dm != 0u, (int)alt) + (dm ? 32u : 0u), y = (u32)rest_y(dm != 0u, (int)alt) + (dm ? 64u : 0u);
    for (u32 j = 0u; j < 64u; j += 1u + half) {
        u32 *d = (u32 *)fb + ((y + j) >> half) * G100D_OSD_STRIDE + x; dcache_clean_inv(d, 192u);
        for (u32 i = 0u; i < 48u; i++) { u32 c = s ? s[j * 48u + i] : 0u, r = c >> 11, g = c >> 5 & 63u, b = c & 31u; d[i] = s ? (r << 3 | r >> 2) << 24 | (g << 2 | g >> 4) << 16 | (b << 3 | b >> 2) << 8 | 255u : 0u; }
        dcache_clean(d, 192u);
    }
}
static void rest_draw(u32 fb) { const u16 *s = gate_rest(); if (s && fb) { rest_rows(fb, g_rest_alt, s); g_rest_was = 1u + (g_rest_alt != 0u); } }
#include "gate_batt.inc"
extern int gate_batt, g100d_battery_percent(void);
static void batt_draw(u32 fb)
{
    u32 dm = g100d_disp_mode(); int evf = dm == 1u || dm == 12u, half = dm == 12u, x1 = evf ? 1007 : 944, y = evf ? 98 : 52, pct = gate_batt ? g100d_battery_percent() : 0;
    batt_put((u32 *)fb, G100D_OSD_STRIDE, x1, y, half, pct > 0 && batt_room((u32 *)fb, G100D_OSD_STRIDE, x1, y, half) ? pct : 0);
}
/* The picture with the camera's own signs on it: not a picture that is played, not the panel that fills the screen with settings. */
static int on_picture(u32 fb)
{
    if (!fb || *(volatile u32 *)0x06A41D8Cu != 1u) return 0;
    u32 dm = g100d_eff_disp_mode(), ox = dm ? 352u : 320u, oy = dm ? 284u : 220u, full = 0u;
    for (u32 i = 0u; i < 4u; i++) { u32 *p = (u32 *)fb + ((oy + 200u * (i >> 1)) >> (dm == 12u)) * G100D_OSD_STRIDE + ox + 320u * (i & 1u); dcache_clean_inv(p, 4u); full += (*p & 255u) >= 0xC0u; }
    return full < 3u;
}
static void restore_stock_fb_if_needed(void)
{''')
    # what the camera drew before came back together with the box of then: it goes, and the one of now stands there at once
    edit('        osd_copy_rows_clean(front, back, 0u, rh);', '''        osd_copy_rows_clean(front, back, 0u, rh);
        u32 live = (u32)on_picture(front);
        if (g_rest_was && (!live || !gate_rest() || g_rest_was != 1u + (g_rest_alt != 0u))) { rest_rows(front, g_rest_was - 1u, 0); g_rest_was = 0u; }
        if (live) { rest_draw(front); batt_draw(front); }''')
    edit('    if ((cfg.guides || cfg.safe) && !g_lease_used) {', '''    u32 shown_back = 0u; int over = !g_lease_used && get_lcd_fbs(0, &shown_back, 0) && on_picture(shown_back);
    if ((cfg.guides || cfg.safe) && over) {''')
    edit('''    if (g_chip_ready && !g_lease_used) {
        u32 front = 0u''', '''    if (g_rest_ready && over) { rest_draw(shown_back); batt_draw(shown_back); } else g_rest_was = 0u;
    if (g_chip_ready && !g_lease_used && (over || g_chip_prev_k != 1)) {
        u32 front = 0u''')
    edit('''            } else if (!gd_card_ok()) {
                g_chip_ready = 0u;''', '''            } else if (!gd_card_ok()) {
                g_chip_ready = 0u; g_rest_ready = 0u;''')
    # The rear dial is not the same as up and down while Gate is open
    edit('    if (g & GKEY_DIAL_L) k |= horiz ? K_LEFT  : K_UP;\n    if (g & GKEY_DIAL_R) k |= horiz ? K_RIGHT : K_DOWN;\n', '''    int open_ = g100d_quick_open();
    if (g & GKEY_DIAL_L) k |= open_ ? 0x100000u : horiz ? K_LEFT  : K_UP;
    if (g & GKEY_DIAL_R) k |= open_ ? 0x200000u : horiz ? K_RIGHT : K_DOWN;
''')
    edit('/* ---- Map G100D raw key bits -> NOVA K_* bits ---- */', '''/* 1 = the camera talks to a lens, the same sign its own curtain logic uses (see efc_attach) */
int g100d_lens_on(void) { return *(volatile u8 *)0x06A47798u == 1u; }

/* ---- Map G100D raw key bits -> NOVA K_* bits ---- */
extern int g100d_quick_open(void);''')

    # Fast 0.3s boot restore without progress animation
    a = s.index('    /* 5. Exact GX80 boot progress sequence')
    b = s.index('    g100d_cfg_begin();\n', a)
    s = s[:a] + '''    nova_sleep(300);
    if (cfg_load_result > 0) { feat_boot_apply(); g100d_restore_video(); }
    boot_led(NB_RUNNING);
    if (p_fopen("a:\\\\PROBE.REQ") == 0) { p_fclose(); g_osd_dump = 1u; }
''' + s[b:]
    return s
