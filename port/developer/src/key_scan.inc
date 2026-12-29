/* Key packets (V1.5 hook site 0x04D22D1A), four words per key group:
 *   [0] held  [1] pressed  [2] repeating  [3] released      camera keys and rear dial
 *   [4..7]    the same for the front dial (bit 0 = left, bit 1 = right)
 * The camera sends one packet per key event, not one per tick. So a tap handed back to the camera must fit in the
 * packet that ends it: anything postponed to "the next scans" would fire together with whatever is pressed next. */
#define DIAL_BITS   (GKEY_DIAL_L | GKEY_DIAL_R)
#define SHUTTER_BITS (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL)
#define ARROW_BITS  (GKEY_UP | GKEY_DOWN | GKEY_LEFT | GKEY_RIGHT)
static u32 g_blocked;                       /* the opening key while the camera must not see it */

static void kbuf_keep(u32 *kbuf, u32 mask) { for (int i = 0; i < 4; i++) kbuf[i] &= mask; }

void key_scan_pre(u32 *kbuf)
{
    g_state.key_scan_calls++;
    if (!kbuf) return;
    if (++g_heartbeat > 150u) {
        /* NOVA's task stopped: hand every key back to the camera. */
        g_state.menu_open = 0u;
        g_wait_release = 0u;
        g_hold_active = 0u;
        g_blocked = 0u;
        g_chip_ready = 0u;
        return;
    }
    u32 held = (kbuf[0] | kbuf[1]) & ~kbuf[3];
    u32 front = kbuf[5] & 3u;
    if (held | front) {
        u32 t = g_ticks_ms ? g_ticks_ms : 1u;
        g_last_input = t;
        if (held & SHUTTER_BITS) g_last_shutter = t;
    }
    u32 prev = g_prev_held;
    g_prev_held = held & ~DIAL_BITS;
    if (((held & ~prev) & GKEY_SHUTTER_FULL) && !p_recording()) g_shutter_full_edges++;
    g_raw_keys = map_gkey_to_nova(held & ~DIAL_BITS);      /* a click has no release packet: it must not count as a key held down */

    if (g_state.menu_open) {
        g_blocked = 0u;
        if (held & SHUTTER_BITS) {
            g_shutter_exit = 1u;
            g_wait_release = 0u;
            g_hold_active = 0u;
            kbuf_keep(kbuf, SHUTTER_BITS);
            return;
        }
        u32 clicks = (kbuf[1] & DIAL_BITS) | front;        /* one packet per click, so every packet counts */
        u32 edge = kbuf[1] & ~(prev | DIAL_BITS);
        kbuf_keep(kbuf, SHUTTER_BITS);
        for (int i = 4; i < 8; i++) kbuf[i] &= ~3u;        /* the front dial must not change exposure behind the menu */
        held &= ~DIAL_BITS;
        if (g_wait_release) {
            if (!held) g_wait_release = 0u;
            return;
        }
        if (edge | clicks) {
            u32 k = map_gkey_to_nova(edge | (clicks & DIAL_BITS)) | map_front_dial(clicks & 3u);
            g_key_rep_t0 = g_ticks_ms + 320u;
            kq_push(k, map_gkey_to_nova(held));
        } else if ((held & ARROW_BITS) && (int)(g_ticks_ms - g_key_rep_t0) >= 0) {
            g_key_rep_t0 = g_ticks_ms + 90u;
            kq_push(map_gkey_to_nova(held & ARROW_BITS), map_gkey_to_nova(held));
        }
        return;
    }

    if (g_wait_release) {
        kbuf_keep(kbuf, 0u);
        if (!(held & ~DIAL_BITS)) { g_wait_release = 0u; g_blocked = 0u; }
        return;
    }
    if (s9_native_active() || p_recording()) {
        g_hold_active = 0u;
        g_blocked = 0u;
        return;
    }
    /* EVF safety guard: if EVF is actively swapping and LCD is asleep, never swallow keys for an invisible LCD menu. */
    if (g_evf_swap_calls && (g_ticks_ms - g_last_evf_ms) < 500u && (g_ticks_ms - g_last_lcd_ms) > 500u) {
        g_hold_active = 0u;
        g_blocked = 0u;
        return;
    }

    u32 trig = (cfg.open_combo == 0) ? GKEY_CENTER : (cfg.open_combo == 2 ? GKEY_FN1 : GKEY_DISP);
    int s9_ready = s9_enabled && (*(volatile u32 *)0x06A41D8Cu == 1u);
    /* S9: a short MENU on live view opens the S9 menu. */
    if (s9_ready && trig != GKEY_CENTER && (held & ~prev & GKEY_CENTER)) {
        g_open_mode = 1u;
        g_wait_release = 1u;
        g_hold_active = 0u;
        g_blocked = 0u;
        kbuf_keep(kbuf, 0u);
        return;
    }
    /* Holding the opening key opens NOVA; until that is decided the camera does not see the key. */
    if (!g_blocked) {
        if (held == trig && (kbuf[1] & trig) && !prev) {
            g_blocked = trig;
            g_hold_t0 = g_ticks_ms;
            g_hold_active = 1u;
            kbuf_keep(kbuf, ~trig);
        }
        return;
    }
    u32 key = g_blocked;
    int tap = g_hold_active && !held && (kbuf[3] & key);
    kbuf_keep(kbuf, ~key);
    if (held != key) g_hold_active = 0u;            /* released, or another key or the dial joined in */
    if (!held) g_blocked = 0u;
    if (!tap) return;
    if (s9_ready && key == GKEY_CENTER) {
        g_open_mode = 1u;
    } else {
        kbuf[1] |= key;                             /* the whole tap in this one packet: pressed and released */
        kbuf[3] |= key;
    }
}
