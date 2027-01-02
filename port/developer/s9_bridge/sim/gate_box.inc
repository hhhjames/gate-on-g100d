/* The film boxes: the front of every film as its maker prints it, and the covers of the user's own LUTs from MYLUTS.BIN.
 * A front is drawn from a few rectangles and words in a measure of 44 x 54 and comes out in any size: 84 x 112 for the
 * chosen film, 33 x 44 in the list, 48 x 64 for the one box that stays in the corner of the live view.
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
 *   - Custom LUTs: user-uploaded 48x64 16-color Bayer retro print (GBOX), or archival collector card with 3 real swatches. */
enum { MBOX_W = 44, MBOX_H = 54 };                   /* the measure the fronts are drawn in */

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
static int s_pfx(const char *s, const char *p) { while (*p) { if (*s++ != *p++) return 0; } return 1; }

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
        L->c2 = bw ? 0xD8D9D4 : 0xD7FF3E; L->c3 = 0xF2EFE6; L->ink_top = 0xF5F5F0; L->ink_big = 0x1B1C1A;
        if (c) { L->has_sw = 1; for (int i = 0; i < 3; i++) L->sw[i] = box_565(t[i]); }
        L->line1 = is_card ? "SD" : "GATE"; L->line2 = is_card ? "CUBE" : "LUT";
        const char *s = lut_name[lut]; int kin = series_lut(lut); if (kin < 0) return;      /* four films that are a LUT of NOVALUTS.BIN */
        L->has_sw = 0; L->c0 = 0xF5F3EC; L->ink_top = L->ink_big = 0x1B1C1E;
        if (s[0] == 'P') { L->style = 11; L->c1 = 0x191A1C; L->line1 = "POLA"; L->line2 = "669"; return; }
        L->style = 1; L->c1 = kin == S_INSTANT ? 0xE2762C : 0x5C4038; L->c2 = kin == S_INSTANT ? 0x2A7FB8 : 0xD9AE8C; L->c3 = 0x148A5A; L->ink_big = 0xFBF7EF;
        L->line1 = kin == S_INSTANT ? "FP-100" : "PRO NEG"; L->line2 = kin == S_INSTANT ? "C" : s[s_len(s) - 1] == 'i' ? "HI" : "STD"; return;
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

/* ---- a box front in any size ---- */
enum { BOX_S_W = 33, BOX_S_H = 44, BOX_L_W = 84, BOX_L_H = 112, BOX_R_W = 48, BOX_R_H = 64, SMALLS = 16, LARGES = 3 };
/* the cover from the card, in colour k at u,v of its own pixels (1/16) */
INLINE u32 cover_at(const u8 *pix, const u32 *pal, int w, int u, int v) { int i = v * w + u; u8 b = pix[i >> 1]; return pal[i & 1 ? b >> 4 : b & 15]; }
static FAST void cover_paint(const u8 *rec, int w, int h)      /* smaller: nine samples a pixel; larger: soft between two */
{
    int sw = rec[0], sh = rec[1]; u32 pal[16]; const u8 *pix = rec + 36;
    for (int k = 0; k < 16; k++) pal[k] = solid(box_565((u16)(rec[4 + 2 * k] | rec[5 + 2 * k] << 8)));
    spent += (u32)(w * h) * 110u;
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
        u32 *d = band + j * w + i;
        if (w == sw) { *d = cover_at(pix, pal, sw, i, j); continue; }
        if (w < sw) {
            u32 a = 0, b = 0;
            for (int q = 0; q < 3; q++) for (int p = 0; p < 3; p++) { u32 c = cover_at(pix, pal, sw, (6 * i + 2 * p + 1) * sw / (6 * w), (6 * j + 2 * q + 1) * sh / (6 * h)); a += c >> 8 & 0xff00ffu; b += c >> 16 & 255u; }
            *d = ((a >> 16) * 57 >> 9) << 24 | (b * 57 >> 9) << 16 | ((a & 0xffff) * 57 >> 9) << 8 | 255u; continue;
        }
        int u = (2 * i + 1) * sw * 128 / w - 128, v = (2 * j + 1) * sh * 128 / h - 128; if (u < 0) u = 0;
        if (v < 0) v = 0;
        int u0 = u >> 8, v0 = v >> 8, u1 = u0 + 1 < sw ? u0 + 1 : u0, v1 = v0 + 1 < sh ? v0 + 1 : v0;
        *d = blend(blend(cover_at(pix, pal, sw, u0, v0), cover_at(pix, pal, sw, u1, v0), u & 255), blend(cover_at(pix, pal, sw, u0, v1), cover_at(pix, pal, sw, u1, v1), u & 255), v & 255) | 255u;
    }
}
static void box_word(const char *s, int px, int cx, int cy, int room, int w, int h, u32 rgb)      /* all of it in the 44 x 54 of the picture */
{
    int face = ours(s, FACE_LABEL) ? FACE_LABEL : FACE_TEXT, p = (px * w + 22) / MBOX_W; if (!s[0]) return;
    while (p > 6 && text_w(s, p, face, 0) > room * w / MBOX_W) p--;
    int x = cx * w / MBOX_W - text_w(s, p, face, 0) / 2, y = cy * h / MBOX_H + p * (face == FACE_LABEL ? 36 : 35) / 100;
    if (plane(0, 0, w, h)) { text_add(s, p, face, x, y, 0); stamp(rgb, 248, BARE, 0); }
}
static FAST void front_paint(int id, int w, int h)
{
    mbox_look L; mbox_describe(id, &L); spent += (u32)(w * h) * 160u;
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
        u32 a = 0, b = 0;
        for (int q = 0; q < 2; q++) for (int p = 0; p < 2; p++) { u32 c = mbox_px(&L, (4 * i + 2 * p + 1) * MBOX_W / (4 * w), (4 * j + 2 * q + 1) * MBOX_H / (4 * h)); a += c & 0xff00ffu; b += c >> 8 & 255u; }
        band[j * w + i] = ((a >> 2) & 0xff00ffu) << 8 | (b >> 2) << 16 | 255u;
    }
    if (L.style == 0) {
        int three = s_len(L.line2) >= 3;
        box_word(L.line1, 8, three ? 14 : 16, 28, three ? 23 : 26, w, h, L.ink_top); box_word(L.line2, three ? 9 : 11, MBOX_W - (three ? 10 : 8), 24, three ? 15 : 12, w, h, L.ink_big);
    } else if (L.style == 9 && !L.sub_mode) {
        box_word("CINE", 8, MBOX_W / 2, 8, MBOX_W - 8, w, h, 0xDCE4F0); box_word("800", 12, MBOX_W / 2 - 4, 25, 28, w, h, 0xFFFFFF); box_word("T", 12, MBOX_W / 2 + 12, 25, 10, w, h, 0xEE342C);
    } else {
        static const u8 Y1[15] = { 17, 17, 17, 17, 21, 18, 25, 28, 17, 8, 17, 10, 8, 7, 8 }, Y2[15] = { 33, 41, 33, 33, 31, 29, 36, 41, 41, 25, 33, 21, 26, 27, 29 };
        box_word(L.line1, 9, MBOX_W / 2, Y1[L.style], MBOX_W - 6, w, h, L.ink_top); box_word(L.line2, s_len(L.line2) <= 3 ? 13 : 11, MBOX_W / 2, Y2[L.style], MBOX_W - 6, w, h, L.ink_big);
    }
}
static void box_paint(int id, int w, int h)          /* into the band buffer, w pixels a row */
{
    band_set(); tx0 = ty0 = 0; tx1 = w; ty1 = h; band_w = w; int lut = id - CAN_LUT;
    if (id >= CAN_LUT && ((w > BOX_R_W && g100d_my_big_load(lut, cov)) || g100d_my_box_load(lut, cov))) cover_paint(cov, w, h); else front_paint(id, w, h);
}

/* ---- the boxes of the list, in the work memory while the films are shown ---- */
typedef struct { short id; u16 seen; } box_slot;     /* id: -1 empty */
static box_slot slot_s[SMALLS], slot_l[LARGES]; static u16 round_no;
static short need_id[12]; static u8 need_big[12]; static int n_need;
static u16 *slot_pix(int big, int i) { u16 *p = (u16 *)gate_pool(); return big ? p + i * BOX_L_W * BOX_L_H : p + LARGES * BOX_L_W * BOX_L_H + i * BOX_S_W * BOX_S_H; }
_Static_assert(2 * (LARGES * BOX_L_W * BOX_L_H + SMALLS * BOX_S_W * BOX_S_H) <= GATE_ARENA, "boxes");
static void boxes_drop(void) { for (int i = 0; i < SMALLS; i++) slot_s[i].id = -1; for (int i = 0; i < LARGES; i++) slot_l[i].id = -1; }
static int box_find(int big, int id)                 /* where it is, -1: not yet, and it will be brought */
{
    box_slot *s = big ? slot_l : slot_s; int n = big ? LARGES : SMALLS;
    for (int i = 0; i < n; i++) if (s[i].id == id) { s[i].seen = round_no; return i; }
    for (int i = 0; i < n_need; i++) if (need_id[i] == id && need_big[i] == big) return -1;
    if (n_need < N(need_id)) { need_id[n_need] = (short)id; need_big[n_need++] = (u8)big; }
    return -1;
}
static FAST void put_565(u16 *d, int n) { for (const u32 *q = band; n > 0; n--, q++) *d++ = (u16)((*q >> 27) << 11 | (*q >> 18 & 63) << 5 | (*q >> 11 & 31)); }
static FAST int boxes_bring(void)                    /* one large or two small ones a round; 1: there are more */
{
    int k = 0;
    for (int cost = 0; k < n_need && cost < 2; k++) {
        int big = need_big[k], n = big ? LARGES : SMALLS, at = 0; box_slot *s = big ? slot_l : slot_s; cost += big ? 2 : 1;
        for (int i = 1; i < n; i++) if (s[at].id >= 0 && (s[i].id < 0 || (u16)(round_no - s[i].seen) > (u16)(round_no - s[at].seen))) at = i;
        box_paint(need_id[k], big ? BOX_L_W : BOX_S_W, big ? BOX_L_H : BOX_S_H);
        put_565(slot_pix(big, at), big ? BOX_L_W * BOX_L_H : BOX_S_W * BOX_S_H);
        s[at].id = need_id[k]; s[at].seen = round_no;
    }
    int left = k < n_need; n_need = 0; return left;
}
static FAST void paste_box(const u16 *s, int sw, int sh, int x, int y, int w, int h, u32 al)      /* x .. h: 1/16 px */
{
    int x0 = (x + 8) >> 4, x1 = (x + w + 8) >> 4, y0 = (y + 8) >> 4, y1 = (y + h + 8) >> 4, W = x1 - x0, H = y1 - y0; if (W < 2 || H < 2) return;
    int cx0 = x0 < tx0 ? tx0 : x0, cx1 = x1 > tx1 ? tx1 : x1, cy0 = y0 < ty0 ? ty0 : y0, cy1 = y1 > ty1 ? ty1 : y1; u32 k = al + (al >> 7); if (cx0 >= cx1 || cy0 >= cy1) return;
    int same = W == sw && H == sh, fx = (sw << 16) / W, fy = (sh << 16) / H; spent += (u32)((cx1 - cx0) * (cy1 - cy0)) * (same ? 16u : 60u);
    for (int j = cy0; j < cy1; j++) {
        u32 *d = band_row(j); int v = (2 * (j - y0) + 1) * (fy >> 1) - 32768; if (v < 0) v = 0;
        const u16 *a = s + (v >> 16) * sw, *b = (v >> 16) + 1 < sh ? a + sw : a; int fv = v >> 8 & 255;
        for (int i = cx0; i < cx1; i++) {
            u32 c;
            if (same) c = solid(box_565(s[(j - y0) * sw + i - x0]));
            else { int u = (2 * (i - x0) + 1) * (fx >> 1) - 32768; if (u < 0) u = 0; int u0 = u >> 16, u1 = u0 + 1 < sw ? u0 + 1 : u0, fu = u >> 8 & 255; c = solid(blend(blend(box_565(a[u0]), box_565(a[u1]), fu), blend(box_565(b[u0]), box_565(b[u1]), fu), fv)); }
            d[i] = k == 256 ? c : lay(d[i], dim(c, k));
        }
    }
}
static void box_rim(int x0, int y0, int x1, int y1, u32 al)      /* light from above, and the edge below */
{
    u32 up = glass(0xFFFFFF, 41 * al / 255), dn = glass(0, 89 * al / 255); wash(x0, y0, x1, y0 + 1, up); wash(x0, y0 + 1, x0 + 1, y1, up); wash(x0, y1 - 1, x1, y1, dn); wash(x1 - 1, y0, x1, y1 - 1, dn);
}

/* ---- the one box that stays: of the film in the camera, 48 x 64 pixels of the layer, always ready ---- */
static volatile int rest_front, rest_id;             /* rest_id: 0 = no film, nothing stands there */
static u32 rest_key;
static u16 *rest_pix(int i) { return (u16 *)(gate_pool() + GATE_ARENA) + (i & 1) * BOX_R_W * BOX_R_H; }
_Static_assert(GATE_ARENA + 4 * BOX_R_W * BOX_R_H <= GATE_POOL, "the box that stays");
static int rest_make(void)                           /* when another film is in the camera; 1: it had to be made */
{
    int id = now_id(); u32 k = key_of(HASH + (u32)id * 31u, name_of(id)); if (k == rest_key) return 0;
    rest_key = k; if (!id) { rest_id = 0; return 1; }
    box_paint(id, BOX_R_W, BOX_R_H); box_rim(0, 0, BOX_R_W, BOX_R_H, 255);
    put_565(rest_pix(rest_front ^ 1), BOX_R_W * BOX_R_H);
    __asm__ volatile("" ::: "memory"); rest_front ^= 1; rest_id = id; return 1;
}
