"""The camera side of the Gate edition: crisp vector panel/menu, clean boot/switch toast, and optional read-only OSD.BIN dump."""


def gate_port(s):
    def edit(old, new):
        nonlocal s
        assert s.count(old) == 1, (s.count(old), old[:90])
        s = s.replace(old, new)

    # Toast slot (288x32) positioned cleanly at y=72 (right below top icon bar, never blocking center frame)
    edit('#include "hud_g100d.h"\n', '#define HUD_CHIP_W 288\n#include "hud_g100d.h"\nextern void gate_line(u32 *sprite, int w, int h, const char *s, int centre);\n')
    edit('''    g_target(buf, 0, 0, HUD_CHIP_W, HUD_CHIP_H, HUD_CHIP_W);
    feat_draw_chip(HUD_CHIP_W, HUD_CHIP_H, ctxt, ck);
    g_noclip();
''', '''    gate_line(buf, HUD_CHIP_W, HUD_CHIP_H, ctxt, 1);
''')
    edit('(HUD_CHIP_Y + j)', '(72 + j)')
    edit('''                    if (c >> 24) dst[i] = s43_to_osd(c);
                }
                dcache_clean((void *)dst, (u32)HUD_CHIP_W * 4u);''', '''                    if ((c & 0xffu) && (!(dst[i] & 0xffu) || (c & 0xffu) > 128u)) dst[i] = c;
                }
                dcache_clean((void *)dst, (u32)HUD_CHIP_W * 4u);''')

    edit('static u8  g_lease_pool[96256] FAR', 'static u8  g_lease_pool[96384] FAR')      # four labels with their own colours

    # Gate draws directly onto the 960x640 LCD layer: no bands, no scaling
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

    # Run optional read-only OSD.BIN dump once when PROBE.REQ is present
    edit('''                /* Update double-buffered boot/status chip sprite */
                update_boot_chip_sprite();
            }''', '''                /* Update double-buffered boot/status chip sprite */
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
