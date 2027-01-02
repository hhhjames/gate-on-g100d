/* The things that can stand on the stage: how each is put there, and how it is drawn. Positions are pixels of the canvas,
 * "1/16" where something may stand between two pixels. */
enum { X_POINTS = 8 };                               /* beside BARE, SEAM, PRESSED: made of points */
#define WHITE 0xFAFAF6u
#define SOFT  0xDEDDD8u
static int is_number(const char *s) { for (const char *p = s; *p;) { unsigned c = next_char(&p); if (!(c >= '0' && c <= '9') && c != '+' && c != 0x2212 && c != '-' && c != '.' && c != ',' && c != ':' && c != '%' && c != '/' && c != ' ') return 0; } return s[0] != 0; }
static int one_face;                                 /* words that stand side by side are all in the same letters */
static int face_for(const char *s) { return !one_face && faces[FACE_HAND].n && ours(s, FACE_HAND) ? FACE_HAND : FACE_TEXT; }
static int say_w(const char *s, int px) { return text_w(s, px, face_for(s), skin->track); }
static int fit(const char *s, int px, int least, int room) { while (px > least && say_w(s, px) > room) px--; return px; }
static int put_text(const char *s, int px, int x, int base, u32 rgb, u32 al, int how, u32 under)      /* returns how wide it is */
{
    if (!s || !s[0]) return 0;
    int w = say_w(s, px); if (al < 4) return w;
    thing *t = put(T_TEXT, x - 7, base - px - 3, x + w + 7, base + px * 3 / 8 + 6);
    if (g_style == BAG_DOT && px >= 38 && (how != SEAM || is_number(s))) how |= X_POINTS;
    t->s = kept(s); t->px = (short)px; t->x = (short)x; t->y = (short)base; t->col = rgb; t->al = (u8)al; t->face = (u8)face_for(s); t->track = skin->track; t->how = (u8)how; t->under = under; return w;
}
static int say_(const char *s, int px, int x, int base, u32 rgb, u32 al) { return put_text(s, px, x, base, rgb, al, SEAM, 0); }      /* bare on the picture */
static int inked(const char *s, int px, int x, int base, u32 rgb, u32 al) { return put_text(s, px, x, base, rgb, al, skin->cut ? PRESSED : BARE, skin->cut); }      /* on the stuff */
static int on_key(const char *s, int px, int x, int base, u32 rgb, u32 al) { return put_text(s, px, x, base, rgb, al, skin->dent ? PRESSED : BARE, skin->dent); }      /* on the key */
static void put_fill(int x0, int y0, int x1, int y1, u32 rgb, u32 al) { if (al) { thing *t = put(T_FILL, x0, y0, x1, y1); t->col = rgb; t->al = (u8)al; t->x = (short)x0; t->y = (short)y0; t->w = (short)x1; t->h = (short)y1; } }
enum { B_SMALL, B_LARGE, B_REST, B_NONE };
static void put_box_(int kind, int slot, int id, int x, int y, int w, int h, u32 al)      /* 1/16 */
{
    if (al < 4 || !w) return;
    thing *t = put(T_BOX, (x >> 4) - 2, (y >> 4) - 1, ((x + w) >> 4) + 3, ((y + h) >> 4) + 5);
    t->x = (short)x; t->y = (short)y; t->w = (short)w; t->h = (short)h; t->al = (u8)al; t->a = kind << 8 | slot; t->b = id;
}
static int charm_w(int h) { const sprite *c = &CHARMS[g_style]; return c->w * h / c->h; }
static void put_charm(int cx, int cy, int h, u32 al, int shade)      /* the handle of the theme, 1/16; shade: a dark one under it */
{
    int w = charm_w(h); if (al < 4) return;
    thing *t = put(T_CHARM, ((cx - w / 2) >> 4) - 2, ((cy - h / 2) >> 4) - 2, ((cx + w / 2) >> 4) + 3, ((cy + h / 2) >> 4) + 5);
    t->x = (short)(cx - w / 2); t->y = (short)(cy - h / 2); t->w = (short)w; t->h = (short)h; t->al = (u8)al; t->a = g_style; t->b = shade;
}
static void put_mark(int x, int foot, int h, int w, u32 rgb, u32 al, int seam)      /* one line of a scale; x, w: 1/16 */
{
    int r = ABS(skin->slant) * h / 20 / 2 + (w >> 4) + 4;
    thing *t = put(T_MARKS, (x >> 4) - r, foot - h - 3, (x >> 4) + r + 1, foot + 4);
    t->x = (short)x; t->y = (short)foot; t->h = (short)h; t->w = (short)w; t->col = rgb; t->al = (u8)al; t->a = seam; t->b = g_style;
}
static void put_line(int x0, int y0, int x1, int y1, int w, u32 rgb, u32 al, int dash)      /* 1/16 */
{
    int m = (w >> 4) + 2; thing *t = put(T_LINE, (MIN(x0, x1) >> 4) - m, (MIN(y0, y1) >> 4) - m, (MAX(x0, x1) >> 4) + m + 1, (MAX(y0, y1) >> 4) + m + 1);
    t->x = (short)x0; t->y = (short)y0; t->w = (short)x1; t->h = (short)y1; t->px = (short)w; t->col = rgb; t->al = (u8)al; t->a = dash;
}

static void show_mark(const thing *t)
{
    int X = t->x, foot = t->y, h = t->h, w = t->w, sl = skin->slant * h * 16 / 20, half = skin->round ? w / 2 : 0;
    if (g_style == BAG_DOT) {
        int x = (X + 8) >> 4; for (int y = 0; y < h; y += 7) { if (t->a) wash(x - 3, foot - 5 - y, x + 3, foot + 1 - y, glass(0, 107 * t->al / 255)); wash(x - 2, foot - 4 - y, x + 2, foot - y, glass(t->col, t->al)); }
        return;
    }
    if (!sl && !half && !(w & 15) && !((X - w / 2) & 15)) {      /* most of them: a plain bar on whole pixels */
        int x0 = (X - w / 2) >> 4, x1 = x0 + (w >> 4); if (t->a) { u32 s = glass(0, 107 * t->al / 255); wash(x0 - 1, foot - h - 1, x1 + 1, foot + 1, s); wash(x0 - 2, foot - h, x0 - 1, foot, dim(s, 128)); wash(x1 + 1, foot - h, x1 + 2, foot, dim(s, 128)); }
        wash(x0, foot - h, x1, foot, glass(t->col, t->al)); return;
    }
    for (int pass = t->a ? 0 : 1; pass < 2; pass++) {
        if (!plane(t->at.x0, t->at.y0, t->at.x1, t->at.y1)) return;
        stroke(X - sl / 2, foot * 16 - half, X + sl / 2, (foot - h) * 16 + half, pass ? w : w + 48, 255); stamp(pass ? t->col : 0, pass ? t->al : 107u * t->al / 255, BARE, 0);
    }
}
static void show_menu_thing(const thing *t);
static FAST void show_thing(const thing *t)
{
    dash_on = dash_off = dash_at = beads = 0;
    switch (t->kind) {
    case T_TEXT:
        if (!plane(t->at.x0, t->at.y0, t->at.x1, t->at.y1)) return;
        text_add(t->s, t->px, t->face, t->x, t->y, t->track);
        if (t->how & X_POINTS) to_points(4); else if (skin->wide && t->face == FACE_TEXT) widen(t->px * skin->wide / 16);
        stamp(t->col, t->al, t->how & 3, t->under); return;
    case T_FILL: wash(t->x, t->y, t->w, t->h, glass(t->col, t->al)); return;
    case T_BOX: {
        int x0 = (t->x + 8) >> 4, y0 = (t->y + 8) >> 4, x1 = (t->x + t->w + 8) >> 4, y1 = (t->y + t->h + 8) >> 4, slot = t->a & 255; if (t->a >> 8 != B_REST) wash(x0 - 1, y0 + 2, x1 + 1, y1 + 3, glass(0, 77 * t->al / 255));
        switch (t->a >> 8) {
        case B_SMALL: paste_box(slot_pix(0, slot), BOX_S_W, BOX_S_H, t->x, t->y, t->w, t->h, t->al); break;
        case B_LARGE: paste_box(slot_pix(1, slot), BOX_L_W, BOX_L_H, t->x, t->y, t->w, t->h, t->al); break;
        case B_REST: {                               /* exactly as it stands in the live view */
            const u16 *s = rest_pix(slot); for (int y = MAX(y0, ty0); y < y0 + BOX_R_H && y < ty1; y++) { u32 *d = band_row(y); for (int x = MAX(x0, tx0); x < x0 + BOX_R_W && x < tx1; x++) d[x] = solid(box_565(s[(y - y0) * BOX_R_W + x - x0])); }
            return; }
        default: wash(x0, y0, x1, y1, glass(0x24262A, t->al)); }
        box_rim(x0, y0, x1, y1, t->al); return; }
    case T_CHARM: if (t->b) paste(&CHARMS[t->a], t->x, t->y + 20, t->w, t->h, 110u * t->al / 255, 1); paste(&CHARMS[t->a], t->x, t->y, t->w, t->h, t->al, 0); return;
    case T_MARKS: show_mark(t); return;
    case T_LINE:
        if (!plane(t->at.x0, t->at.y0, t->at.x1, t->at.y1)) return;
        if (t->a) { dash_on = 80; dash_off = 64; }
        stroke(t->x, t->y, t->w, t->h, t->px, 255); stamp(t->col, t->al, BARE, 0); return;
    }
    show_menu_thing(t);
}

/* ---- the line in the live view: a message, or the name of the film ---- */
void gate_line(u32 *sprite, int w, int h, const char *s, int centre)      /* layer pixels; nothing behind it but the seam of the letters */
{
    const skin_t *was = skin; skin = &SKINS[BAG_LIME]; ground_clear = 1; band_set(); tx0 = ty0 = 0; tx1 = w; ty1 = h; band_w = w; ground();
    int px = 21; while (px > 14 && text_w(s, px, FACE_TEXT, 0) > w - 12) px--;
    int tw = text_w(s, px, FACE_TEXT, 0), x = centre ? (w - tw) / 2 : 6;
    if (plane(0, 0, w, h)) { text_add(s, px, FACE_TEXT, x, h * 23 / 32, 0); stamp(0xF3F4EF, 255, SEAM, 0); }
    for (int i = 0; i < w * h; i++) sprite[i] = band[i];
    skin = was;
}
