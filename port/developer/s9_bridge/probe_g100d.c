/* probe_g100d.c - Compact read-only real-camera probe for Panasonic DC-G100D (V1.5).
 *
 * Trigger: place A:\PROBE.REQ (strict 8.3 name for camera FAT/exFAT) on the SD card root.
 *   Optional line "MEM=1" also tests transient hdf_oem_alloc(19.7K / 256K) & frees immediately.
 * Output: A:\PROBE.TXT (phase 1 after boot ready; phase 2 refreshed once after still/EVF).
 */
#include <stdarg.h>
#include "probe_g100d.h"
#include "g100d.h"
#include "feat.h"
#include "preview_version.h"
#ifdef GATE_UI
#include "sound_g100d.h"
#endif

extern int g100d_my_groups(void);
extern int g100d_native_vlog(void);
extern int g100d_is_4kphoto(void);
extern int g100d_rec_fmt_is_mp4(void);
extern volatile u32 g_lut_unit_cnt[4];
extern volatile u32 g_lut_sec_snap[2][4];
extern volatile u32 g_jpeg_select_calls;
extern volatile u32 g_lcd_swap_calls, g_evf_swap_calls;
extern volatile u32 g_render_last_ticks, g_render_max_ticks;
extern volatile u32 g_livend_stop_sent;
#ifdef NOVA_PROBE_EXT
extern volatile u32 g_egl_seen[4];
#endif

static u8 g_probe_st;   /* 0=unchecked, 1=absent, 2=phase1, 3..5=phase2 refreshes */
static u8 g_probe_mem;
static u32 g_probe_t1, g_probe_sig;

typedef struct { char *p, *end; } pbuf;

static void pf(pbuf *b, const char *fmt, ...)
{
    static const char H[] = "0123456789ABCDEF";
    va_list ap;
    va_start(ap, fmt);
    for (; *fmt && b->p < b->end; fmt++) {
        if (*fmt != '%') { *b->p++ = *fmt; continue; }
        fmt++;
        if (*fmt == 's') {
            const char *s = va_arg(ap, const char *);
            while (*s && b->p < b->end) *b->p++ = *s++;
        } else if (*fmt == 'u') {
            u32 v = va_arg(ap, u32);
            char t[12]; int n = 0;
            do { t[n++] = (char)('0' + (v % 10u)); v /= 10u; } while (v);
            while (n > 0 && b->p < b->end) *b->p++ = t[--n];
        } else if (*fmt == 'x' || *fmt == 'h' || *fmt == 'b') {
            int d = (*fmt == 'x') ? 8 : (*fmt == 'h' ? 4 : 2);
            u32 v = va_arg(ap, u32);
            for (int i = d - 1; i >= 0 && b->p < b->end; i--) *b->p++ = H[(v >> (i * 4)) & 0xFu];
        }
    }
    va_end(ap);
    *b->p = 0;
}

static void pf_arr(pbuf *b, const char *pre, const volatile u32 *a, int n, int hex)
{
    pf(b, "%s", pre);
    for (int i = 0; i < n; i++) pf(b, hex ? (i ? ",%x" : "%x") : (i ? ",%u" : "%u"), a[i]);
}

static u32 crc32_mem(u32 addr, u32 len)
{
    const volatile u8 *s = (const volatile u8 *)addr;
    u32 c = 0xFFFFFFFFu;
    for (u32 i = 0; i < len; i++) {
        c ^= s[i];
        for (int k = 0; k < 8; k++) c = (c >> 1) ^ (0xEDB88320u & (u32)(-(i32)(c & 1u)));
    }
    return ~c;
}

#ifdef NOVA_PROBE_EXT
static void dump_mgr(pbuf *b, const char *tag, u32 ptr_addr, u32 swaps)
{
    u32 mgr = *(const volatile u32 *)ptr_addr;
    pf(b, "%s=%x", tag, mgr);
    if (mgr >= 0x04000000u && mgr < 0x10000000u && !(mgr & 3u)) {
        pf(b, " egl=%x %ux%u s=%u f=%u fb=%x,%x",
           *(const volatile u32 *)(mgr + 4u),
           (u32)*(const volatile u16 *)(mgr + 8u), (u32)*(const volatile u16 *)(mgr + 10u),
           (u32)*(const volatile u16 *)(mgr + 12u), (u32)*(const volatile u16 *)(mgr + 14u),
           *(const volatile u32 *)(mgr + 16u), *(const volatile u32 *)(mgr + 20u));
    }
    pf(b, " sw=%u\n", swaps);
}
#endif

static int probe_write(int phase, u32 hook_mask, int (*alloc_fn)(u32, u32 *, u32 *))
{
    pbuf b = { nova_scratch, nova_scratch + NOVA_SCRATCH - 16 };

    pf(&b, "# NOVA Probe p=%u " NOVA_VERSION "\nFW=%h,%h HK=%h APP=%u PS=%b/%b V=%u M=%u K=%u\n",
       (u32)phase, (u32)*(const volatile u16 *)0x04B181E2u, (u32)*(const volatile u16 *)0x04B60000u,
       hook_mask, *(const volatile u32 *)0x06A41D8Cu,
       (u32)*(const volatile u8 *)0x0865F434u, (u32)*(const volatile u8 *)0x0865F43Eu,
       (u32)g100d_native_vlog(), (u32)g100d_rec_fmt_is_mp4(), (u32)g100d_is_4kphoto());

    pf_arr(&b, "LUT_U=", g_lut_unit_cnt, 4, 0);
    pf_arr(&b, "\nSEC0=", g_lut_sec_snap[0], 4, 1);
    pf_arr(&b, " SEC1=", g_lut_sec_snap[1], 4, 1);
    pf(&b, "\nLUT=n:%u g:%u i:%u J=%u\n",
       (u32)n_luts, (u32)g100d_my_groups(), (u32)cfg.lut, g_jpeg_select_calls);

#ifdef NOVA_PROBE_EXT
    dump_mgr(&b, "LCD", G100D_UI_LCD_MGR_RAM + 0x2Cu, g_lcd_swap_calls);
    dump_mgr(&b, "EVF", G100D_UI_EVF_MGR_RAM + 0x2Cu, g_evf_swap_calls);
    pf(&b, "RND=%u,%u TMR=%x LC=%u,%h,%u STP=%u LENS=%u\n",
       g_render_last_ticks, g_render_max_ticks, *(const volatile u32 *)0x06A4C3B4u,
       *(const volatile u32 *)(0x06A46A3Cu + 0x28u), *(const volatile u32 *)(0x06A46A3Cu + 0x2Cu),
       *(const volatile u32 *)(0x06A46A3Cu + 0x30u), g_livend_stop_sent,
       (u32)*(const volatile u8 *)0x06A47798u);

    if (g_probe_mem && alloc_fn) {
        u32 p1 = 0, l1 = 0, p2 = 0, l2 = 0;
        int ok1 = alloc_fn(19712u, &p1, &l1);
        int ok2 = alloc_fn(262144u, &p2, &l2);
        pf(&b, "MEM=%u,%x,%u;%u,%x,%u\n", (u32)ok1, p1, l1, (u32)ok2, p2, l2);
    }
    pf_arr(&b, "EGL=", g_egl_seen, 4, 1);
    pf(&b, "\n");
#else
    (void)alloc_fn; (void)g_probe_mem;
#endif

#ifdef GATE_UI
    extern volatile u32 g_evf_mode;
    { u32 s[18]; g100d_sound_probe(s); pf(&b, "SND=%x,%u", s[0], s[1]); for (int i = 2; i < 14; i++) pf(&b, ",%h", s[i]); pf_arr(&b, " REF=", s + 14, 4, 1); pf(&b, "\nDM=%u EVFM=%u\n", *(const volatile u32 *)0x084753F4u, g_evf_mode); }
    { const volatile u32 *av = (const volatile u32 *)0x084753D0u; pf(&b, "AVIO=%x", *(const volatile u32 *)G100D_OSD_STATE_PTR); for (int i = 0; i < 14; i++) pf(&b, ",%x", av[i]); pf(&b, "\n"); }
#endif
    static const u32 CRCS[8] = { 0x04F5BB18u, 125u * 0x74u, 0x050357BCu, 180u * 0x3Cu, 0x0528F1B4u, 256u, 0x0528CA3Cu, 1280u };
    pf(&b, "VCRC=");
    for (int i = 0; i < 4; i++) pf(&b, i ? ",%x" : "%x", crc32_mem(CRCS[2 * i], CRCS[2 * i + 1]));
    pf(&b, " VS=%h,%h,%h,%x,%x,%x\nEND\n",
       (u32)*(const volatile u16 *)0x04E3344Au, (u32)*(const volatile u16 *)0x04E334A8u,
       (u32)*(const volatile u16 *)0x04C444F2u, *(const volatile u32 *)0x04C44790u,
       *(const volatile u32 *)(0x050357BCu + 139u * 0x3Cu),
       *(const volatile u32 *)(0x050357BCu + 151u * 0x3Cu));

    int n = (int)(b.p - nova_scratch);
    return p_file_write("a:\\PROBE.TXT", nova_scratch, (u32)n) == n ? 1 : 0;
}

int g100d_probe_poll(u32 now_ms, u32 hook_mask, int (*oem_alloc_probe)(u32, u32 *, u32 *))
{
    if (g_probe_st == 1u || g_probe_st >= 6u) return 0;
    if (g_probe_st == 0u) {
        if (p_fopen("a:\\PROBE.REQ") != 0) { g_probe_st = 1u; return 0; }
        char req[64];
        int n = p_fread(req, sizeof(req) - 1u);
        p_fclose();
        if (n < 0) n = 0;
        req[n] = 0;
        g_probe_mem = 0u;
        for (int i = 0; i + 4 < n; i++) {
            if ((req[i] | 32) == 'm' && (req[i + 1] | 32) == 'e' && (req[i + 2] | 32) == 'm' &&
                req[i + 3] == '=' && req[i + 4] == '1') g_probe_mem = 1u;
        }
        g_probe_st = 2u;
    }
    if (g_probe_st == 2u) {
        if (probe_write(1, hook_mask, oem_alloc_probe)) {
            g_probe_st = 3u;
            g_probe_t1 = now_ms ? now_ms : 1u;
            g_probe_sig = 0u;
            return 1;
        }
        return 0;
    }
    u32 sig = g_lut_unit_cnt[1] + g_jpeg_select_calls +
              g_evf_swap_calls + g_livend_stop_sent
#ifdef NOVA_PROBE_EXT
              + (g_egl_seen[1] ? 1u : 0u)
#endif
              ;
    if (g_probe_st >= 3u && g_probe_st < 6u && (now_ms - g_probe_t1) >= 2500u && sig && sig != g_probe_sig) {
        if (probe_write(2, hook_mask, oem_alloc_probe)) {
            g_probe_st++;
            g_probe_t1 = now_ms ? now_ms : 1u;
            g_probe_sig = sig;
            return 1;
        }
    }
    return 0;
}
