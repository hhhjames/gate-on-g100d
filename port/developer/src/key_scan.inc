/* Key packets (V1.5 hook site 0x04D22D1A), four words per key group:
 *   [0] held  [1] pressed  [2] repeating  [3] released      camera keys and rear dial
 *   [4..7]    the same for the front dial (bit 0 = left, bit 1 = right)
 * The camera sends one packet per key event, not one per tick. So a tap handed back to the camera must fit in the
 * packet that ends it: anything postponed to "the next scans" would fire together with whatever is pressed next. */
#define DIAL_BITS   (GKEY_DIAL_L | GKEY_DIAL_R)
#define SHUTTER_BITS (GKEY_SHUTTER_HALF | GKEY_SHUTTER_FULL)
#define ARROW_BITS  (GKEY_UP | GKEY_DOWN | GKEY_LEFT | GKEY_RIGHT)
static u32 g_blocked;                       /* the opening key while the camera must not see it */
static volatile u32 g_short_pass;           /* 1=short-press trigger handed off to stock hold / combo */
extern int nova_trig_mode;

static u32 nova_trig_mask(void)
{
    switch (cfg.open_combo) {
    case 0: return GKEY_CENTER;
    case 2: return GKEY_FN1;        /* Physical Fn1 (top Exp Comp):    0x00080000 */
    case 3: return GKEY_DEL;        /* Physical Fn2 (back Q.MENU/Del): 0x00000080 */
    case 4: return 0x00004000u;     /* Physical Fn3 (top LVF switch):  0x00004000, on other bodies GKEY_FN3 */
    case 5: return GKEY_FN4;        /* Physical Fn4 (top Send/AF-AE):  0x00400000 */
    default: return GKEY_DISP;
    }
}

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
        g_short_pass = 0u;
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
        g_short_pass = 0u;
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
        g_short_pass = 0u;
        if (!(held & ~DIAL_BITS)) { g_wait_release = 0u; g_blocked = 0u; }
        return;
    }
    if (s9_native_active() || p_recording()) {
        g_hold_active = 0u;
        g_blocked = 0u;
        g_short_pass = 0u;
        return;
    }

    u32 trig = nova_trig_mask();
    if (cfg.open_combo == 4 && (held & GKEY_FN3)) trig = GKEY_FN3;
    u32 app_now = *(volatile u32 *)0x06A41D8Cu;
    int short_mode = (nova_trig_mode == 1 && trig != GKEY_CENTER && app_now == 1u);
    int s9_ready = s9_enabled && (app_now == 1u);
    /* S9: a short MENU on live view opens the S9 menu. */
    if (s9_ready && trig != GKEY_CENTER && (held & ~prev & GKEY_CENTER)) {
        g_open_mode = 1u;
        g_wait_release = 1u;
        g_hold_active = 0u;
        g_blocked = 0u;
        g_short_pass = 0u;
        kbuf_keep(kbuf, 0u);
        return;
    }
    if (!short_mode) {
        g_short_pass = 0u;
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
            kbuf[2] &= ~key;
            kbuf[3] |= key;
        }
        return;
    }

    /* Short-press mode (DISP/Fn1..Fn4 on live view): quick tap (<380 ms) opens Gate;
     * holding >=380 ms or combining with another key (e.g. Fn4+S1) hands off cleanly to stock. */
    if (!g_blocked) {
        if (held == trig && (kbuf[1] & trig) && !prev) {
            g_blocked = trig;
            g_hold_t0 = g_ticks_ms;
            g_hold_active = 1u;
            g_short_pass = 0u;
            kbuf_keep(kbuf, ~trig);
        }
        return;
    }
    u32 key = g_blocked;
    if (held == key) {
        if (!g_short_pass && (g_ticks_ms - g_hold_t0) >= 380u) {
            g_short_pass = 1u;
            kbuf[0] |= key;
            kbuf[1] |= key;
        }
        if (!g_short_pass) kbuf_keep(kbuf, ~key);
        return;
    }
    if (!held && (kbuf[3] & key)) {
        int was_pass = (int)g_short_pass;
        u32 dt = g_ticks_ms - g_hold_t0;
        g_hold_active = 0u;
        g_blocked = 0u;
        g_short_pass = 0u;
        if (!was_pass) {
            if (dt < 380u) {
                g_open_mode = 2u;
                kbuf_keep(kbuf, ~key);
            } else {
                kbuf[0] &= ~key;
                kbuf[1] |= key;
                kbuf[2] &= ~key;
                kbuf[3] |= key;
            }
        }
        return;
    }
    if (!g_short_pass && (held & key)) {
        /* Combo with another key (e.g. Fn4 + S1): immediately hand key off to stock. */
        g_short_pass = 1u;
        g_hold_active = 0u;
        kbuf[0] |= key;
        kbuf[1] |= key;
        return;
    }
    if (!(held & key)) {
        g_hold_active = 0u;
        g_blocked = 0u;
        g_short_pass = 0u;
    }
}
