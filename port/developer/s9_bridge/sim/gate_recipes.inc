/* 创意拍法, the first row under 拍摄: eight pictures that come from a long exposure. For each of them a picture of what comes out, the
 * steps, what to dial in, and one key that sets what Gate can set: the film, its values, LiveND. The mode, the shutter, the aperture
 * and the ISO are on the dials of the camera; they stand under the picture, and once more in the live view when Gate closes.
 *
 *                      the list                  a recipe
 *   up, down, rear     another one               another one
 *   left, right, front the moment, or what the long exposure makes of it
 *   SET                open it                   set it and close Gate; once more: as it was before
 *   Fn2                back to the rows          back to the list
 *
 * The pictures are in GATESKIN.BIN behind the themes (tools/gate_shots.py packs them). Only one is in the memory, and it is
 * unpacked where it is drawn, a square of 16 x 16 at a time. Without the file the camera stays there instead. */
typedef struct {
    const char *name[2], *what[2], *mode, *time[2], *stop[2], *iso; u8 film; signed char v[4]; u8 nd;      /* v: contrast, lights, darks, colour; nd: LiveND */
    const char *step[2][4];
} recipe;
static const recipe RECIPES[] = {
 { { "夜晚车流", "Light trails" }, { "车灯连成光带，楼和路都不动。", "Headlights become ribbons, the city stands still." }, "M", { "8 秒", "8 s" }, { "F11", "F11" }, "200", 67, { 10, -10, 0, 0 }, 0,
   { { "天刚黑时上天桥，架好三脚架。", "关掉 OIS，手动对焦，对准路灯。", "开 2 秒自拍，按完就松手。", "车少就把快门放到 15 秒。" },
     { "On a bridge just after sunset, camera on a tripod.", "Lens OIS off. Focus by hand on a street lamp.", "Use the 2 s self-timer and let go of the camera.", "Few cars: 15 s." } } },
 { { "流水成丝", "Silky water" }, { "水变成丝，石头还是清楚的。", "The water turns to silk, the rocks stay sharp." }, "S", { "1/4 秒", "1/4 s" }, { "自动", "Auto" }, "200", 69, { 0, 0, 10, 10 }, 0,
   { { "选阴天，或者树下，上三脚架。", "光圈数字在闪，就是太亮：镜头前加减光镜。", "对焦在石头上，开 2 秒自拍。", "1 秒更柔，1/4 秒更清楚。" },
     { "In the shade or under clouds, on a tripod.", "The aperture blinks: too bright. Put an ND filter on.", "Focus on a rock, use the 2 s self-timer.", "1/4 s keeps the shape of the water, 1 s is softer." } } },
 { { "只有一个人不动", "One stands still" }, { "一个人清楚，别的人都在流动。", "One person is sharp, all the others flow by." }, "S", { "1/4 秒", "1/4 s" }, { "自动", "Auto" }, "200", 34, { 5, 0, 0, 0 }, 0,
   { { "让这个人站住不动，别的人照常走。", "对着脸对焦，再换成手动对焦。", "上三脚架，连拍，选脸最清楚的。", "室内、车站最合适。人走得慢，用 1/2 秒。" },
     { "Ask one person to stand still while the others walk.", "Focus on the face, then switch to manual focus.", "On a tripod take six, keep the sharpest face.", "Best in halls and stations. Slow walkers: 1/2 s." } } },
 { { "把人清空", "Empty square" }, { "广场上全是人，照片里一个也没有。", "A busy square, and nobody in the picture." }, "M", { "1 秒", "1 s" }, { "F11", "F11" }, "200", 10, { 0, -10, 0, 0 }, 1,
   { { "上三脚架，相机菜单里打开实时视图合成。", "按一次快门，相机先拍一张打底。", "再按一次开始。人一直在走，就留不下来。", "过两三分钟再按一次，停。白天要加减光镜。" },
     { "Tripod. Turn on Live View Composite in the camera menu.", "Press the shutter: the camera takes a noise frame first.", "Press again to start. Whoever keeps walking disappears.", "Two or three minutes later press to stop. By day add an ND filter." } } },
 { { "追着拍", "Panning" }, { "人是清楚的，街道变成速度线。", "The rider is sharp, the street turns into speed." }, "S", { "1/30 秒", "1/30 s" }, { "自动", "Auto" }, "200", 26, { 0, 0, 0, 10 }, 0,
   { { "站在路边，等车从面前过去。", "对焦用 AFC，打开连拍。", "镜头一直对着车，按下也别停。", "慢的用 1/15 秒，快的用 1/60 秒。" },
     { "Stand at the roadside and let it pass in front of you.", "AFC and burst shooting.", "Keep turning with it, also while you press.", "Slow ones: 1/15 s, fast ones: 1/60 s." } } },
 { { "星轨", "Star trails" }, { "星星在天上转成一圈一圈。", "The stars draw circles on the sky." }, "M", { "15 秒", "15 s" }, { "最大", "Open" }, "800", 70, { 10, 0, 0, 0 }, 0,
   { { "没有月亮的晚上，离灯光远一点，上三脚架。", "放大一颗亮星，手动对焦到最小。", "打开实时视图合成，按一次打底。", "再按开始，一小时后再按，停。" },
     { "A night without moon, far from lights, on a tripod.", "Magnify a bright star, focus by hand until it is smallest.", "Turn on Live View Composite, press once for the noise frame.", "Press to start, press again an hour later to stop." } } },
 { { "用灯画画", "Painting with light" }, { "灯走过的路，都留在照片里。", "Wherever the lamp goes, its light stays." }, "M", { "15 秒", "15 s" }, { "F8", "F8" }, "200", 67, { 10, 0, 0, 10 }, 0,
   { { "选全黑的地方，上三脚架。", "用灯照着人对焦，再换成手动。", "人穿黑的，开 10 秒自拍走进画面。", "灯对着镜头画圈，人也慢慢转。" },
     { "A really dark place, on a tripod.", "Light the person, focus, then switch to manual focus.", "Dark clothes, 10 s self-timer, step into the picture.", "Swing the lamp in circles and turn slowly on the spot." } } },
 { { "变焦拉线", "Zoom burst" }, { "灯光从中间向外冲出来。", "The lights rush out from the middle." }, "S", { "1/2 秒", "1/2 s" }, { "自动", "Auto" }, "200", 73, { 0, 0, 0, 10 }, 0,
   { { "用手动变焦的镜头，上三脚架。", "先转到长焦，对准中间的灯对焦。", "按下后停一下，慢慢转到广角。", "多拍，每张都不一样。" },
     { "A lens with a zoom ring, on a tripod.", "Start at the long end, focus on a light in the middle.", "Press, wait a moment, then turn slowly to the wide end.", "Take several, no two are the same." } } },
};
_Static_assert(N(RECIPES) == N_REC, "recipes");
enum { SHOT_X = 24, SHOT_Y = 144, SHOT_W = 432, SHOT_H = 288, SHOT_MAX = 22528 };
static const u8 REC_W[4] = { W_CONTRAST, W_HIGH, W_SHADOW, W_SAT };

/* ---- the pictures ---- */
typedef struct { u32 magic, len, check; u16 across, down, at[27 * 18]; u8 step[2][64], count[3][16], sym[]; } shot_t;
typedef struct { const u8 *p; u32 acc; int n; } bits_t;
static int shot_has, shot_was, shot_down;            /* the picture in the memory, 1 + 2 * recipe + frame, 0 none; what is above it still; how far it has come down, px */
static int shot_none, shot_seen; static u32 shot_due; /* there is no file; what was asked for last, and when it is read */
static int les_full; static u32 les_auto;            /* the finished photograph, or the moment; when it goes on by itself */
INLINE u32 look_(bits_t *b, int n) { while (b->n < n) { b->acc |= (u32)*b->p++ << (24 - b->n); b->n += 8; } u32 v = b->acc >> (32 - n); b->acc <<= n; b->n -= n; return v; }
static FAST int shot_sym(bits_t *b, const u8 *count, const u8 *sym)
{
    int code = 0, first = 0;
    for (int l = 0; l < 16; l++) { code |= (int)look_(b, 1); int c = count[l]; if (code - first < c) return sym[code - first]; sym += c; first = (first + c) << 1; code <<= 1; }
    return 0;
}
static int shot_num(bits_t *b, int s) { if (!s) return 0; int v = (int)look_(b, s); return v >> (s - 1) ? v : v - (1 << s) + 1; }
#define K_(x) ((int)((x) * 4096 + .5))
static FAST void wave(int *d, int s, int add, int sh)      /* eight numbers, s apart: from waves to values */
{
    int a = d[2 * s], b = d[6 * s], c = (a + b) * K_(.5411961), t2 = c - b * K_(1.847759065), t3 = c + a * K_(.765366865), t0 = (d[0] + d[4 * s]) * 4096, t1 = (d[0] - d[4 * s]) * 4096;
    int x0 = t0 + t3 + add, x3 = t0 - t3 + add, x1 = t1 + t2 + add, x2 = t1 - t2 + add; t0 = d[7 * s]; t1 = d[5 * s]; t2 = d[3 * s]; t3 = d[s];
    int p3 = t0 + t2, p4 = t1 + t3, p1 = t0 + t3, p2 = t1 + t2, p5 = (p3 + p4) * K_(1.175875602); t0 *= K_(.298631336); t1 *= K_(2.053119869); t2 *= K_(3.072711026); t3 *= K_(1.501321110);
    p1 = p5 - p1 * K_(.899976223); p2 = p5 - p2 * K_(2.562915447); p3 *= -K_(1.961570560); p4 *= -K_(.390180644); t3 += p1 + p4; t2 += p2 + p3; t1 += p2 + p4; t0 += p1 + p3;
    d[0] = (x0 + t3) >> sh; d[7 * s] = (x0 - t3) >> sh; d[s] = (x1 + t2) >> sh; d[6 * s] = (x1 - t2) >> sh; d[2 * s] = (x2 + t1) >> sh; d[5 * s] = (x2 - t1) >> sh; d[3 * s] = (x3 + t0) >> sh; d[4 * s] = (x3 - t0) >> sh;
}
#undef K_
static FAST int shot_block(bits_t *b, const shot_t *s, const u8 *const *sym, int colour, int dc, short *out, int pitch)      /* 8 x 8 values; -> its first number */
{
    static const u8 ZIG[64] = { 0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48, 41, 34, 27, 20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23, 30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63 };
    int d[64]; const u8 *q = s->step[colour]; int t = 1 + colour, more_ = 0; for (int i = 0; i < 64; i++) d[i] = 0;
    dc += shot_num(b, shot_sym(b, s->count[0], sym[0])); d[0] = dc * q[0];
    for (int k = 1; k < 64; k++) { int v = shot_sym(b, s->count[t], sym[t]); if (!v) break; if (v == 0xF0) { k += 15; continue; } k += v >> 4; if (k > 63) break; d[ZIG[k]] = shot_num(b, v & 15) * q[k]; more_++; }
    spent += 500u + (u32)more_ * 90u;
    if (!more_) { int v = (d[0] + 4) >> 3; for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) out[y * pitch + x] = (short)v; return dc; }
    for (int i = 0; i < 8; i++) { int *c = d + i; if (c[8] | c[16] | c[24] | c[32] | c[40] | c[48] | c[56]) wave(c, 8, 512, 10); else { int v = c[0] * 4; for (int j = 0; j < 64; j += 8) c[j] = v; } }
    for (int y = 0; y < 8; y++) { wave(d + 8 * y, 1, 65536, 17); for (int x = 0; x < 8; x++) out[y * pitch + x] = (short)d[8 * y + x]; }
    return dc;
}
INLINE u32 byte_(int v) { return v < 0 ? 0u : v > 255 ? 255u : (u32)v; }
static FAST void show_shot(const thing *t)           /* one strip of it, 16 rows */
{
    const shot_t *s = (const shot_t *)gate_shot_mem(); int y0 = MAX(t->at.y0, ty0), y1 = MIN(t->at.y1, ty1), x0 = MAX(SHOT_X, tx0), x1 = MIN(SHOT_X + SHOT_W, tx1);
    if (!t->a) return;                               /* nothing yet: the stuff of the menu */
    if (t->a != shot_has) { wash(x0, y0, x1, y1, solid(0x101112)); return; }
    const u8 *sym[3], *bits = s->sym; for (int i = 0; i < 3; i++) { sym[i] = bits; for (int l = 0; l < 16; l++) bits += s->count[i][l]; }
    for (int c = (x0 - SHOT_X) >> 4, row_ = (t->at.y0 - SHOT_Y) >> 4; c * 16 + SHOT_X < x1; c++) {
        short Y[256], C[2][64]; bits_t b = { bits + s->at[row_ * 27 + c], 0, 0 }; int dc = 0, px = SHOT_X + c * 16, a = MAX(x0, px) - px, e = MIN(x1, px + 16) - px;
        for (int k = 0; k < 4; k++) dc = shot_block(&b, s, sym, 0, dc, Y + (k >> 1) * 128 + (k & 1) * 8, 16);
        shot_block(&b, s, sym, 1, 0, C[0], 8); shot_block(&b, s, sym, 1, 0, C[1], 8); spent += 4200u;
        for (int y = y0; y < y1; y++) {
            int j = y - t->at.y0; u32 *d = band_row(y) + px; const short *l = Y + j * 16, *cb = C[0] + (j >> 1) * 8, *cr = C[1] + (j >> 1) * 8;
            for (int x = a; x < e; x++) { int v = l[x] + 128, u = cb[x >> 1], w = cr[x >> 1]; d[x] = byte_(v + (w * 359 >> 8)) << 24 | byte_(v - ((u * 88 + w * 183) >> 8)) << 16 | byte_(v + (u * 454 >> 8)) << 8 | 255; }
        }
    }
}
static void shot_read(void)                          /* the picture that was asked for, in one round */
{
    int want = shot_seen; u32 hd[2]; shot_due = 0; shot_was = shot_has; shot_has = 0; shot_down = 0;
    if (shot_none || p_fopen(SKIN_PATH)) { shot_none = 1; return; }
    u8 *b = gate_shot_mem(); int ok = !p_fseek(8 + 8 * BAG_N) && p_fread(hd, 8) == 8 && hd[0] == 0x544F4853u && (int)hd[1] >= 2 * N_REC
        && !p_fseek(16 + 8 * BAG_N + 8 * (u32)(want - 1)) && p_fread(hd, 8) == 8 && hd[1] > sizeof(shot_t) && hd[1] <= SHOT_MAX && !(hd[1] & 3) && !p_fseek(hd[0]) && p_fread(b, hd[1]) == (int)hd[1];
    p_fclose();
    const u32 *w = (const u32 *)b; u32 h = 0x811c9dc5u; if (ok) for (u32 i = 3; i < hd[1] / 4; i++) h = (h ^ w[i]) * 0x01000193u;
    if (!ok || w[0] != 0x544F4853u || w[1] != hd[1] || w[2] != h) { shot_none = 1; return; }
    shot_has = want;
}
static void put_shot(void)                           /* the new picture comes down over the old one like a curtain */
{
    if (shot_none) { put_camera(); return; }
    for (int i = 0; i < SHOT_H / 16; i++) { thing *t = put(T_SHOT, SHOT_X, SHOT_Y + 16 * i, SHOT_X + SHOT_W, SHOT_Y + 16 * i + 16); t->a = i * 16 < shot_down ? shot_has : shot_was; }
}
static int shot_wish(void) { return les ? 1 + 2 * les_at + les_full : 0; }
static int shot_free(void) { if (shot_has && shot_down < SHOT_H) return 0; for (int r = 0; r < N(dirty); r++) if (dirty[r]) return 0; return 1; }      /* all of the picture is drawn, its memory may be used again */
static int shot_busy(u32 t) { return les && !shot_none && (shot_seen != shot_wish() || (shot_due && (int)(t - shot_due) >= 0) || (shot_has && shot_down < SHOT_H) || (les_auto && (int)(t - les_auto) >= 0)); }
static void shot_time(u32 ms, int dt)
{
    if (!les || shot_none) return;
    if (les_auto && (int)(ms - les_auto) >= 0) { les_auto = 0; les_full = 1; }
    int w = shot_wish(); if (shot_seen != w) { shot_due = (ms + (les == 1 ? 140 : 0)) | 1u; shot_seen = w; }      /* in the list only when the fingers rest */
    if (shot_has && shot_down < SHOT_H) shot_down = MIN(SHOT_H, shot_down + MAX(16, dt * SHOT_H / (les == 2 && les_full ? 520 : 160)));
}

/* ---- what is set with one key, and taken back ---- */
static struct { short id, nd; signed char v[T_N]; u8 is; } before;      /* as it was: the film, LiveND, the values the film of the recipe had; is: 1 + which recipe is set */
static const gate_row *nd_row(void) { for (int i = 0; i < gate_tabs[1].n; i++) if (gate_tabs[1].rows[i].k.val == &livend_mode) return &gate_tabs[1].rows[i]; return 0; }
static void nd_set(int v) { const gate_row *r = nd_row(); if (r && *r->k.val != v) turn(&r->k, v); }
static int rec_film(const recipe *r) { int c = card_id(r->film); return c ? c : r->film; }
static int rec_set(void)                             /* 1 + the recipe that is set, as long as nothing else was chosen since */
{
    if (!before.is) return 0;
    const recipe *r = &RECIPES[before.is - 1]; if (now_id() != rec_film(r) || livend_mode != r->nd) before.is = 0;
    return before.is;
}
static void rec_back(void)
{
    if (!rec_set()) return;
    int id = before.id; before.is = 0; for (int t = 0; t < T_N; t++) *t_live(t, now_id()) = before.v[t];
    relook(0); feat_grain_changed(); choose(id); nd_set(before.nd); gal_g = 0; gal_locate(now_id());
}
static int rec_do(const recipe *r)
{
    rec_back(); int id = now_id(), nd = livend_mode, f = rec_film(r); choose(f); if (now_id() != f) return 0;
    for (int t = 0; t < T_N; t++) { before.v[t] = (signed char)*t_live(t, f); *t_live(t, f) = t_default(t); }
    for (int i = 0; i < 4; i++) *value_of(REC_W[i])->val = r->v[i];
    relook(0); feat_grain_changed(); nd_set(r->nd); tune_keep(); before.id = (short)id; before.nd = (short)nd; before.is = (u8)(r - RECIPES + 1); gal_g = 0; gal_locate(now_id()); return 1;
}
const char *gate_recipe_text(item *it)               /* the row */
{
    (void)it; static char b[12]; int n = rec_set(); if (n) return RECIPES[n - 1].name[!q_zh()];
    b[0] = 0; fmt_int(b, N_REC); return s_cat(b, q_zh() ? " 种" : ""), b;
}
static void rec_dial(const recipe *r, char *b)       /* what the camera wants to be dialled to */
{
    int en = !q_zh(); b[0] = 0; s_cat(s_cat(s_cat(b, r->mode), "    "), r->time[en]);
    if (r->mode[0] == 'M') s_cat(s_cat(s_cat(b, "    "), r->stop[0][0] == 'F' ? "" : T("光圈", "Aperture ")), r->stop[en]);      /* on S the camera finds it */
    s_cat(s_cat(b, "    ISO "), r->iso);
}

/* ---- how it is shown ---- */
static void les_open(int to)                         /* 0 the rows, 1 the list, 2 a recipe: it begins with the moment */
{
    if (!les && to) { les_at = rec_set() ? rec_set() - 1 : les_at; shot_has = shot_was = shot_seen = 0; shot_none = 0; }
    les = to; les_full = to != 2 || shot_none; les_auto = 0; say_until = 0; menu_settle(); if (to == 2 && !shot_none) les_auto = (p_ticks() + 1300) | 1u;
}
static void les_go(int d) { les_at = (les_at + d + N_REC) % N_REC; say_until = 0; if (les == 2) les_open(2); }
static void les_set(void)
{
    if (les == 1) { les_open(2); return; }
    if (rec_set() == les_at + 1) { rec_back(); tell(T("已还原", "As it was before"), 1600); return; }
    if (!rec_do(&RECIPES[les_at])) return;
    char b[80]; rec_dial(&RECIPES[les_at], b); les = 0; menu_close(); feat_note(b, 9000);
}
static void les_keys(u32 k)
{
    if (k & K_FN2) { les_open(les - 1); return; }
    if (k & K_MENU) { les_set(); return; }
    if (k & (K_UP | K_REAR_PREV)) les_go(-1);
    if (k & (K_DOWN | K_REAR_NEXT)) les_go(1);
    if (k & (K_LEFT | K_RIGHT | K_GROUP_PREV | K_GROUP_NEXT)) { les_full = !les_full; les_auto = 0; }
}
static void les_finger(int x, int y)                 /* a tap */
{
    if (y >= KEY_Y - 6) { if (x < KEY_X + KEY_W) les_set(); return; }
    if (x < 470) { if (y < SHOT_Y) les_open(les - 1); else if (y < SHOT_Y + SHOT_H) { les_full = !les_full; les_auto = 0; } return; }
    int i = (y - ROW_Y + 34) / row_p(); if (les == 2 || y < ROW_Y - 34 || i >= N_REC) return;
    les_at = i; les_open(2);
}
static void put_dials(const recipe *r)               /* under the picture: what has to be dialled in */
{
    static const short X[5] = { 24, 118, 258, 368, 456 }; int en = !q_zh(); const char *const V[4] = { r->mode, r->time[en], r->stop[en], r->iso }, *const L[4] = { T("模式", "Mode"), T("快门", "Shutter"), T("光圈", "Aperture"), "ISO" };
    one_face = 1; for (int i = 0; i < 4; i++) { inked(L[i], 19, X[i], 462, skin->ink, 214); inked(V[i], fit(V[i], 32, 20, X[i + 1] - X[i] - 12), X[i], 498, skin->ink, 255); }
    one_face = 0;
}
static void put_rec_row(int y, const char *name, const char *v) { int px = fit(v, 22, 14, ROW_X1 - ROW_X0 - say_w(name, 20) - 16); inked(name, 20, ROW_X0, y, skin->ink, 214); inked(v, px, ROW_X1 - say_w(v, px), y, skin->hi, 255); }
static void put_recipe(const recipe *r)              /* the steps, and what the key sets */
{
    int en = !q_zh(), px = en ? 20 : 22, y = ROW_Y; char b[128];
    for (int i = 0; i < 4; i++) {
        b[0] = (char)('1' + i); b[1] = 0; inked(b, 30, ROW_X0, y + 2, skin->hi, 255);
        for (const char *s = r->step[en][i]; *s; y += 28) { const char *e = take_line(s, px, ROW_X1 - ROW_X0 - 34, b); if (e == s) break; s = e; inked(b, px, ROW_X0 + 34, y, skin->ink, 255); }
        y += 11;
    }
    one_face = 1; put_rec_row(458, T("胶片", "Film"), name_of(rec_film(r))); b[0] = 0;
    for (int i = 0; i < 4; i++) if (r->v[i]) { char n[16]; const knob *k = value_of(REC_W[i]); show_value(REC_W[i], k, r->v[i], n); if (b[0]) s_cat(b, "   "); s_cat(s_cat(s_cat(b, T(WORD_ZH[REC_W[i]], WORD_EN[REC_W[i]])), " "), n); }
    put_rec_row(488, T("参数", "Values"), b); put_rec_row(518, T("实时减光", "LiveND"), nd_row()->words[en][r->nd]); one_face = 0;
}
static void put_lesson(void)
{
    const recipe *r = &RECIPES[les_at]; int en = !q_zh();
    if (les == 1) inked(T("创意拍法", "Creative shots"), 40, SHOT_X, 118, skin->ink, 255); else { int px = fit(r->name[en], 40, 24, 440); inked(r->name[en], px, SHOT_X, 118, skin->ink, 255); }
    put_shot(); put_dials(r);
    if (les == 2) { put_recipe(r); return; }
    for (int i = 0; i < N_REC; i++) {
        int k = MAX(0, 256 - ABS(i * 256 - row_pos)), y = ROW_Y + row_p() * i, set = rec_set() == i + 1, px = 25 + (3 * k >> 8); const char *v = set ? T("已套用", "Set") : RECIPES[i].time[en];
        inked(RECIPES[i].name[en], px, ROW_X0, y, skin->ink, 255); inked(v, 24, ROW_X1 - say_w(v, 24), y, set ? skin->hi : skin->ink, 255);
    }
}
static void put_lesson_key(void)
{
    const recipe *r = &RECIPES[les_at]; int en = !q_zh(); put_hand(KEY_X + 52, KEY_C);
    if (les == 1) { const char *s = r->what[en]; int px = fit(s, 28, 18, KEY_W - 190); on_key(s, px, KEY_X + KEY_W / 2 - say_w(s, px) / 2, KEY_C + 10, skin->on, 255); return; }
    int set = rec_set() == les_at + 1; const char *s = say_until ? say : set ? T("已套用，按 SET 还原", "Set. SET takes it back") : T("按 SET 一键套用", "SET applies it all"), *c = T("左右键 前后对比", "Left, right: compare"); int w = say_w(c, 20);
    on_key(s, 30, KEY_X + 104, KEY_C + 11, set ? skin->val : skin->on, 255); on_key(c, 20, KEY_X + KEY_W - 44 - w, KEY_C + 8, skin->on, 214);
}
