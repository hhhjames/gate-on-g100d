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
 * Panasonic draws stock LCD UI inside 0..959 x 0..639 only; stock EVF UI occupies y=640..767 & x=960..1023. */
static void detect_evf_from_fb(u32 fb)
{
    sync_fb_dims();
    if (!fb || g_fb_w < 1024u || g_fb_h < 768u) { g_evf_mode = 0u; g_evf_outer_hits = 0u; return; }
    u32 dim  = cfg.guides ? s43_to_osd((u32)cfg.guide_dim * 51u << 24) : 0u;
    u32 line = cfg.guides ? s43_to_osd(feat_guide_colour()) : 0u;
    u32 safe = cfg.safe   ? s43_to_osd(RGBA(255, 255, 255, 140)) : 0u;
    u32 outer = 0u, inner = 0u;
    for (u32 y = 644u; y < 764u; y += 4u) {
        const volatile u32 *row = (const volatile u32 *)fb + y * G100D_OSD_STRIDE;
        dcache_clean_inv((void *)row, 1024u * 4u);
        for (u32 x = 8u; x < 1016u; x += 8u) {
            u32 v = row[x];
            if ((v & 0xFFu) > 24u && v != dim && v != line && v != safe) outer++;
        }
    }
    for (u32 y = 8u; y < 636u; y += 8u) {
        const volatile u32 *row = (const volatile u32 *)fb + y * G100D_OSD_STRIDE;
        dcache_clean_inv((void *)(row + 960u), 64u * 4u);
        for (u32 x = 964u; x < 1020u; x += 4u) {
            u32 v = row[x];
            if ((v & 0xFFu) > 24u && v != dim && v != line && v != safe) outer++;
        }
    }
    g_evf_outer_hits = outer;
    if (outer >= 12u) { g_evf_mode = 1u; return; }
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
    edit('''/* ---- Trampoline 3: disp_swap_should_freeze (0x054BEB94) ----''', '''static u32 g_osd_dump;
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

    # Run optional read-only OSD.BIN dump & periodic idle EVF check (~200ms) while menu closed
    edit('''                /* Update double-buffered boot/status chip sprite */
                update_boot_chip_sprite();
            }''', '''                /* Update double-buffered boot/status chip sprite */
                if ((hud_div & 7u) == 0u) { u32 f0 = 0u; if (get_lcd_fbs(&f0, 0, 0) && f0) detect_evf_from_fb(f0); }
                update_boot_chip_sprite();
                osd_probe_dump();
            }''')

    # Fast 0.3s boot restore without progress animation
    a = s.index('    /* 5. Exact GX80 boot progress sequence')
    b = s.index('    g100d_cfg_begin();\n', a)
    s = s[:a] + '''    nova_sleep(300);
    if (cfg_load_result > 0) { feat_boot_apply(); g100d_restore_video(); }
    boot_led(NB_RUNNING);
    if (p_fopen("a:\\\\PROBE.REQ") == 0) { p_fclose(); g_osd_dump = 1u; }
''' + s[b:]
    return s
