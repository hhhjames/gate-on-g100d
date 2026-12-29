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
    edit('int ox = (HUD_W - HUD_CHIP_W) / 2;', 'int ox = ((g_evf_mode ? 1024 : HUD_W) - HUD_CHIP_W) / 2;')
    edit('(HUD_CHIP_Y + j)', '((g_evf_mode ? 88 : 72) + j)')
    edit('''                    if (c >> 24) dst[i] = s43_to_osd(c);
                }
                dcache_clean((void *)dst, (u32)HUD_CHIP_W * 4u);''', '''                    if ((c & 0xffu) && (!(dst[i] & 0xffu) || (c & 0xffu) > 128u)) dst[i] = c;
                }
                dcache_clean((void *)dst, (u32)HUD_CHIP_W * 4u);''')

    edit('static u8  g_lease_pool[96256] FAR', 'static u8  g_lease_pool[96384] FAR')      # four labels with their own colours

    # Shared 1024x768 OSD framebuffer support (G100D LCD uses top-left 960x640, EVF uses full 1024x768)
    edit('''static void osd_copy_rows_clean(u32 dst_fb, u32 src_fb, u32 y0, u32 y1)
{
    if (!dst_fb || !src_fb || dst_fb == src_fb || y1 <= y0) return;
    if (y1 > G100D_SCR_H) y1 = G100D_SCR_H;''', '''u32 g_fb_w = G100D_SCR_W, g_fb_h = G100D_SCR_H;
volatile u32 g_evf_mode, g_evf_outer_hits;
extern int gate_evf_ui;
static void sync_fb_dims(void)
{
    u32 mgr = *(volatile u32 *)(G100D_UI_LCD_MGR_RAM + 0x2Cu);
    if (mgr < 0x04000000u || mgr >= 0x10000000u || (mgr & 3u)) return;
    u32 w = *(volatile u16 *)(mgr + 8u);
    u32 h = *(volatile u16 *)(mgr + 10u);
    u32 st = *(volatile u16 *)(mgr + 12u);
    if (w >= 1024u && h >= 768u && st >= 4096u) { g_fb_w = 1024u; g_fb_h = 768u; }
    else { g_fb_w = G100D_SCR_W; g_fb_h = G100D_SCR_H; }
}
/* Detect EVF (1024x768) vs LCD (960x640) strictly from the verified shared OSD surface:
 * - Never allow stale EVF leftovers in y=644..764 (after switching EVF -> LCD) to hijack LCD and push the bottom dock off-screen!
 * - LCD draws its stock bottom exposure bar inside y=596..636 (where EVF is transparent live view); seeing stock HUD there snaps
 *   g_evf_mode back to 0 immediately. Outer EVF detection also requires horizontal transitions (rejects flat bezels/guide dimming). */
static void detect_evf_from_fb(u32 fb)
{
    sync_fb_dims();
    if (!fb || g_fb_w < 1024u || g_fb_h < 768u) { g_evf_mode = 0u; g_evf_outer_hits = 0u; return; }
    if (gate_evf_ui == 1) { g_evf_mode = 0u; g_evf_outer_hits = 0u; return; }
    if (gate_evf_ui == 2) { g_evf_mode = 1u; return; }
    u32 dim  = cfg.guides ? s43_to_osd((u32)cfg.guide_dim * 51u << 24) : 0u;
    u32 line = cfg.guides ? s43_to_osd(feat_guide_colour()) : 0u;
    u32 safe = cfg.safe   ? s43_to_osd(RGBA(255, 255, 255, 140)) : 0u;
    u32 lcd_bot = 0u, lcd_var = 0u;
    for (u32 y = 596u; y < 636u; y += 4u) {
        const volatile u32 *row = (const volatile u32 *)fb + y * G100D_OSD_STRIDE;
        dcache_clean_inv((void *)row, 960u * 4u);
        u32 prev = 0u;
        for (u32 x = 24u; x < 936u; x += 8u) {
            u32 v = row[x];
            int hit = (v & 0xFFu) > 24u && v != dim && v != line && v != safe;
            if (hit) lcd_bot++;
            if ((hit ? v : 0u) != prev) { lcd_var++; prev = hit ? v : 0u; }
        }
    }
    if (lcd_bot >= 20u && lcd_var >= 6u) { g_evf_mode = 0u; g_evf_outer_hits = 0u; return; }
    u32 outer = 0u, outer_var = 0u, inner = 0u;
    for (u32 y = 644u; y < 764u; y += 4u) {
        const volatile u32 *row = (const volatile u32 *)fb + y * G100D_OSD_STRIDE;
        dcache_clean_inv((void *)row, 1024u * 4u);
        u32 prev = 0u;
        for (u32 x = 8u; x < 1016u; x += 8u) {
            u32 v = row[x];
            int hit = (v & 0xFFu) > 24u && v != dim && v != line && v != safe;
            if (hit) outer++;
            if ((hit ? v : 0u) != prev) { outer_var++; prev = hit ? v : 0u; }
        }
    }
    for (u32 y = 8u; y < 636u; y += 8u) {
        const volatile u32 *row = (const volatile u32 *)fb + y * G100D_OSD_STRIDE;
        dcache_clean_inv((void *)(row + 960u), 64u * 4u);
        u32 prev = 0u;
        for (u32 x = 964u; x < 1020u; x += 4u) {
            u32 v = row[x];
            int hit = (v & 0xFFu) > 24u && v != dim && v != line && v != safe;
            if (hit) outer++;
            if ((hit ? v : 0u) != prev) { outer_var++; prev = hit ? v : 0u; }
        }
    }
    g_evf_outer_hits = outer;
    if (outer >= 12u && outer_var >= 6u) { g_evf_mode = 1u; return; }
    for (u32 y = 16u; y < 628u; y += 16u) {
        const volatile u32 *row = (const volatile u32 *)fb + y * G100D_OSD_STRIDE;
        dcache_clean_inv((void *)row, 960u * 4u);
        for (u32 x = 16u; x < 944u; x += 16u) {
            u32 v = row[x];
            if ((v & 0xFFu) > 24u && v != dim && v != line && v != safe) {
                if (++inner >= 12u) { g_evf_mode = 0u; return; }
            }
        }
    }
}
void g100d_evf_sync_now(void)
{
    u32 f0 = 0u;
    if (get_lcd_fbs(&f0, 0, 0) && f0) detect_evf_from_fb(f0);
}
static void osd_copy_rows_clean(u32 dst_fb, u32 src_fb, u32 y0, u32 y1)
{
    if (!dst_fb || !src_fb || dst_fb == src_fb || y1 <= y0) return;
    if (y1 > g_fb_h) y1 = g_fb_h;''')
    edit('osd_copy_rows_clean(front, back, 0u, G100D_SCR_H);', 'osd_copy_rows_clean(front, back, 0u, g_fb_h);')
    edit('hud_g100d_draw((u32 *)back, G100D_OSD_STRIDE, 1, 0);',
         'hud_g100d_draw_wh((u32 *)back, G100D_OSD_STRIDE, g_evf_mode ? 1024 : HUD_W, g_evf_mode ? 768 : HUD_H, 1, 0);')
    edit('''            gd_disp_own();
            g_state.menu_open = 1u;''', '''            gd_disp_own();
            { u32 f0 = 0u; if (get_lcd_fbs(&f0, 0, 0) && f0) detect_evf_from_fb(f0); }
            g_state.menu_open = 1u;''')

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
                if ((hud_div & 7u) == 0u) { u32 f0 = 0u; if (get_lcd_fbs(&f0, 0, 0) && f0) detect_evf_from_fb(f0); }
                update_boot_chip_sprite();
                osd_probe_dump();
            }''')
    edit('                        g100d_probe_poll(g_ticks_ms, hm, 0);',
         '                        g100d_probe_poll(g_ticks_ms, hm, 0);\n                        shot_log_flush();')

    # Fast 0.3s boot restore without progress animation
    a = s.index('    /* 5. Exact GX80 boot progress sequence')
    b = s.index('    g100d_cfg_begin();\n', a)
    s = s[:a] + '''    nova_sleep(300);
    if (cfg_load_result > 0) { feat_boot_apply(); g100d_restore_video(); }
    boot_led(NB_RUNNING);
    if (p_fopen("a:\\\\PROBE.REQ") == 0) { p_fclose(); g_osd_dump = 1u; }
''' + s[b:]
    return s
