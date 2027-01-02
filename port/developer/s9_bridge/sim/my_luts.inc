/* A:\MYLUTS.BIN - the user's own looks, prepared on a PC by tools/make_luts.py.
 *   header  "NMLT", u16 version (1 or 2), u16 LUT count, u16 group count, u16 hi_flag, u32 offset of the 9x9x9 tables
 *   groups  20 bytes each: UTF-8 name, zero-terminated
 *   LUTs    32 bytes each: UTF-8 name[20], u8 group, u8 flags, u16 first 9x9x9 table idx, u32 hi17_off (v2), u32 0
 *   tables  2188 bytes each: 729 x {Y, Cb, Cr} 0..63, one zero
 *   hi17    (v2 optional, after 9x9x9 tables) 14740 bytes each: 17x17x17 x {R, G, B} 0..255, one zero
 * A LUT comes with a table made for the Standard Photo Style and, with MY_VLOG, a second one made for the camera's own
 * V-Log L style. The one that matches the selected Photo Style is used, so no curve is emulated on 8-bit data. The second one
 * of an ordinary LUT (not MY_SOLO) is for when nothing else works on the colours: with a film, a white balance or less than
 * its full strength the picture is made an ordinary one first, and the first table goes on top, see g100d_plain_first(). */
#define MAXMY 128
#define MAXMYGRP 16
#define MY_REC 32
#define MY_TAB 2188
#define MY_HI17_BYTES 14739u
#define MY_HI17_REC   14740u
#define MY_BOX_W      48
#define MY_BOX_H      64
#define MY_BOX_REC    1572u                        /* 4B hdr + 32B RGB565 pal[16] + 1536B 4-bit pix */
#define MY_BIG_W      96
#define MY_BIG_H      128
#define MY_BIG_REC    6180u                        /* the same with 6144B of pixels */
enum { MY_VLOG = 1, MY_SOLO = 2, MY_HI17 = 4 };   /* SOLO: replaces film; HI17: v2 17x17x17 RGB8 still table present */
static const char MY_PATH[] = "a:\\MYLUTS.BIN";
static char my_group[MAXMYGRP][20] FAR;
static struct { u32 hi_off; u16 tab; u8 flags, rsv; } my_lut[MAXMY] FAR;
#ifdef GATE_UI
static u16 my_tone[MAXMY][4] FAR;                 /* three colours and a few words, see tools/lut_tone.py */
static u32 my_box_off[MAXMY] FAR;                 /* absolute offset of optional 1572 B GBOX cover, or 0 */
static u32 my_big_off[MAXMY] FAR;                 /* the same picture in 96 x 128, block GBIG, or 0 */
#endif
static int first_my, n_my, n_my_groups; static u32 my_tab0;
static int my_index(int idx) { return idx >= first_my && idx < first_my + n_my ? idx - first_my : -1; }
#ifdef GATE_UI
/* a block of covers that ends at end: n offsets from its beginning (0 = this LUT has none), the records, its name, length, n, 0.
 * Returns where the next block ends: in front of this one, or the same place if there is none. */
static u32 my_covers(u32 end, int n, const char *name, u32 *off, u32 rec_len)
{
    u8 hd[12], *rec = pack_record;
    if (end <= my_tab0 + 12u || p_fseek(end - 12u) || p_fread(hd, 12) != 12) return end;
    for (int i = 0; i < 4; i++) if (hd[i] != (u8)name[i]) return end;
    u32 blen = (u32)hd[4] | (u32)hd[5] << 8 | (u32)hd[6] << 16 | (u32)hd[7] << 24;
    if ((hd[8] | hd[9] << 8) != n || hd[10] || hd[11] || blen < (u32)(4 * n) || end - 12u < my_tab0 || blen > end - 12u - my_tab0) return end;
    u32 at = end - 12u - blen; if (p_fseek(at) || p_fread(rec, (u32)(4 * n)) != 4 * n) return at;
    for (int i = 0; i < n; i++) {
        u32 o = (u32)rec[4 * i] | (u32)rec[4 * i + 1] << 8 | (u32)rec[4 * i + 2] << 16 | (u32)rec[4 * i + 3] << 24;
        if (o >= (u32)(4 * n) && o <= blen && blen - o >= rec_len) off[i] = at + o;
    }
    return at;
}
#endif
static void luts_scan_my(void)
{
    u8 hd[16], *rec = pack_record; int nt = 0;
    first_my = n_luts; n_my = n_my_groups = 0;
    if (p_fopen(MY_PATH)) return;
    int size = p_fsize();
    if (p_fread(hd, 16) != 16 || hd[0] != 'N' || hd[1] != 'M' || hd[2] != 'L' || hd[3] != 'T' ||
        (hd[4] != 1 && hd[4] != 2) || hd[5]) { p_fclose(); return; }
    int ver = hd[4], n = hd[6] | hd[7] << 8, ng = hd[8] | hd[9] << 8;
    my_tab0 = (u32)hd[12] | (u32)hd[13] << 8 | (u32)hd[14] << 16 | (u32)hd[15] << 24;
    if (size > (int)my_tab0) nt = (size - (int)my_tab0) / MY_TAB;
    if (n < 1 || n > MAXMY || ng < 1 || ng > MAXMYGRP || my_tab0 < 16u + (u32)(ng * 20 + n * MY_REC) ||
        p_fread(rec, (u32)(ng * 20)) != ng * 20) { p_fclose(); return; }
    for (int i = 0; i < ng * 20; i++) my_group[i / 20][i % 20] = i % 20 == 19 ? 0 : (char)rec[i];
    /* Read 32-byte LUT records in safe 16-entry (512 B) chunks so pack_record never overflows, whatever MAXMY is. */
    int done = 0;
    for (int off = 0; off < n && n_luts < MAXLUT && !done; off += 16) {
        int chunk = n - off > 16 ? 16 : n - off;
        if (p_fread(rec, (u32)(chunk * MY_REC)) != chunk * MY_REC) break;
        for (int j = 0; j < chunk && n_luts < MAXLUT; j++) {
            const u8 *r = rec + j * MY_REC;
            int tab = r[22] | r[23] << 8;
            u8 fl = r[21];
            int need_tabs = 1 + ((fl & MY_VLOG) ? 1 : 0);
            if (r[20] >= ng || tab + (fl & MY_VLOG) >= nt || !r[0]) { done = 1; break; }
            u32 hi_off = 0u;
            if (ver >= 2 && (fl & MY_HI17)) {
                hi_off = (u32)r[24] | ((u32)r[25] << 8) | ((u32)r[26] << 16) | ((u32)r[27] << 24);
                if (hi_off < my_tab0 + (u32)(tab + need_tabs) * MY_TAB ||
                    hi_off + (u32)need_tabs * MY_HI17_REC > (u32)size) {
                    hi_off = 0u; fl &= (u8)~MY_HI17;
                }
            } else {
                fl &= (u8)~MY_HI17;
            }
            for (int k = 0; k < 19; k++) lut_name[n_luts][k] = (char)r[k];
            lut_name[n_luts][19] = 0; lut_group[n_luts] = (u8)(N_LUT_GROUPS + r[20]);
            my_lut[n_my].hi_off = hi_off; my_lut[n_my].tab = (u16)tab;
            my_lut[n_my].flags = fl; my_lut[n_my].rsv = 0;
            n_my++; n_luts++;
        }
    }
#ifdef GATE_UI
    for (int i = 0; i < MAXMY; i++) { my_tone[i][3] = 0; my_box_off[i] = my_big_off[i] = 0; }
    u32 tail = (u32)(8 * n + 8), end_pos = (u32)size;
    int ok = (u32)size > my_tab0 + tail && !p_fseek((u32)size - tail) && p_fread(rec, tail) == (int)tail;
    if (ok && rec[8 * n] == 'G' && rec[8 * n + 1] == 'T' && rec[8 * n + 2] == 'O' && rec[8 * n + 3] == 'N' && (rec[8 * n + 4] | rec[8 * n + 5] << 8) == n) {
        for (int i = 0; i < 4 * n; i++) my_tone[i / 4][i % 4] = (u16)(rec[2 * i] | rec[2 * i + 1] << 8);
        end_pos = (u32)size - tail;
    }
    /* the covers of the boxes, in front of GTON: 48 x 64 (GBOX), and in front of that the same in 96 x 128 (GBIG) */
    end_pos = my_covers(end_pos, n, "GBOX", my_box_off, MY_BOX_REC);
    my_covers(end_pos, n, "GBIG", my_big_off, MY_BIG_REC);
#endif
    p_fclose();
    if (n_my) n_my_groups = ng;
}
/* which of its tables a LUT needs for the selected Photo Style */
static int my_variant(int idx)
{
    int m = my_index(idx); if (cube_preview_only || m < 0 || !(my_lut[m].flags & MY_VLOG) || !g100d_native_vlog()) return 0;
    return (my_lut[m].flags & MY_SOLO) || (cfg.look <= 0 && !wb_shift_ab && !wb_shift_gm && ui_lut_strength >= 100);
}
static int my_table(int m, u8 *dst)
{
    u32 t = (u32)(my_lut[m].tab + my_variant(first_my + m));
    if (p_fopen(MY_PATH)) return 0;
    int ok = !p_fseek(my_tab0 + t * MY_TAB) && p_fread(dst, LUT9_BYTES) == LUT9_BYTES;
    p_fclose();
    for (int i = 0; ok && i < LUT9_BYTES; i++) ok = dst[i] < 64;
    return ok;
}
int g100d_my_has_hi17(void)
{
    if (cfg.lut <= 0 || cfg.lut > n_luts) return 0;
    int m = my_index(cfg.lut - 1);
    return m >= 0 && (my_lut[m].flags & MY_HI17) && my_lut[m].hi_off != 0u;
}
int g100d_my_hi17_load(u8 *dst14739)
{
    if (!dst14739 || cfg.lut <= 0 || cfg.lut > n_luts) return 0;
    int m = my_index(cfg.lut - 1);
    if (m < 0 || !(my_lut[m].flags & MY_HI17) || !my_lut[m].hi_off) return 0;
    u32 v = (u32)my_variant(cfg.lut - 1);
    u32 off = my_lut[m].hi_off + v * MY_HI17_REC;
    if (p_fopen(MY_PATH)) return 0;
    int ok = !p_fseek(off) && p_fread(dst14739, MY_HI17_BYTES) == (int)MY_HI17_BYTES;
    p_fclose();
    return ok;
}
int g100d_my_groups(void) { return n_my_groups; }
#ifdef GATE_UI
static int my_cover(u32 off, u8 *dst, u32 len, int w, int h)
{
    if (!dst || !off || p_fopen(MY_PATH)) return 0;
    int ok = !p_fseek(off) && p_fread(dst, len) == (int)len;
    p_fclose();
    return ok && dst[0] == w && dst[1] == h && dst[2] == 1;
}
int g100d_my_box_load(int lut_idx, u8 *dst1572) { int m = my_index(lut_idx); return m >= 0 && my_cover(my_box_off[m], dst1572, MY_BOX_REC, MY_BOX_W, MY_BOX_H); }
int g100d_my_big_load(int lut_idx, u8 *dst6180) { int m = my_index(lut_idx); return m >= 0 && my_cover(my_big_off[m], dst6180, MY_BIG_REC, MY_BIG_W, MY_BIG_H); }
#endif
const char *g100d_lut_group_name(int g)
{
    if (g >= N_LUT_GROUPS) return g - N_LUT_GROUPS < n_my_groups ? my_group[g - N_LUT_GROUPS] : "";
    return g == LUT_GROUP_CARD ? "On the card" : LUT_GROUP[g];
}
/* 1 = needs the native V-Log L style or Standard: the picture is wrong in any other one */
int g100d_lut_is_solo(int idx) { int m = my_index(idx); return feat_lut_base(idx) || (m >= 0 && (my_lut[m].flags & MY_SOLO)); }
static int lut_solo(void) { return cfg.lut > 0 && cfg.lut <= n_luts && g100d_lut_is_solo(cfg.lut - 1); }
