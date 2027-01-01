/* The films on the picture, as they are seen. Along the upper edge the series, the one in use in the middle and a little
 * larger; along the lower edge the values of the film and the way to the menu; between them on the left the films, the
 * chosen one with a large box. Nothing lies behind the words. When a film is chosen all of it leaves and its box flies to
 * the corner; while a value is turned only the scale and that box are left. */
enum { LIST_X = 40, LIST_Y = 76, LEFT = 480, SER_Y = 46, LOW_Y = 613, FOOT = 620, MIDDLE = 480, BIG_H = 112, SMALL_H = 44, PITCH = 56, NEAR = 36, GAP = 50,
       SCALE_X = 48, SCALE_W = 800, LOW_X0 = 40, LOW_X1 = 860, HOME_X = 892, HOME_Y = 556, FLIGHT = 340, HOPPING = 230 };
typedef struct { int x, y, w, h; } rect;             /* 1/16 px */
static int soft(int k) { int c = 1024 - clampi(k, 0, 1024); return 1024 - ((c * c >> 10) * c >> 10); }
static int glide(int k) { k = clampi(k, 0, 1024); int c = k < 512 ? 2 * k : 2048 - 2 * k; c = ((c * c >> 10) * c >> 10) / 2; return k < 512 ? c : 1024 - c; }
static int since(u32 t0, int ms) { u32 d = now - t0; return d >= (u32)ms ? 1024 : (int)(d * 1024 / (u32)ms); }
#define LERP(a, b, k) ((a) + (((b) - (a)) * (k) >> 10))

/* ---- where everything is ---- */
static int gal_pos;                                  /* the chosen line, 1/256, on its way to gal_sel */
static int away, leaving;                            /* away: the list is gone, or on its way out; leaving: and then Gate closes */
static u32 away_at; static int list_al, list_al0;    /* how much of the list is there, 0..1024, and was when it began to change */
static rect fly0, fly_now;                           /* the large box: where it set out, where it is */
static u32 hop_at; static int hop_dir;               /* another series */
static u32 low_in;                                   /* the lower words came in at; 0: they were there */
static int tip; static u32 idle_at;                  /* a value explains itself; the last key or touch */
static short pick_x[8];                              /* where the choices of a value begin */
static short ser_x[G_MAX], ser_x0[G_MAX]; static short ser_al[G_MAX], ser_al0[G_MAX], ser_on[G_MAX], ser_on0[G_MAX];
static int corner_x = HOME_X, corner_y = HOME_Y;     /* where the one box stands in the live view */
static int list_y(int i, int n)                      /* top of line i, 1/16 px */
{
    int f = clampi(gal_pos - 512, 0, MAX(0, (n - ROWS) * 256)), d = i * 256 - gal_pos, a = clampi(d + 256, 0, 256), b = clampi(d, 0, 256), c = clampi(gal_pos - f, 0, 256);
    return LIST_Y * 16 + (i * 256 - f) * PITCH / 16 + 5 * (a * c >> 8) / 16 + (BIG_H - SMALL_H + 5) * b / 16;
}
static int list_on(int i) { int d = ABS(i * 256 - gal_pos); return d > 256 ? 0 : 256 - d; }      /* how much line i is the chosen one */
static int list_seen(int i, int n) { int f = clampi(gal_pos - 512, 0, MAX(0, (n - ROWS) * 256)); return clampi(MIN(i * 256 - f + 256, f + ROWS * 256 - i * 256), 0, 256); }
static rect list_rect(int i, int n) { int h = SMALL_H * 16 + (BIG_H - SMALL_H) * list_on(i) / 16; rect r = { LIST_X * 16, list_y(i, n), h * 3 / 4, h }; return r; }
static rect box_at(int x, int y) { rect r = { x * 16, y * 16, BOX_R_W * 16, BOX_R_H * 16 }; return r; }
static rect corner_rect(void) { return leaving ? box_at(corner_x, corner_y) : box_at(HOME_X, HOME_Y); }
static void find_corner(void) { int alt = gd_rest_alt(), evf = g100d_eff_disp_mode() != 0; corner_x = rest_x(evf, alt); corner_y = rest_y(evf, alt); }
static void send(int out)                            /* the list goes, or comes back */
{
    if (out == away && !leaving) return;
    away = out; away_at = now; list_al0 = list_al; fly0 = fly_now;
}
static void hop(int dir) { hop_at = now; hop_dir = dir; for (int g = 0; g < G_MAX; g++) { ser_x0[g] = ser_x[g]; ser_al0[g] = ser_al[g]; ser_on0[g] = ser_on[g]; } }
static int moving(void)
{
    return since(away_at, FLIGHT) < 1024 || since(hop_at, HOPPING) < 1024 || gal_pos != gal_sel * 256 || tape != tape_to;
}
static void move_on(u32 ms)                          /* time goes on */
{
    static u32 was; static int was_g; int dt = clampi((int)(ms - was), 4, 48); was = ms;
    if (was_g != gal_g) { was_g = gal_g; gal_pos = gal_sel * 256; }
    int d = gal_sel * 256 - gal_pos; gal_pos = ABS(d) < 8 ? gal_sel * 256 : ABS(d) > 3 * 256 ? gal_sel * 256 - (d > 0 ? 3 : -3) * 256 : gal_pos + d * dt / (dt + 44) + (d > 0 ? 1 : -1);
    d = tape_to - tape; tape = ABS(d) < 12 ? tape_to : tape + d * dt / (dt + 30);
    int k = since(away_at, FLIGHT); list_al = away ? list_al0 * (1024 - soft(k * 2)) >> 10 : LERP(list_al0, 1024, soft((k - 300) * 1024 / 724));
}

/* ---- the series ---- */
enum { SER_PX = 24, SER_ON_PX = 30 };
static void lay_series(void)
{
    int k = soft(since(hop_at, HOPPING)); static short to[G_MAX], w_[G_MAX]; static u8 in[G_MAX];
    for (int g = 0; g < gal_ng; g++) { w_[g] = (short)say_w(gal_title(g), g == gal_g ? SER_ON_PX : SER_PX); in[g] = 0; }
    to[gal_g] = MIDDLE; in[gal_g] = 1;
    for (int d = 1; d >= -1; d -= 2) for (int i = 1, e = w_[gal_g] / 2; i <= (d > 0 ? gal_ng / 2 : (gal_ng - 1) / 2); i++) {
        int g = ((gal_g + d * i) % gal_ng + gal_ng) % gal_ng, x = MIDDLE + d * (e + NEAR + w_[g] / 2); e += NEAR + w_[g]; to[g] = (short)clampi(x, -2000, 3000); in[g] = x - w_[g] / 2 >= 14 && x + w_[g] / 2 <= 946;
    }
    for (int g = 0; g < gal_ng; g++) {
        int far = ABS(to[g] - ser_x0[g]) > 560 || !ser_al0[g], on = g == gal_g ? 1024 : 0;
        ser_x[g] = (short)(far ? to[g] : LERP(ser_x0[g], to[g], k)); ser_al[g] = (short)LERP(far ? 0 : ser_al0[g], in[g] ? 1024 : 0, k); ser_on[g] = (short)LERP(ser_on0[g], on, k);
    }
}
static void put_series(void)
{
    if (!list_al) return;
    for (int i = 0; i < gal_ng; i++) {
        int g = (gal_g + i) % gal_ng, al = (ser_al[g] * list_al >> 10) * 255 >> 10; if (al < 6) continue;
        const char *s = gal_title(g); int px = SER_PX + ((SER_ON_PX - SER_PX) * ser_on[g] + 512 >> 10), w = say_w(s, px);
        say_(s, px, ser_x[g] - w / 2, SER_Y - ((1024 - list_al) * 34 >> 10), ser_on[g] > 512 ? WHITE : 0xF0EFEA, (u32)al);
    }
}

/* ---- the films ---- */
static void put_empty(int x, int y, int w, int h, u32 al)      /* the place of a box that is not there: no film */
{
    thing *t = put(T_ROUND, x - 2, y - 2, x + w + 3, y + h + 3); t->x = (short)x; t->y = (short)y; t->w = (short)w; t->h = (short)h; t->al = (u8)al;
}
static void put_film(int i, int id, int n)
{
    rect r = list_rect(i, n); int on = list_on(i), sel = i == gal_sel, k = soft(since(hop_at, HOPPING)), dx = hop_dir * (64 * (1024 - k) >> 10), al = ((list_seen(i, n) * list_al >> 10) * 255 >> 8) * k >> 10, p = since(away_at, FLIGHT);
    if (sel && raw) id = 0;
    if (sel && id > 0) {                             /* the large one: it stands in the list, in the corner, or flies between them */
        rect to = away ? corner_rect() : r; to.x += away ? 0 : dx * 16; int x = glide(p), y = away ? glide(p * ((p >> 1) + 512) >> 10) : glide(1024 - ((1024 - p) * (((1024 - p) >> 1) + 512) >> 10)), ba = al;
        if (fly0.w && p < 1024) { fly_now.x = LERP(fly0.x, to.x, x); fly_now.y = LERP(fly0.y, to.y, y); fly_now.w = LERP(fly0.w, to.w, x); fly_now.h = LERP(fly0.h, to.h, x); ba = 255; } else fly_now = to;
        if (away) ba = leaving && gate_corner != 1 ? list_al * 255 >> 10 : 255;
        if (away && p >= 1024 && rest_id == id) put_box_(B_REST, rest_front, id, to.x, to.y, to.w, to.h, (u32)ba);
        else if (ba > 3) { int s = box_find(1, id), q = s < 0 ? box_find(0, id) : -1; put_box_(s >= 0 ? B_LARGE : q >= 0 ? B_SMALL : B_NONE, MAX(0, MAX(s, q)), id, fly_now.x, fly_now.y, fly_now.w, fly_now.h, (u32)ba); }
    } else if (al > 3 && id > 0) { int s = box_find(0, id); put_box_(s < 0 ? B_NONE : B_SMALL, MAX(0, s), id, r.x + dx * 16, r.y, r.w, r.h, (u32)al); }
    else if (al > 3) put_empty(LIST_X + dx, r.y >> 4, r.w >> 4, r.h >> 4, (u32)al);
    if (al < 4) return;
    char b[16], c[96]; int held = id > 0 && mine_find(id) >= 0, x = LIST_X + (r.w >> 4) + 16 + dx, mid = (r.y + r.h / 2) >> 4; const char *s = name_of(id);
    if (!on) {
        say_(s, fit(s, 23, 15, LEFT - x), x, mid + 8, WHITE, (u32)al);
        if (held && gal_grp[gal_g].kind != G_MINE) put_charm((LIST_X + 32 + dx) * 16, r.y + 32, skin->pin * 16, (u32)al, 1);
        return;
    }
    int px = fit(s, 23 + (13 * on >> 8), 18, LEFT - x - (held ? 34 : 0)), w = say_(s, px, x, mid + 8 - (4 * on >> 8), WHITE, (u32)al);
    if (held) put_charm((x + w + 14) * 16 + skin->pin * 11, (mid + 4) * 16 - px * 6, skin->pin * 27, (u32)al, 1);
    if (on < 160) return;
    al = al * MIN(on - 160, 96) / 96;
    if (say_until) { say_(say, fit(say, 20, 14, LEFT - x + 120), x + 1, mid + 38, skin->lit, (u32)al); return; }
    b[0] = 0; fmt_int(b, i + 1); s_cat(b, " / "); fmt_int(b + s_len(b), n); int cw = raw ? 0 : say_w(b, 18) + 18; about(id, c);
    px = fit(c, 20, 14, LEFT - x - cw); w = say_(c, px, x + 1, mid + 38, SOFT, (u32)al); if (!raw) say_(b, 18, x + 1 + w + (c[0] ? 18 : 0), mid + 38, SOFT, (u32)al);
}
static void put_films(void)
{
    if (leaving && since(away_at, FLIGHT) >= 1024) leaving = 2;      /* this round draws the box as it will stand: then it is over */
    if (!gal_ng) return;
    int n = gal_grp[gal_g].count, id = raw ? 0 : gal_item(gal_g, gal_sel), at = gal_pos >> 8;
    if (away && !leaving && since(away_at, FLIGHT) >= 1024) {      /* a value is turned: only the corner is left */
        if (now_id() && rest_id) put_box_(B_REST, rest_front, rest_id, HOME_X * 16, HOME_Y * 16, BOX_R_W * 16, BOX_R_H * 16, 255);
        fly_now = corner_rect(); return;
    }
    if (!id) fly_now = away ? corner_rect() : list_rect(gal_sel, n);
    for (int i = MAX(0, at - ROWS); i < n && i < at + ROWS + 2; i++) if (i != gal_sel && list_seen(i, n)) put_film(i, gal_item(gal_g, i), n);
    put_film(gal_sel, gal_item(gal_g, gal_sel), n);
    for (int s = 1; s >= -1 && !away && !n_need; s -= 2) { int j = gal_sel + s; if (j >= 0 && j < n && (j = gal_item(gal_g, j)) > 0) box_find(1, j); }      /* the next one is there before it is wanted */
}

/* ---- the lower edge: the words, or the scale of one of them ---- */
static short low_x[W_N + 1], low_w[W_N + 1];
static const char *low_word(int i) { return i < W_N ? T(WORD_ZH[i], WORD_EN[i]) : T("菜单", "Menu"); }
static void put_flag(int cx, const char *name, const char *v, u32 col, u32 al)      /* name and value over the lower edge, above x */
{
    int pv = g_style == BAG_DOT && is_number(v) ? 40 : 34, a = name[0] ? say_w(name, 22) : 0, b = v[0] ? say_w(v, pv) : 0, g = a && b ? 12 : 0, x = clampi(cx - (a + g + b) / 2, LOW_X0, LOW_X1 + 4 - a - g - b);
    if (a) say_(name, 22, x, FOOT - 43, v[0] ? SOFT : WHITE, al);
    if (b) say_(v, pv, x + a + g, FOOT - 42, col, al);
}
static int scale_x(int st, int n) { return SCALE_X * 16 + SCALE_W * 16 * st / MAX(1, n); }
static void put_scale(const knob *k, int x0, int w, int foot, int on_it, u32 hue)      /* the marks of a value; on_it: on the key of the menu, else bare on the picture */
{
    int n = steps(k) - 1, most = on_it ? 50 : 60, per = (n + most - 1) / most; if (per < 1) per = 1;
    int m = (n + per - 1) / per, zero = step_of(k, preset(k)) / per, at = step_of(k, *k->val) / per; u32 lit = hue ? hue : on_it ? skin->val : skin->lit;
    for (int i = 0; i <= m; i++) {
        int z = i == zero, five = !((i - zero) % 5), in = i >= MIN(zero, at) && i <= MAX(zero, at) && at != zero, X = x0 * 16 + w * 16 * i / m;
        int h = z ? 30 : five ? skin->mark_h5 : skin->mark_h, t = (five ? skin->mark_w5 : skin->mark_w) + (z ? 16 : 0);
        if (g_style == BAG_LIME) X = ((X + 8) & ~15) + (t & 16 ? 8 : 0);
        put_mark(X, foot, g_style == BAG_DOT && z ? 28 : h, t, in ? lit : on_it ? skin->on : WHITE, in || (z && on_it) || !on_it ? 255 : 153, !on_it);
    }
}
static void put_low(void)
{
    int al = leaving ? (1024 - soft(since(away_at, 190))) * 255 >> 10 : low_in ? soft(since(low_in, 260)) * 255 >> 10 : 255, dy = (255 - al) * 34 >> 8, chosen = word; char v[24]; if (al < 4) return;
    const knob *k = chosen ? value_of(chosen) : 0; v[0] = 0; if (k) show_value(chosen, k, *k->val, v);
    int moved = k && *k->val != preset(k); const char *name = chosen ? low_word(chosen) : "";
    if (k && turning && k->step) {
        put_scale(k, SCALE_X, SCALE_W, FOOT, 0, 0); int X = scale_x(tape, 256 * (steps(k) - 1));
        if (!g_style) { int x = X >> 4; put_fill(x - 5, FOOT - 36, x + 5, FOOT + 2, 0, 128); put_fill(x - 3, FOOT - 34, x + 3, FOOT, skin->lit, 255); } else put_charm(X, (FOOT - 15) * 16, skin->needle * 16, 255, 1);
        put_flag(say_until ? 480 : X >> 4, say_until ? say : name, say_until ? "" : v, moved ? skin->lit : WHITE, 255); return;
    }
    if (k && turning) {                              /* a few choices: words in a row */
        int x = LOW_X0; for (int i = k->lo; i <= k->hi; i++) { char c[24]; show_value(chosen, k, i, c); int on = i == *k->val, w = say_w(c, on ? 30 : 24); pick_x[i - k->lo] = (short)x; say_(c, on ? 30 : 24, x, FOOT - 5, on ? skin->lit : SOFT, 255); if (on) put_flag(x + w / 2, say_until ? say : name, "", WHITE, 255); x += w + 32; pick_x[i - k->lo + 1] = (short)(x - 32); }
        return;
    }
    if (k && tip) {
        int w = say_w(name, 30), px = fit(tip_text(chosen), 21, 14, LOW_X1 - LOW_X0 - w - 22), x = MAX(LOW_X0, MIDDLE - (w + 22 + say_w(tip_text(chosen), px)) / 2);
        say_(name, 30, x, FOOT - 7, WHITE, 255); say_(tip_text(chosen), px, x + w + 22, FOOT - 8, SOFT, 255); put_flag(x + w / 2, "", v, moved ? skin->lit : WHITE, 255); return;
    }
    int all = 0, n = W_N; for (int i = 1; i <= n; i++) { low_w[i] = (short)say_w(low_word(i), i == chosen ? 30 : 24); all += low_w[i]; }
    int gap = clampi((LOW_X1 + 24 - LOW_X0 - all) / (n - 1), 8, GAP), x = MIDDLE - (all + gap * (n - 1)) / 2; if (x + all + gap * (n - 1) > LOW_X1 + 24) x = LOW_X1 + 24 - all - gap * (n - 1);
    for (int i = 1; i <= n; x += low_w[i] + gap, i++) {
        int dead = i < W_N && !usable(i), c = i < W_N && !dead && *value_of(i)->val != preset(value_of(i)); low_x[i] = (short)x;
        say_(low_word(i), i == chosen ? 30 : 24, x, LOW_Y + dy, !chosen || i == chosen ? WHITE : SOFT, (u32)(dead ? al / 3 : al));
        if (c && i != chosen) { put_fill(x - 1, FOOT - 1 + dy, x + 17, FOOT + 5 + dy, 0, (u32)al * 102 / 255); put_fill(x, FOOT + dy, x + 16, FOOT + 4 + dy, skin->lit, (u32)al); }
        if (i == chosen) put_flag(x + low_w[i] / 2, say_until ? say : "", say_until ? "" : v, c ? skin->lit : WHITE, 255);
    }
}
static void scene_films(void)
{
    if (peek) { say_(say, 26, MIDDLE - say_w(say, 26) / 2, LOW_Y, WHITE, 255); return; }
    lay_series(); put_series(); put_films(); put_low();
}

/* ---- the keys ----
 *
 *                      films                                   a value
 *   up, down           the film, seen at once                  another word, past the last one back to the films
 *   rear dial          the film                                turn it
 *   left, right        the series                              turn it
 *   front dial         to the values                           another word
 *   Fn1                the original picture, and back          back to its default
 *   Fn2                the film from before, and close         back to the films
 *   SET                done; held: into the case, or out       done
 *   DISP  the menu; held: the original picture        PLAY, half press  done */
static void close_now(void);
static u32 set_at; static int t_down, t_x, t_y, t_x0, t_y0, t_moved; static u32 t_at;
static void films_in(int opening)                    /* the list comes, its box from the corner or from where it is */
{
    leaving = tip = 0; gal_pos = gal_sel * 256;
    if (opening) { find_corner(); fly_now = box_at(corner_x, corner_y); if (!rest_id || gate_corner != 1) fly_now.w = 0; list_al = 0; away = 1; }
    send(0);
}
static void go(int w)
{
    if (!usable(w)) return;
    apply(); int was = word; enter_word(w); tip = 0; if (w == W_FILM) { films_in(0); low_in = 0; } else if (was == W_FILM) send(1);
}
static void go_by(int d) { apply(); int w = word; do w = (w + d + W_N) % W_N; while (!usable(w)); go(w); }
static void finish(void)                             /* the film stays, everything else leaves; then Gate closes */
{
    apply(); tune_keep(); tip = 0; say_until = 0; set_at = 0; rest_make(); find_corner(); leaving = 1; send(1);
}
static void take_back(void) { if (now_id() != opened_id) { q_due = 0; choose(opened_id); gal_locate(now_id()); raw = 0; } finish(); }
static void key(u32 k)
{
    idle_at = p_ticks(); tip = 0;
    if (leaving) { enter_word(W_FILM); films_in(0); low_in = now; return; }      /* on its way out: it comes back */
    if (k & K_MENU) { if (word == W_FILM) set_at = idle_at | 1u; else finish(); return; }
    if (k & K_FN2) { if (word != W_FILM) go(W_FILM); else take_back(); return; }
    if (k & K_FN1) { if (word == W_FILM) original(); else reset_value(); }
    if (k & K_GROUP_PREV) go_by(-1);
    if (k & K_GROUP_NEXT) go_by(1);
    if (k & (K_UP | K_DOWN)) { int d = k & K_UP ? -1 : 1; if (word == W_FILM) gal_move(d); else go_by(d); }
    if (k & (K_REAR_PREV | K_REAR_NEXT)) { int d = k & K_REAR_PREV ? -1 : 1; if (word == W_FILM) gal_move(d); else step(d); }
    if (k & (K_LEFT | K_RIGHT)) { int d = k & K_LEFT ? -1 : 1; if (word == W_FILM) gal_hop(d); else step(d); }
}

/* ---- the finger: along the list the film, sideways the series, on the scale the value ---- */
static int on_line(int y)                            /* the line of the list under y, -1: none */
{
    int n = gal_grp[gal_g].count; for (int i = 0; i < n; i++) if (list_seen(i, n) > 128) { rect r = list_rect(i, n); if (y >= (r.y >> 4) - 6 && y < ((r.y + r.h) >> 4) + 6) return i; }
    return -1;
}
static void value_at(int x)                          /* the value under the finger */
{
    const knob *k = value_of(word); if (!k) return;
    turning = 1; int n = steps(k) - 1, v; if (k->step) v = clampi(((x - SCALE_X) * n * 2 + SCALE_W) / (2 * SCALE_W), 0, n); else { v = 0; while (v < n && x >= pick_x[v + 1] - 16) v++; }
    v = at_step(k, v); if (v != *k->val) { turn(k, v); tape_aim(0); }
}
static void list_finger(int x, int y)                /* a tap while the films are there */
{
    if (y >= 560) { for (int i = 1; i <= W_N; i++) if (x < low_x[i] + low_w[i] + 24) { if (i == W_N) open_menu(); else if (x >= low_x[i] - 26) { go(i); turning = word == i; } return; } return; }
    if (y < LIST_Y - 8) { for (int g = 0; g < gal_ng; g++) if (ser_al[g] > 512 && ABS(x - ser_x[g]) * 2 < say_w(gal_title(g), SER_ON_PX) + NEAR) { if (g != gal_g) gal_show(g); return; } return; }
    int i = x < LEFT ? on_line(y) : -1; if (i < 0 || (i == gal_sel && !raw)) { finish(); return; }
    gal_sel = i; later(); q_due = p_ticks() | 1u; apply();
}
static void finger(int x, int y, int state)
{
    idle_at = p_ticks(); tip = 0;
    if (state == 1) { t_down = 1; t_moved = 0; t_x = t_x0 = x; t_y = t_y0 = y; t_at = idle_at; if (word != W_FILM && turning && y >= 536 && x < HOME_X - 16) t_moved = 3; if (leaving) { t_down = 0; key(0); } if (t_moved == 3) value_at(x); return; }
    if (!t_down) return;
    if (state == 3) {
        int dx = x - t_x0, dy = y - t_y0; if (t_moved == 3) { value_at(x); return; }
        if (!t_moved && ABS(dx) < 14 && ABS(dy) < 14) { if (word == W_FILM && idle_at - t_at >= 550 && x < LEFT && on_line(y) == gal_sel) { in_or_out(); t_moved = 2; } return; }
        if (word == W_FILM) {
            if (t_moved < 2 && ABS(dx) >= 70 && ABS(dx) > 2 * ABS(dy)) { gal_hop(dx < 0 ? 1 : -1); t_moved = 2; return; }      /* one series for one stroke */
            if (t_moved < 2) for (; ABS(y - t_y) >= 46; ) { int d = y < t_y ? 1 : -1; t_y -= d * 46; gal_move(d); }      /* the list goes with the finger */
        }
        if (!t_moved) t_moved = 1;
        return;
    }
    t_down = 0; if (t_moved) return;
    if (word == W_FILM) { list_finger(x, y); return; }
    if (x >= HOME_X - 16 && y >= HOME_Y - 16) { go(W_FILM); return; }      /* the box: back to the films */
    if (y >= 560) { if (tip) { turning = 1; return; } for (int i = 1; i <= W_N; i++) if (x < low_x[i] + low_w[i] + 24) { if (i == W_N) open_menu(); else { go(i); turning = word == i; } return; } return; }
    finish();
}

/* ---- opening, time ---- */
static void panel_open(void) { gal_g = 0; enter_word(W_FILM); films_in(1); low_in = now | 1u; idle_at = now; set_at = 0; }
static int panel_busy(u32 t) { return leaving || moving() || set_at || t_down || (q_due && (int)(t - q_due) >= 0) || (word != W_FILM && !turning && !tip && t - idle_at >= 1800) || t - idle_at >= 5000; }
static void panel_tick(u32 ms)
{
    if (leaving) { if ((leaving == 2 && !more) || ms - away_at >= FLIGHT + 300) close_now(); return; }
    if (q_due && (int)(ms - q_due) >= 0) apply();
    if (low_in && since(low_in, 400) >= 1024) low_in = 0;
    if (set_at) { if (!(nova_raw_keys() & K_MENU)) { finish(); return; } if (ms - set_at >= 450 && (int)(ms - set_at) > 0) { set_at = 0; in_or_out(); } }
    if (t_down || peek || disp_at) idle_at = ms;
    u32 left = ms - idle_at; if ((int)left < 0) return;
    if (word != W_FILM && !turning && !tip && left >= 1800) { tip = 1; idle_at = ms; return; }
    if (left >= (word == W_FILM ? 6000u : 5000u)) finish();
}
