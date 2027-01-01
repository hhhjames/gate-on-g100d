/* The Gate edition draws no canisters. What is left of can.c is what the film boxes need: the text of every film's label
 * and the ramps its inks are taken from, and the work memory the menu borrows while it is open. */
#include "can.h"
#include "filmdb.h"
#include "looks.h"
#include "feat.h"
#include "gate.h"

static const u32 RAMP_DEF[R_COUNT][4] = {            /* dark, middle, light, where the middle is */
    { 0x040303, 0, 0xFFFCF6, 0 }, { 0x050608, 0x878F98, 0xF4F7FA, 150 }, { 0x080402, 0xF4A81C, 0xFFF2D2, 185 }, { 0x080202, 0xDF262D, 0xFFD8D4, 150 },
    { 0x080302, 0xEA5D1E, 0xFFDEC9, 160 }, { 0x060102, 0x9C1320, 0xF6C4C8, 120 }, { 0x020604, 0x13894B, 0xD0F5DF, 140 }, { 0x040208, 0x5A2D8A, 0xE9DCF7, 120 },
    { 0x020508, 0x1E77C6, 0xD5EBFF, 150 }, { 0x080302, 0x6A3A2B, 0xDFC4B4, 135 } };
static u32 between(u32 a, u32 b, int t, int n) { u32 r = 0; for (int s = 0; s < 24; s += 8) { int x = a >> s & 255, y = b >> s & 255; r |= (u32)(x + (y - x) * t / n) << s; } return r | 0xff000000u; }
u32 can_ramp(int ramp, int lv)
{
    const u32 *d = RAMP_DEF[(u32)ramp % R_COUNT]; int m = (int)d[3]; lv = lv < 0 ? 0 : lv > 255 ? 255 : lv;
    return !m ? between(d[0], d[2], lv, 255) : lv <= m ? between(d[0], d[1], lv, m) : between(d[1], d[2], lv - m, 255 - m);
}
void can_init(void) {}
void can_lease(int on)                               /* while it is lent out the live view draws nothing from it, see gate_pool() */
{
    static void *p;
    if (on && !p) p = p_lease(GATE_ARENA); else if (!on && p) { p_unlease(p); p = 0; }
}
static const filmspec SPEC_OFF = { "", "LUMIX", "Camera style", "", "DIGITAL", "Camera", 200, SH_LUMIX, 1, 3, 3, 3, 0, LS_STRIPES, 60,
    { { R_METAL, 150 }, { R_METAL, 150 }, { R_GRAY, 30 }, { R_GRAY, 26 }, { R_GRAY, 26 } }, "NO FILM", "CAMERA", "OFF", "PHOTO STYLE" };
static const filmspec SPEC_CARD = { "", "CARD", "", "", "C-41", "Card", 400, SH_CARD, 3, 3, 3, 3, 0, LS_BAND, 0,
    { { R_GRAY, 40 }, { R_AMBER, 186 }, { R_GRAY, 20 }, { R_GRAY, 20 }, { R_GRAY, 238 } }, "NOVA LAB", "MY LOOK", "SD", "LOOK FILE" };
const filmspec *can_spec(int film)
{
    static int ok;                                   /* 1: the labels belong to the films of this build, 2: they do not */
    if (!ok) { ok = n_filmdb == n_looks ? 1 : 2; for (int i = 0; i < n_looks && ok == 1; i++) { const char *a = filmdb[i].name, *b = looks[i].name; while (*a && *a == *b) a++, b++; if (*a != *b) ok = 2; } }
    return film <= 0 ? &SPEC_OFF : film <= n_looks && ok == 1 ? &filmdb[film - 1] : &SPEC_CARD;
}
