/* Another sound for the electronic shutter.
 *
 * The camera keeps its sounds in one table in memory: {id, samples, 0, bytes, volume, flag}, ids counting up from 0, samples
 * 16 bit, mono, 48 kHz. The ids 0x0b..0x16 are the electronic shutter, three tones each of: burst, opening and closing (long
 * exposures), and one whole release. A sound of the user's takes the place of these twelve: only the two words "samples" and
 * "bytes" change, in memory, and the camera's own values come back with the choice "as built" or when the power goes off.
 * Nothing is hooked, nothing in the flash is touched.
 *
 * Where the table is was read from the sister model G100 (0x05046200 in its V1.3); here it is found by its form. A camera in
 * which nothing of that form is found keeps its own sound.
 *
 * SHUTTER.SND, made by tools/make_sound.py:
 *   header  'GSND', u16 version 1, u16 number of sounds (1..8), u32 0, u32 0
 *   sounds  64 bytes each: UTF-8 name[20], u32 place in the file, u32 bytes, 4 x {u32 from, u32 bytes} = the whole release,
 *           opening, closing, burst, as pieces of these samples; u32 0 */
#include "sound_g100d.h"
#include "g100d.h"
#include "feat.h"

enum { WHOLE, OPENING, CLOSING, BURST, PIECES, SOUNDS = 8, PCM = 0x7800, FIRST = 0x0b, OURS = 12, MOST_IDS = 64 };
#define LO 0x04A80000u
#define HI 0x05330000u
#define LIKELY 0x0502B964u                           /* the sister model's place, moved as much as the table next to it is */
typedef struct { u32 id, pcm, zero, bytes, volume, flag; } snd_rec;
typedef struct { char name[20]; u32 at, bytes, piece[PIECES][2], zero; } snd_head;
_Static_assert(sizeof(snd_rec) == 24 && sizeof(snd_head) == 64, "layouts");

static u8 pcm[PCM] __attribute__((section(".soundram"), aligned(64)));
static snd_head heads[SOUNDS] __attribute__((section(".far")));
static snd_rec own[OURS];                            /* the camera's own twelve */
static snd_rec *table;
static u32 scan;                                     /* how far the search has come */
static u8 card_read, n_heads, tried;
static u8 playing;                                   /* the sound that is in the table now */
int gate_shutter;
extern void p_osd_clean(const u32 *p, int w, int h);
extern int gd_card_ok(void);

/* ---- finding the table ---- */
static int ids_of(u32 a)                             /* the number of sounds, if a table begins here */
{
    const u32 *w = (const u32 *)a; int n = 0;
    if (w[0] || w[6] != 1u || w[12] != 2u || w[18] != 3u) return 0;
    for (; n < MOST_IDS && a + 24u * (u32)(n + 1) <= HI; n++) {
        const snd_rec *r = (const snd_rec *)a + n;
        if (r->id != (u32)n) break;
        if (r->zero || r->pcm < LO || r->pcm >= HI || (r->pcm & 1u) || !r->bytes || (r->bytes & 1u) || r->bytes > 0x40000u || r->pcm + r->bytes > HI) return 0;
        if (n >= FIRST && n < FIRST + OURS && (r->bytes < 0x400u || r->bytes > 0x8000u)) return 0;
    }
    return n >= FIRST + OURS ? n : 0;
}
static int seen(u32 from, u32 to) { for (u32 a = from; a + 24u * (FIRST + OURS) <= to; a += 4u) if (!*(const u32 *)a && ids_of(a)) { table = (snd_rec *)a; return 1; } return 0; }
static int search(u32 bytes)                         /* near the likely place first, then from the beginning; 1 = found */
{
    if (table) return 1;
    if (!scan) { scan = LO; if (seen(LIKELY - 0x10000u, LIKELY + 0x10000u)) goto found; }
    while (scan < HI && bytes) {
        u32 part = bytes < 0x40000u ? bytes : 0x40000u, end = scan + part + 0x400u;
        if (seen(scan, end < HI ? end : HI)) goto found;
        scan += part; bytes -= part;
    }
    return 0;
found:
    for (int i = 0; i < OURS; i++) own[i] = table[FIRST + i];
    return 1;
}

/* ---- the file ---- */
static void read_heads(void)
{
    static const char FILE_NAME[] = "a:\\SHUTTER.SND"; u32 h[4];
    card_read = 1; n_heads = 0;
    if (p_fopen(FILE_NAME)) return;
    u32 size = (u32)p_fsize();
    if (p_fread(h, sizeof h) == (int)sizeof h && h[0] == 0x444E5347u && (h[1] & 0xffffu) == 1u) {
        u32 n = h[1] >> 16; if (n > SOUNDS) n = SOUNDS;
        if (n && p_fread(heads, n * sizeof *heads) == (int)(n * sizeof *heads)) for (; n_heads < n; n_heads++) {
            snd_head *s = &heads[n_heads]; int ok = s->bytes && s->bytes <= PCM && s->at < size && s->bytes <= size - s->at; s->name[19] = 0;
            for (int i = 0; i < PIECES; i++) ok &= !((s->piece[i][0] | s->piece[i][1]) & 1u) && s->piece[i][1] >= 0x100u && s->piece[i][0] < s->bytes && s->piece[i][1] <= s->bytes - s->piece[i][0];
            if (!ok) break;
        }
    }
    p_fclose();
}

/* ---- putting it in ---- */
static int piece_of(int i) { return i < 3 ? BURST : i < 6 ? OPENING : i < 9 ? CLOSING : WHOLE; }
static void put(snd_rec *r, u32 samples, u32 bytes)  /* whoever plays it just now never reads past either sound */
{
    volatile snd_rec *v = r;
    if (bytes < v->bytes) { v->bytes = bytes; __asm__ volatile("dmb" ::: "memory"); v->pcm = samples; }
    else { v->pcm = samples; __asm__ volatile("dmb" ::: "memory"); v->bytes = bytes; }
}
static void stock(void)
{
    if (!playing) return;
    for (int i = 0; i < OURS; i++) put(&table[FIRST + i], own[i].pcm, own[i].bytes);
    p_osd_clean((const u32 *)&table[FIRST], OURS * 6, 1); playing = 0;
}
static const char *apply(void)
{
    tried = (u8)gate_shutter; stock();
    if (!gate_shutter) return 0;
    if (!table) return "The camera's sounds were not found";
    if (gate_shutter > n_heads) return "No SHUTTER.SND on the card";
    const snd_head *s = &heads[gate_shutter - 1]; int ok = 0;
    if (!p_fopen("a:\\SHUTTER.SND")) { ok = !p_fseek(s->at) && p_fread(pcm, s->bytes) == (int)s->bytes; p_fclose(); }
    if (!ok) return "Could not read SHUTTER.SND";
    for (int i = 0; i < OURS; i++) {                 /* no piece is longer than the longest of the camera's own in its place */
        int k = piece_of(i), first = i / 3 * 3; u32 most = 0, n = s->piece[k][1];
        for (int j = first; j < first + 3; j++) if (own[j].bytes > most) most = own[j].bytes;
        put(&table[FIRST + i], (u32)pcm + s->piece[k][0], n < most ? n : most);
    }
    p_osd_clean((const u32 *)&table[FIRST], OURS * 6, 1); playing = (u8)gate_shutter;
    return 0;
}

void g100d_sound_tick(void)
{
    if (!gd_card_ok()) return;
    if (!card_read) { read_heads(); return; }
    if (n_heads && !table && scan < HI) { search(0x80000u); return; }
    if (tried != gate_shutter) apply();
}
const char *g100d_sound_choose(void)
{
    if (!card_read) read_heads();
    if (gate_shutter > n_heads) { if (!n_heads) { gate_shutter = 0; apply(); return "No SHUTTER.SND on the card"; } gate_shutter = 0; }      /* after the last one comes the camera's own */
    if (gate_shutter) search(HI - LO);
    const char *why = apply(); if (why) { gate_shutter = 0; apply(); }
    return why;
}
const char *g100d_sound_name(void) { return !gate_shutter ? 0 : gate_shutter <= n_heads ? heads[gate_shutter - 1].name : "SHUTTER.SND ?"; }
void g100d_sound_card(void) { card_read = 0; if (!playing) tried = 0; }
void g100d_sound_probe(u32 out[18])
{
    for (int i = 0; i < 18; i++) out[i] = 0;
    if (!search(HI - LO)) return;
    out[0] = (u32)table; out[1] = (u32)ids_of((u32)table); for (int i = 0; i < OURS; i++) out[2 + i] = own[i].bytes;
    int n = 0; for (u32 a = LO; a < HI && n < 4; a += 4u) if (*(const u32 *)a == (u32)table) out[14 + n++] = a;
}
