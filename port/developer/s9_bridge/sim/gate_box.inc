/* Authentic flat retail 35mm film-box fronts rendered in the LEFT selection list (x = 28..71, 44x54 px per row).
 *
 * Every major photographic film stock is modeled faithfully after its real-world retail 35mm cardboard box front:
 *   - Fujichrome Velvia 50: emerald green top + red 36 corner seal + cobalt diagonal + white/gold [VELVIA|50] card
 *   - Fujichrome Velvia 100: emerald green top + red 36 seal + lime/yellow-green diagonal + crisp white/crimson 100
 *   - Fujichrome Provia 100F / 400F: emerald green top + cool sky/cyan blue + silver-white card PROVIA 100F
 *   - Fujichrome Astia 100F: emerald green top + coral-salmon diagonal + white card ASTIA 100F
 *   - Fujicolor Pro 400H / 160C / 800Z: crisp pure white upper + silver divider + pastel mint-teal lower PRO 400H
 *   - Fujicolor Superia 400 / 200 / X-TRA: vivid Fuji green + diagonal red/yellow swoop + bold white ISO
 *   - Fujifilm Neopan Acros 100 / 1600: matte jet-black + Fuji green top accent + silver-white lower slash
 *   - Kodak Portra 400 / 160 / 800: Kodak yellow top + red K-corner + pure white center PORTRA + warm amber/yellow lower
 *   - Kodak Gold 200: full Kodak sunshine yellow + red K-corner + warm orange-red lower wave GOLD 200
 *   - Kodak UltraMax 400: Kodak yellow top + red K-corner + electric Kodak royal blue lower + red 400
 *   - Kodak Ektar 100: Kodak yellow top + matte black framed in gold rules + ruby crimson banner EKTAR 100
 *   - Kodak Kodachrome 64 / 25 / 200: iconic canary yellow upper + bold black KR 64 + vintage crimson & dark brown lower
 *   - Kodak Tri-X 400: Kodak yellow top + stark jet-black lower 2/3 + Kodak yellow TRI-X & white 400
 *   - Kodak T-MAX 100 / 400 / P3200: Kodak yellow top + jet-black & silver geometric diagonal T-MAX
 *   - Kodak Ektachrome E100: Kodak yellow top + jet-black + gold/prism rule E100
 *   - Ilford HP5 Plus / FP4 Plus / Pan F: iconic white upper + red Ilford mark + bold black lower (Delta: black/white)
 *   - CineStill 800T: deep tungsten navy-black + glowing red-orange halation band + bold white 800 + fiery red T
 *   - CineStill 50D: crisp daylight sky-blue + sunlit gold/white band + bold 50D
 *   - Agfa Vista 200 / Ultra 100 / Precisa 100: vibrant Agfa red (or blue) + diagonal orange-yellow Agfa slash
 *   - Polaroid 600: archival white + authentic 5-color Polaroid rainbow stripe + matte black base
 *   - Custom LUTs: user-uploaded 48x64 16-color Bayer retro print (GBOX), or archival collector card with 3 real swatches.
 *
 * Zero extra static RAM and zero runtime integer divisions in the inner pixel loop. */
enum { MBOX_W = 44, MBOX_H = 54, BOX_IMG_W = 48, BOX_IMG_H = 64 };

static __attribute__((always_inline)) inline u32 box_scale(u32 rgb, int k)
{
    int r = ((int)(rgb >> 16 & 255) * k) >> 8, g = ((int)(rgb >> 8 & 255) * k) >> 8, b = ((int)(rgb & 255) * k) >> 8;
    return (u32)(r > 255 ? 255 : r < 0 ? 0 : r) << 16 | (u32)(g > 255 ? 255 : g < 0 ? 0 : g) << 8 | (u32)(b > 255 ? 255 : b < 0 ? 0 : b);
}
static __attribute__((always_inline)) inline u32 box_565(u16 x)
{
    u32 r = (u32)(x >> 11), g = (u32)((x >> 5) & 63), b = (u32)(x & 31);
    return ((r << 3) | (r >> 2)) << 16 | ((g << 2) | (g >> 4)) << 8 | ((b << 3) | (b >> 2));
}
static __attribute__((always_inline)) inline u32 box_over_px(u32 dst_osd, u32 fg, u32 a)
{
    u32 ia = 255u - a;
    u32 r = mul255(fg >> 16 & 255, a) + mul255(dst_osd >> 24 & 255, ia);
    u32 g = mul255(fg >> 8 & 255, a) + mul255(dst_osd >> 16 & 255, ia);
    u32 b = mul255(fg & 255, a) + mul255(dst_osd >> 8 & 255, ia);
    u32 da = a + mul255(dst_osd & 255, ia);
    return (r > 255 ? 255 : r) << 24 | (g > 255 ? 255 : g) << 16 | (b > 255 ? 255 : b) << 8 | (da > 255 ? 255 : da);
}
static __attribute__((always_inline)) inline u32 box_gbox_px(const u8 *gbox, const u32 *gpal, int bx, int by)
{
    int idx = by * BOX_IMG_W + bx;
    u8 b = gbox[36 + (idx >> 1)];
    return gpal[(idx & 1) ? (b >> 4) : (b & 15)];
}
static int s_pfx(const char *s, const char *p) { while (*p) { if (*s++ != *p++) return 0; } return 1; }

static FAST void box_stamp(int x, int y, u32 fg, u32 al)
{
    int w = cov_w, h = cov_h;
    spent += (u32)(w * h);
    if (g_half_y) {
        int py0 = (y < 0 ? 0 : y) >> 1, py1 = (y + h - 1 >= GH ? GH - 1 : y + h - 1) >> 1;
        for (int py = py0; py <= py1; py++) {
            int j0 = (py << 1) - y, j1 = j0 + 1; if (j0 < 0) j0 = 0; if (j1 >= h) j1 = h - 1;
            const u8 *c0 = cov + j0 * w, *c1 = cov + j1 * w; u32 *d = osd + py * GSTRIDE + x;
            for (int i = 0; i < w; i++) { u32 cv = ((u32)c0[i] + (u32)c1[i]) >> 1; if (cv && x + i >= 0 && x + i < GW) d[i] = box_over_px(d[i], fg, mul255(cv, al)); }
        }
        return;
    }
    for (int j = 0; j < h; j++) {
        if (y + j < 0 || y + j >= GH) continue;
        const u8 *c = cov + j * w; u32 *d = osd + (y + j) * GSTRIDE + x;
        for (int i = 0; i < w; i++) if (c[i] && x + i >= 0 && x + i < GW) d[i] = box_over_px(d[i], fg, mul255(c[i], al));
    }
}
static void box_badge_text(const char *s, int px, int least, int face, int cx, int cy, int maxw, u32 fg, u32 al)
{
    if (!s || !s[0]) return;
    px = text_fit(s, px, least, maxw, face);
    int tw = text_w(s, px, face), w = tw + 4, h = px + 4;
    if (w > maxw + 4) w = maxw + 4;
    text_begin(w, h);
    text_add(s, px, face, (w - tw) / 2, face == FACE_LABEL ? px * 82 / 100 + 1 : px * 84 / 100 + 1);
    box_stamp(cx - w / 2, cy - h / 2, fg, al);
}

/* Retail box layout styles:
 *   0  = Fujichrome slide box (emerald top + red 36 corner + color diag + white ribbed card + right ISO badge)
 *   1  = Fujicolor Pro 400H (pure white upper + silver line + pastel mint-teal lower)
 *   2  = Fujicolor Superia (vivid Fuji emerald + diagonal yellow & red swoop + deep green base)
 *   3  = Fujifilm Acros / Neopan (matte black + thin Fuji green top bar + silver metallic lower slash)
 *   4  = Kodak Portra (Kodak yellow top w/ red K-box + crisp white center + warm amber/tone bottom + yellow trim)
 *   5  = Kodak Gold / Kodachrome (classic full Kodak yellow upper w/ red K-box + warm sunset wave / vintage crimson-brown base)
 *   6  = Kodak Pro Dark (Tri-X / Ektar / T-MAX / Ektachrome: Kodak yellow top + matte black lower w/ stock-authentic banner/diag)
 *   7  = Kodak UltraMax (Kodak yellow top w/ red K-box + electric royal blue lower)
 *   8  = Ilford architectural B&W (crisp white/black Bauhaus split + iconic red Ilford square mark)
 *   9  = CineStill 800T / 50D (moody tungsten navy-black + glowing red-orange halation OR daylight sky-blue + sunlit gold)
 *  10  = Agfa classic (bold red/blue body + iconic orange-yellow diagonal Agfa slash)
 *  11  = Polaroid 600 (archival white + authentic 5-color rainbow stripe + matte black base)
 *  12  = Cinema Vision3 / Eterna (matte cinema black + colored cinema band + gold/silver trim)
 *  13  = Custom LUT collector card (series color header + archival card + 3 measured swatches)
 *  14  = LUMIX digital / STD camera style badge (anodized graphite + crimson/lime indicator) */
typedef struct {
    u32 c0, c1, c2, c3, ink_top, ink_big;
    int style, sub_mode;
    u32 sw[3]; int has_sw;
    const char *line1, *line2;
} mbox_look;

static void mbox_describe(int id, mbox_look *L)
{
    static const u32 LUT_FLD[8] = { 0x1D5B45, 0x8A2A27, 0x2B2D31, 0x2C4A69, 0xAF7427, 0x573F60, 0x28686E, 0x67553F };
    L->c0 = 0x222428; L->c1 = 0x35383E; L->c2 = 0xD7FF3E; L->c3 = 0xF5F3EC;
    L->ink_top = 0xF5F5F0; L->ink_big = 0x1A1B19; L->sub_mode = 0; L->has_sw = 0;
    L->line1 = ""; L->line2 = "36";
    if (!id) {
        L->style = 14; L->c0 = 0x1F2125; L->c1 = 0x2F3238; L->c2 = 0xD7FF3E; L->ink_top = 0x9CA098; L->ink_big = 0xF4F5F0;
        L->line1 = "LUMIX"; L->line2 = "STD"; return;
    }
    if (id >= CAN_LUT) {
        int lut = id - CAN_LUT, g = lut_group[lut]; u16 t[4]; u32 c = tone_of(lut, t), bw = c && !(c >> 5 & 3);
        int is_card = g == LUT_GROUP_CARD;
        g = g >= N_LUT_GROUPS ? g - N_LUT_GROUPS : g + 3;
        L->style = 13; L->c0 = is_card ? 0x165E66 : bw ? 0x1E1F23 : LUT_FLD[g & 7]; L->c1 = bw ? 0x383A40 : box_scale(L->c0, 175);
        L->c2 = bw ? 0xD8D9D4 : LIME; L->c3 = 0xF2EFE6; L->ink_top = 0xF5F5F0; L->ink_big = 0x1B1C1A;
        if (c) { L->has_sw = 1; for (int i = 0; i < 3; i++) L->sw[i] = box_565(t[i]); }
        L->line1 = is_card ? "SD" : "GATE"; L->line2 = is_card ? "CUBE" : "LUT"; return;
    }
    const filmspec *sp = can_spec(id);
    const char *st = sp->stock;
    L->line2 = sp->num[0] ? sp->num : "36";

    /* ======== FUJIFILM real retail boxes ======== */
    if (s_eq(sp->brand, "FUJIFILM")) {
        if (s_pfx(st, "Velvia 50")) {
            /* User photo #1: emerald green top + red 36 seal + cobalt blue + cream card + metallic tan-gold 50 */
            L->style = 0; L->c0 = 0x148F4B; L->c1 = 0x1A6CC4; L->c2 = 0xC6A264; L->c3 = 0xF4F2EA;
            L->ink_top = 0x1E201D; L->ink_big = 0x181918; L->line1 = "Velvia"; L->line2 = "50"; return;
        }
        if (s_pfx(st, "Velvia 100")) {
            /* Real Velvia 100 box: Fuji green top + red 36 seal + vibrant lime-green/yellow diagonal + white card + crimson/blue 100 */
            L->style = 0; L->c0 = 0x148F4B; L->c1 = 0x56A832; L->c2 = 0x1E6AC2; L->c3 = 0xF5F5EE;
            L->ink_top = 0x183018; L->ink_big = 0xF8FAF8; L->line1 = "Velvia"; L->line2 = "100"; return;
        }
        if (s_pfx(st, "Provia")) {
            /* Real Provia 100F/400F box: Fuji green top + cool sky/cyan blue + silver-white card + blue/silver badge */
            L->style = 0; L->c0 = 0x148F4B; L->c1 = 0x2682C8; L->c2 = 0xB8C6D4; L->c3 = 0xF2F5F8;
            L->ink_top = 0x182838; L->ink_big = 0x162434; L->line1 = "PROVIA"; return;
        }
        if (s_pfx(st, "Astia")) {
            /* Real Astia 100F box: Fuji green top + warm coral-salmon pink + cream card */
            L->style = 0; L->c0 = 0x148F4B; L->c1 = 0xDE7D68; L->c2 = 0xE2AE68; L->c3 = 0xF7F2EA;
            L->ink_top = 0x2C1E1A; L->ink_big = 0x241A16; L->line1 = "ASTIA"; return;
        }
        if (s_pfx(st, "Pro 400H") || s_pfx(st, "Pro 160") || s_pfx(st, "Pro 800")) {
            /* Real Fujicolor Pro 400H box: crisp white upper + silver divider + pastel mint-teal lower */
            L->style = 1; L->c0 = 0xF5F5F0; L->c1 = 0x26967A; L->c2 = 0xB6BEBC; L->c3 = 0x148A5A;
            L->ink_top = 0x1B362E; L->ink_big = 0xF8FAF8; L->line1 = "PRO";
            L->line2 = s_pfx(st, "Pro 400H") ? "400H" : s_pfx(st, "Pro 160") ? "160C" : "800Z"; return;
        }
        if (s_pfx(st, "Acros") || s_pfx(st, "Neopan")) {
            /* Real Fujifilm Neopan Acros 100 box: matte black + Fuji emerald bar + silver-white lower slash */
            L->style = 3; L->c0 = 0x151619; L->c1 = 0xD8DADE; L->c2 = 0x148F4B; L->c3 = 0xF2F3F0;
            L->ink_top = 0xC8CCC8; L->ink_big = 0xF8FAF8; L->line1 = s_pfx(st, "Acros") ? "ACROS" : "NEOPAN"; return;
        }
        if (s_pfx(st, "Classic Neg")) {
            /* Homage to classic vintage Fujicolor Superia box (emerald + red banner + cream) */
            L->style = 2; L->c0 = 0x147A44; L->c1 = 0xC62830; L->c2 = 0xEED8A0; L->c3 = 0x0F5230;
            L->ink_top = 0xF8F8F2; L->ink_big = 0xF8F8F2; L->line1 = "FUJI"; L->line2 = "NC"; return;
        }
        if (s_pfx(st, "Classic Chrome")) {
            L->style = 1; L->c0 = 0xEFECE2; L->c1 = 0x264844; L->c2 = 0xC8A258; L->c3 = 0x147A44;
            L->ink_top = 0x203430; L->ink_big = 0xF4E8C8; L->line1 = "CHROME"; L->line2 = "CC"; return;
        }
        if (s_pfx(st, "Reala")) {
            L->style = 0; L->c0 = 0x148F4B; L->c1 = 0x1C56A4; L->c2 = 0x169252; L->c3 = 0xF3F4F0;
            L->ink_top = 0x182840; L->ink_big = 0xF6F8F4; L->line1 = "REALA"; return;
        }
        if (s_pfx(st, "Eterna")) {
            L->style = 12; L->c0 = 0x171B1A; L->c1 = 0x1A8458; L->c2 = 0xC8D0C8;
            L->ink_top = 0xD8E4DC; L->ink_big = 0xF4F8F4; L->line1 = "ETERNA"; return;
        }
        /* Real Fujicolor Superia X-TRA 400 / 200 / 100 / 800 / 1600: bright Fuji green + red & yellow swoop */
        L->style = 2; L->c0 = 0x15944A; L->c1 = 0xD8282C; L->c2 = 0xF2C224; L->c3 = 0x0E5E32;
        L->ink_top = 0xF6F8F4; L->ink_big = 0xFFFFFF; L->line1 = "SUPERIA"; return;
    }

    /* ======== KODAK real retail boxes ======== */
    if (s_eq(sp->brand, "KODAK")) {
        if (s_pfx(st, "Portra")) {
            /* Real Kodak Professional Portra: Kodak yellow top w/ red K-box + crisp white center + warm amber/tone lower */
            L->style = 4; L->c0 = 0xF3BC24; L->c3 = 0xF7F6F0; L->c2 = 0xD42424;
            L->c1 = s_pfx(st, "Portra 160") ? 0x98A89A : s_pfx(st, "Portra 800") ? 0xD89220 : 0xE68028;
            L->ink_top = 0x242220; L->ink_big = 0x1A1918; L->line1 = "PORTRA"; return;
        }
        if (s_pfx(st, "Gold")) {
            /* Real Kodak Gold 200: full Kodak sunshine yellow + red K-corner + warm orange-red lower wave */
            L->style = 5; L->sub_mode = 0; L->c0 = 0xF7BC14; L->c1 = 0xE4581C; L->c2 = 0xCF2226; L->c3 = 0xF7BC14;
            L->ink_top = 0xC81E24; L->ink_big = 0x181716; L->line1 = "GOLD"; return;
        }
        if (s_pfx(st, "Kodachrome")) {
            /* Real vintage Kodachrome 64/25/200: classic canary yellow upper + bold black + deep crimson & chocolate-brown base */
            L->style = 5; L->sub_mode = 1; L->c0 = 0xF6BC16; L->c1 = 0xC82026; L->c2 = 0x2C1E18; L->c3 = 0xF6BC16;
            L->ink_top = 0x1A1816; L->ink_big = 0x1A1816; L->line1 = "KR";
            if (s_pfx(st, "Kodachrome 25")) L->line1 = "KM"; else if (s_pfx(st, "Kodachrome 200")) L->line1 = "KL";
            return;
        }
        if (s_pfx(st, "UltraMax")) {
            /* Real Kodak UltraMax 400: Kodak yellow top + electric royal blue lower + punchy red 400 */
            L->style = 7; L->c0 = 0xF6BC16; L->c1 = 0x164A9E; L->c2 = 0xD82428; L->c3 = 0xF6BC16;
            L->ink_top = 0xF8F8F2; L->ink_big = 0xF6BC16; L->line1 = "MAX"; return;
        }
        if (s_pfx(st, "Ektar")) {
            /* Real Kodak Ektar 100: Kodak yellow top + black framed in metallic gold + ruby crimson banner EKTAR 100 */
            L->style = 6; L->sub_mode = 1; L->c0 = 0xF4B81C; L->c1 = 0x151517; L->c2 = 0xC81E28; L->c3 = 0xE6B232;
            L->ink_top = 0xFFF4D4; L->ink_big = 0xFFFFFF; L->line1 = "EKTAR"; return;
        }
        if (s_pfx(st, "Tri-X")) {
            /* Real Kodak Tri-X 400: Kodak yellow top + stark jet-black lower 2/3 + yellow TRI-X & bold white 400 */
            L->style = 6; L->sub_mode = 0; L->c0 = 0xF4B81C; L->c1 = 0x141517; L->c2 = 0xF4B81C; L->c3 = 0xB8BAB6;
            L->ink_top = 0xF4B81C; L->ink_big = 0xF6F6F2; L->line1 = "TRI-X"; return;
        }
        if (s_pfx(st, "T-MAX")) {
            /* Real Kodak T-MAX: Kodak yellow top + black/silver geometric diagonal */
            L->style = 6; L->sub_mode = 2; L->c0 = 0xF4B81C; L->c1 = 0x16171A;
            L->c2 = s_pfx(st, "T-MAX 400") ? 0xD02428 : s_pfx(st, "T-MAX P3200") ? 0x2682C4 : 0xB8BEC2;
            L->c3 = 0x7A7E84; L->ink_top = 0xF4F4F0; L->ink_big = 0xF4B81C; L->line1 = "T-MAX"; return;
        }
        if (s_pfx(st, "Ektachrome")) {
            /* Real Kodak Ektachrome E100: Kodak yellow top + matte black + gold/red prism stripe */
            L->style = 6; L->sub_mode = 3; L->c0 = 0xF4B81C; L->c1 = 0x15161A;
            L->c2 = s_pfx(st, "Ektachrome E100VS") ? 0xD8282C : 0xE8B228; L->c3 = 0x2482C8;
            L->ink_top = 0xF6F6F0; L->ink_big = 0xF4C038; L->line1 = "E100"; L->line2 = s_pfx(st, "Ektachrome E100VS") ? "VS" : "GX"; return;
        }
        if (s_pfx(st, "Vision")) {
            L->style = 12; L->c0 = 0x151619; L->c1 = s_pfx(st, "Vision3 500T") ? 0xE67622 : s_pfx(st, "Vision 2383") ? 0xCA2428 : 0xF2B41C;
            L->c2 = 0xF2B41C; L->ink_top = 0xF4F4EE; L->ink_big = 0xFFFFFF; L->line1 = "VISION"; return;
        }
        if (s_pfx(st, "Aerochrome")) {
            L->style = 6; L->sub_mode = 1; L->c0 = 0xF4B81C; L->c1 = 0x4A1424; L->c2 = 0xD82442; L->c3 = 0xF08834;
            L->ink_top = 0xFFE8D8; L->ink_big = 0xFFFFFF; L->line1 = "AERO"; L->line2 = "IR"; return;
        }
        /* Remaining Kodak (Elite Chrome / Elite Color / BW400CN / HIE) */
        L->style = s_pfx(st, "Elite Chrome") || s_pfx(st, "ExtraColor") ? 7 : 5;
        L->c0 = 0xF5B818; L->c1 = L->style == 7 ? 0x1E549E : 0xD42428; L->c2 = 0xD42428; L->c3 = 0xF5B818;
        L->ink_top = L->style == 7 ? 0xF6F6F0 : 0x1A1918; L->ink_big = L->style == 7 ? 0xF5C230 : 0x1A1918;
        L->line1 = s_pfx(st, "BW400") ? "BW" : "ELITE"; return;
    }

    /* ======== ILFORD real retail boxes (stark white/black Bauhaus + red Ilford emblem) ======== */
    if (s_eq(sp->brand, "ILFORD")) {
        int delta = s_pfx(st, "Delta") || s_pfx(st, "XP2");
        L->style = 8; L->sub_mode = delta;
        L->c0 = delta ? 0x16171A : 0xF5F5F1; L->c1 = delta ? 0xF2F2EC : 0x151619;
        L->c2 = s_pfx(st, "XP2") ? 0xDCA228 : 0xD42228;       /* authentic red Ilford square mark */
        L->ink_top = delta ? 0xF4F4EE : 0x161719; L->ink_big = delta ? 0x161719 : 0xF6F6F2;
        L->line1 = s_pfx(st, "HP5") ? "HP5+" : s_pfx(st, "FP4") ? "FP4+" : s_pfx(st, "Delta") ? "DELTA" : s_pfx(st, "Pan F") ? "PAN F" : s_pfx(st, "XP2") ? "XP2" : "HPS";
        return;
    }

    /* ======== CINESTILL real retail boxes (800T tungsten navy-black + glowing red; 50D daylight sky-blue + gold) ======== */
    if (s_eq(sp->brand, "CINESTILL")) {
        int day = s_pfx(st, "50D");
        L->style = 9; L->sub_mode = day;
        L->c0 = day ? 0x1C6AB4 : 0x121828;                    /* 50D daylight blue vs 800T tungsten night navy-black */
        L->c1 = day ? 0x52A8DF : 0xC82424;                    /* 50D sky highlight vs 800T crimson halation glow */
        L->c2 = day ? 0xF4C844 : 0xEB6B24;                    /* 50D sun gold vs 800T tungsten amber */
        L->ink_top = 0xF2F4F8; L->ink_big = 0xFFFFFF;
        L->line1 = "CINE"; L->line2 = day ? "50D" : "800T"; return;
    }

    /* ======== AGFA real retail boxes (bold red/blue + diagonal orange-yellow Agfa slash) ======== */
    if (s_eq(sp->brand, "AGFA")) {
        int blue = s_pfx(st, "Precisa") || s_pfx(st, "APX 100");
        int bw = s_pfx(st, "APX");
        L->style = 10; L->sub_mode = bw;
        L->c0 = bw ? 0xF4F4EE : blue ? 0x1A4C94 : 0xD61E26;
        L->c1 = bw ? 0xD61E26 : 0xF49A1E;
        L->c2 = bw ? 0x1A1B1E : 0xF6D028;
        L->ink_top = bw ? 0x1A1B1E : 0xFFFFFF; L->ink_big = bw ? 0xFFFFFF : 0x1A1816;
        L->line1 = s_pfx(st, "Vista") ? "VISTA" : s_pfx(st, "Ultra") ? "ULTRA" : s_pfx(st, "Precisa") ? "CT" : "APX"; return;
    }

    /* ======== POLAROID real rainbow instant box ======== */
    if (s_eq(sp->brand, "POLAROID")) {
        L->style = 11; L->c0 = 0xF5F3EC; L->c1 = 0x191A1C; L->ink_top = 0x1B1C1E; L->ink_big = 0x18191B;
        L->line1 = "POLA"; L->line2 = "600"; return;
    }

    /* ======== LUMIX Photo Styles ======== */
    if (s_eq(sp->brand, "LUMIX")) {
        int mono = sp->shelf == SH_BW || s_pfx(st, "Mono") || s_pfx(st, "L.Mono");
        L->style = 14; L->c0 = mono ? 0xECECE6 : 0x202226; L->c1 = mono ? 0x1A1B1E : 0x30333A;
        L->c2 = mono ? 0xCC2428 : (s_pfx(st, "V-Log") || s_pfx(st, "V-709") ? 0x1A9660 : s_pfx(st, "Cine") ? 0xE6A420 : 0xCC2428);
        L->ink_top = mono ? 0x3A3B3D : 0xA8ACA8; L->ink_big = mono ? 0xF4F4EE : 0xF5F5F0;
        L->line1 = "LUMIX"; return;
    }

    /* ======== Rollei / Lomography / NOVA LAB ======== */
    if (s_eq(sp->brand, "LOMOGRAPHY")) {
        L->style = 10; L->c0 = s_pfx(st, "Redscale") ? 0xC82C1E : 0x562878; L->c1 = 0xF09C24; L->c2 = 0x1A191B;
        L->ink_top = 0xFFF4E4; L->ink_big = 0x181716; L->line1 = "LOMO"; return;
    }
    L->style = sp->shelf == SH_BW ? 3 : 12;
    L->c0 = 0x18191C; L->c1 = can_ramp(sp->ink[1][0], sp->ink[1][1]) & 0xFFFFFFu; L->c2 = can_ramp(sp->ink[2][0], sp->ink[2][1]) & 0xFFFFFFu;
    L->ink_top = 0xECECE6; L->ink_big = 0xF6F6F0; L->line1 = s_eq(sp->brand, "ROLLEI") ? "ROLLEI" : "NOVA";
}

static FAST u32 mbox_px(const mbox_look *L, int u, int v)
{
    switch (L->style) {
    case 0: { /* Authentic Fujichrome Velvia/Provia/Astia diagonal box (User Photo #1!) */
        if (u >= MBOX_W - 11 && u < MBOX_W - 2 && v >= 3 && v < 9) return 0xCC2424;  /* red 日本製/36 corner seal */
        int diag = v + ((u * 8192) >> 16);                                           /* upward-slanting Fuji chevron */
        int split = s_len(L->line2) >= 3 ? MBOX_W - 18 : MBOX_W - 14;
        if (diag < 16) return L->c0;                                                 /* Fuji emerald green top */
        if (diag >= 21 && diag < 40) {
            if (u >= split && u < MBOX_W - 2) return L->c2;                          /* gold/blue ISO right block */
            if (u >= 2 && u < split) return (v & 1) ? L->c3 : box_scale(L->c3, 244); /* subtle horizontal ribbed white card */
        }
        if (diag >= 40 && diag < 42 && u >= 2 && u < MBOX_W - 2) return box_scale(L->c2, 200);
        if (v >= MBOX_H - 5) return L->c0;
        return L->c1;
    }
    case 1: { /* Fujicolor Pro 400H: crisp white upper + Fuji green mark + silver divider + pastel mint-teal lower */
        if (u >= 3 && u < 11 && v >= 3 && v < 6) return L->c3;                       /* Fuji green top corner mark */
        if (v < 28) return L->c0;
        if (v < 31) return L->c2;                                                    /* silver metallic rule */
        return L->c1;
    }
    case 2: { /* Fujicolor Superia: vivid Fuji green + dynamic yellow/red diagonal swoop + deep green base */
        int d = v - ((u * 13107) >> 16);                                             /* diagonal swoop across mid-lower */
        if (v < 14) return L->c0;
        if (d >= 16 && d < 21) return L->c2;                                         /* bright yellow accent swoop */
        if (d >= 21 && d < 32) return L->c1;                                         /* bold Superia red sash */
        if (v >= 38) return L->c3;
        return L->c0;
    }
    case 3: { /* Fujifilm Acros / Rollei B&W: matte black + Fuji green/color top accent + metallic silver slash */
        if (v < 4 && u < 16) return L->c2;
        int d = v + ((u * 11468) >> 16);
        if (d >= 42 && d < 56) return L->c1;                                         /* silver-white lower slash */
        return L->c0;
    }
    case 4: { /* Kodak Portra: Kodak yellow top w/ red K-box + pure white center + warm amber lower + yellow trim */
        if (v < 14) {
            if (u >= 2 && u < 10 && v >= 2 && v < 10) return L->c2;                  /* iconic Kodak red K-corner */
            return L->c0;
        }
        if (v < 37) return L->c3;                                                    /* clean pure white PORTRA field */
        if (v < 49) return L->c1;                                                    /* warm amber/portrait tone band */
        return L->c0;                                                                /* Kodak yellow bottom edge */
    }
    case 5: { /* Kodak Gold 200 / Kodachrome 64: iconic Kodak yellow upper w/ red K-box + wave or vintage crimson/brown base */
        if (u >= 2 && u < 10 && v >= 2 && v < 10) return 0xD22026;                   /* Kodak red K-box */
        if (L->sub_mode == 1) { /* Kodachrome vintage trade dress: yellow + bold crimson + dark chocolate-black */
            if (v < 36) return L->c0;
            if (v < 46) return L->c1;
            return L->c2;
        }
        /* Kodak Gold 200: full yellow + sweeping warm orange-red sunset wave */
        int wave = v + ((u * 8192) >> 16);
        if (wave >= 44) return L->c2;
        if (wave >= 39) return L->c1;
        return L->c0;
    }
    case 6: { /* Kodak Professional Dark (Tri-X / Ektar / T-MAX / Ektachrome): Kodak yellow top + black lower */
        if (v < 14) {
            if (u >= 2 && u < 10 && v >= 2 && v < 10) return 0xD22026;
            return L->c0;
        }
        if (L->sub_mode == 1) { /* Ektar 100: gold framing lines + ruby crimson center banner */
            if (v == 16 || v == 49) return L->c3;
            if (v >= 19 && v < 46) return L->c2;
            return L->c1;
        }
        if (L->sub_mode == 2) { /* T-MAX: silver geometric diagonal triangle + color accent rule */
            if (v >= 14 && v < 17) return L->c2;
            if (v + u > 66) return L->c3;
            return L->c1;
        }
        if (L->sub_mode == 3) { /* Ektachrome: sleek jet black + gold & prism accent lines */
            if (v >= 42 && v < 45) return L->c2;
            if (v >= 45 && v < 47) return L->c3;
            return L->c1;
        }
        /* Tri-X 400: Kodak yellow top + jet black body + subtle silver bottom bar */
        if (v >= 49) return L->c3;
        return L->c1;
    }
    case 7: { /* Kodak UltraMax / Elite Chrome: Kodak yellow top w/ red K-box + electric royal blue lower */
        if (v < 18) {
            if (u >= 2 && u < 10 && v >= 2 && v < 10) return L->c2;
            return L->c0;
        }
        if (v < 21) return L->c2;                                                    /* punchy red separator */
        return L->c1;
    }
    case 8: { /* Ilford architectural white/black Bauhaus split + authentic red Ilford square mark */
        if (u >= MBOX_W - 9 && u < MBOX_W - 3 && v >= 3 && v < 9) return L->c2;      /* Ilford red brand mark */
        if (v < 28) return L->c0;
        return L->c1;
    }
    case 9: { /* CineStill 800T (tungsten navy-black + red-orange halation glow) & 50D (daylight sky-blue + sunlit gold) */
        if (v >= 36 && v < 42) return L->c2;                                         /* warm tungsten / sunlit glow band */
        if (v >= 42) return L->c1;                                                   /* halation red / sky-blue base */
        if (v >= 13 && v < 15) return L->c1;                                         /* signature thin red/cyan top rule */
        return L->c0;
    }
    case 10: { /* Agfa / Lomo classic bold diagonal slash */
        if (L->sub_mode == 1) { /* APX monochrome: crisp white + Agfa red center band */
            if (v >= 22 && v < 42) return L->c1;
            return L->c0;
        }
        int d = v - ((u * 16384) >> 16);
        if (d >= 16 && d < 32) return L->c1;                                         /* iconic Agfa orange-yellow slash */
        if (d >= 32 && d < 36) return L->c2;
        return L->c0;
    }
    case 11: { /* Polaroid 600: crisp archival white + authentic 5-color rainbow stripe + matte black base */
        static const u32 RBOW[5] = { 0xD82C28, 0xEC7822, 0xF2C024, 0x269A4C, 0x1E78C4 };
        if (v < 28) return L->c0;
        if (v < 38) return RBOW[(v - 28) >> 1];
        return L->c1;
    }
    case 12: { /* Cinema Vision3 / Eterna matte black + cinema color band */
        if (v >= 16 && v < 36) return L->c1;
        if (v == 14 || v == 37) return L->c2;
        return L->c0;
    }
    case 13: { /* Custom LUT collector box: series color header + archival card + 3 real measured swatch bars */
        if (v < 12) return L->c0;
        if (v >= MBOX_H - 10 && v < MBOX_H - 4 && u >= 4 && u < MBOX_W - 4 && L->has_sw) {
            return L->sw[u < 16 ? 0 : u < 28 ? 1 : 2];
        }
        if (v >= MBOX_H - 3) return L->c0;
        if (u >= 3 && u < MBOX_W - 3 && v >= 14 && v < MBOX_H - 12) return L->c3;
        return L->c0;
    }
    default: { /* LUMIX digital camera style badge */
        if (v >= 13 && v < 15 && u >= 5 && u < MBOX_W - 5) return L->c2;
        if (v >= 18 && v < 40 && u >= 4 && u < MBOX_W - 4) return L->c1;
        return L->c0;
    }
    }
}

/* Draw one flat authentic retail film-box front in the LEFT selection list (row i, film/LUT id). */
static FAST void draw_mini_box(int i, int id, int on)
{
    int y = LIST_Y + i * ROW_H + 4, x = CAN_X - MBOX_W / 2;
    if (!changed(Z_CANS + i, id < 0 ? 1u + (u32)cfg.theme : ((u32)(id + 2) << 4) | (u32)on | ((u32)cfg.theme << 1))) return;
    if (id < 0) { wipe(x - 1, y - 1, MBOX_W + 2, MBOX_H + 3); return; }

    u32 slen; u8 *scratch = (u8 *)p_scratch(&slen), *gbox = 0; u32 gpal[16];
    if (id >= CAN_LUT && g100d_my_box_load(id - CAN_LUT, scratch)) {
        gbox = scratch;
        for (int k = 0; k < 16; k++) gpal[k] = box_565((u16)(gbox[4 + 2 * k] | (gbox[5 + 2 * k] << 8)));
    }
    mbox_look L;
    if (!gbox) mbox_describe(id, &L);

    u8 bx_tab[MBOX_W];
    if (gbox) {
        for (int u = 0; u < MBOX_W; u++) {
            int bx = (u * BOX_IMG_W) / MBOX_W;
            bx_tab[u] = (u8)(bx >= BOX_IMG_W ? BOX_IMG_W - 1 : bx);
        }
    }
    int dim = on ? 256 : 198;
    spent += (u32)(MBOX_W * MBOX_H) + (gbox ? 3000u : 2200u);

    wipe(x - 1, y - 1, MBOX_W + 2, MBOX_H + 3);
    for (int j = 0; j < MBOX_H; j++) {
        int sy = y + j, by = 0;
        if (g_half_y && (sy & 1)) continue;
        u32 *d = osd + (g_half_y ? (sy >> 1) : sy) * GSTRIDE + x;
        if (gbox) { by = (j * BOX_IMG_H) / MBOX_H; if (by >= BOX_IMG_H) by = BOX_IMG_H - 1; }
        for (int u = 0; u < MBOX_W; u++) {
            u32 c = gbox ? box_gbox_px(gbox, gpal, bx_tab[u], by) : mbox_px(&L, u, j);
            if (!on) c = box_scale(c, dim);
            if (u == 0 || j == 0) c = box_scale(c, on ? 286 : 258);
            else if (u == MBOX_W - 1 || j == MBOX_H - 1) c = box_scale(c, 192);
            d[u] = (c << 8) | 0xFFu;
        }
    }
    for (int sj = 0; sj < 2; sj++) {
        int sy = y + MBOX_H + sj;
        if (g_half_y && (sy & 1)) continue;
        u32 *d = osd + (g_half_y ? (sy >> 1) : sy) * GSTRIDE + x; u32 s = shade[sy], sa = sj ? 55u : 115u;
        for (int u = 1; u < MBOX_W - 1; u++) d[u] = over(0x000000, sa, at_x(x + u, s));
    }

    /* Crisp two-tier authentic retail typography stamped onto procedural boxes (custom GBOX covers carry their own artwork!) */
    if (!gbox) {
        u32 a1 = on ? 242 : 200, a2 = on ? 250 : 210;
        u32 f1 = on ? L.ink_top : box_scale(L.ink_top, 212), f2 = on ? L.ink_big : box_scale(L.ink_big, 212);
        if (L.style == 0) {
            /* Fujichrome diagonal box: stock name on white ribbed card (left) + ISO on gold/blue badge (right) */
            int wide3 = s_len(L.line2) >= 3;
            box_badge_text(L.line1, 8, 7, FACE_TEXT, x + (wide3 ? 13 : 15), y + 30, wide3 ? 22 : 26, f1, a1);
            box_badge_text(L.line2, wide3 ? 9 : 11, 8, ours(L.line2, FACE_LABEL) ? FACE_LABEL : FACE_TEXT, x + MBOX_W - (wide3 ? 10 : 8), y + 30, wide3 ? 16 : 12, f2, a2);
        } else if (L.style == 9 && !L.sub_mode) {
            /* CineStill 800T: crisp CINE header + bold white "800" + fiery red "T" */
            box_badge_text("CINE", 8, 7, FACE_LABEL, x + MBOX_W / 2, y + 8, MBOX_W - 8, 0xDCE4F0, a1);
            box_badge_text("800", 12, 9, FACE_LABEL, x + MBOX_W / 2 - 4, y + 25, 28, 0xFFFFFF, a2);
            box_badge_text("T", 12, 9, FACE_LABEL, x + MBOX_W / 2 + 12, y + 25, 10, on ? 0xEE342C : 0xB82A24, a2);
        } else {
            int y1 = L.style == 1 ? y + 17 : L.style == 4 ? y + 21 : L.style == 5 ? y + 18 : L.style == 6 ? y + 25 : L.style == 7 ? y + 28 : L.style == 8 ? y + 17 : L.style == 9 ? y + 8 : L.style == 11 ? y + 10 : L.style == 13 ? y + 7 : L.style == 14 ? y + 8 : y + 17;
            int y2 = L.style == 1 ? y + 41 : L.style == 4 ? y + 32 : L.style == 5 ? y + 30 : L.style == 6 ? y + 38 : L.style == 7 ? y + 41 : L.style == 8 ? y + 41 : L.style == 9 ? y + 25 : L.style == 11 ? y + 21 : L.style == 13 ? y + 27 : L.style == 14 ? y + 29 : y + 33;
            if (L.line1 && L.line1[0])
                box_badge_text(L.line1, 9, 7, ours(L.line1, FACE_LABEL) ? FACE_LABEL : FACE_TEXT, x + MBOX_W / 2, y1, MBOX_W - 6, f1, a1);
            if (L.line2 && L.line2[0])
                box_badge_text(L.line2, s_len(L.line2) <= 3 ? 13 : 11, 8, ours(L.line2, FACE_LABEL) ? FACE_LABEL : FACE_TEXT, x + MBOX_W / 2, y2, MBOX_W - 6, f2, a2);
        }
    }
    if (g_half_y) p_osd_clean(osd + ((y - 1) >> 1) * GSTRIDE + (x - 1), MBOX_W + 2, (MBOX_H + 5) >> 1);
    else p_osd_clean(osd + (y - 1) * GSTRIDE + (x - 1), MBOX_W + 2, MBOX_H + 3);
}
