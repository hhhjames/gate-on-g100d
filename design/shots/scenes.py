"""The pictures of 创意拍法 (sim/gate_recipes.inc): eight scenes, each as a short exposure and as the long one, 432 x 288.

    python design/shots/scenes.py <folder> [name ...]

Nothing here is a photograph. Every scene is drawn in linear light as it stands at one moment; the long exposure is the mean (or, for
Live View Composite, the brightest) of many such moments, just as the camera does it. So the two pictures differ in time and nothing else.
tools/gate_skin.py lays the film of the recipe over them and packs them into GATESKIN.BIN."""
import math
import pathlib
import sys

import cv2
import numpy as np

W, H, Z = 432, 288, 3                                  # the picture; drawn three times as large
w, h = W * Z, H * Z
YY, XX = np.mgrid[:h, :w].astype(np.float32)
SH = 4                                                 # bits below the pixel for cv2


def col(s): return np.array([(int(s[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)], np.float32)
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def blur(a, s, sy=None): return cv2.GaussianBlur(a, (0, 0), s, sigmaY=sy or s, borderType=cv2.BORDER_REFLECT)
def plain(c): return np.ones((h, w, 3), np.float32) * np.asarray(c, np.float32)


def noise(seed, sx, sy, octaves=5, gain=.5, size=(h, w)):
    """value noise, about -1 .. 1"""
    r = np.random.default_rng(seed); out = np.zeros(size, np.float32); amp = 1; total = 0
    for o in range(octaves):
        gx, gy = max(2, int(size[1] / sx * 2 ** o) + 3), max(2, int(size[0] / sy * 2 ** o) + 3)
        if gx > size[1] * 1.5 or gy > size[0] * 1.5: break
        g = r.standard_normal((gy, gx)).astype(np.float32); out += amp * cv2.resize(g, size[::-1], interpolation=cv2.INTER_CUBIC); total += amp; amp *= gain
    return out / total / .75


def gradient(stops):
    """colours from above to below: [(y 0..1, '#rrggbb'), ...]"""
    y = np.linspace(0, 1, h); c = np.array([col(s) for _, s in stops]); at = [a for a, _ in stops]
    return np.repeat(np.stack([np.interp(y, at, c[:, i]) for i in range(3)], -1)[:, None].astype(np.float32), w, 1)


def poly(pts, m=None):
    m = np.zeros((h, w), np.uint8) if m is None else m
    cv2.fillPoly(m, [np.round(np.asarray(pts, float) * 2 ** SH).astype(np.int32)], 255, cv2.LINE_AA, SH); return m
def line(m, pts, t, v=255): cv2.polylines(m, [np.round(np.asarray(pts, float) * 2 ** SH).astype(np.int32)], False, v, max(1, int(round(t))), cv2.LINE_AA, SH); return m
def disc(m, x, y, rx, ry=None, a=0, v=255): cv2.ellipse(m, (int(x * 16), int(y * 16)), (int(rx * 16), int((ry or rx) * 16)), a, 0, 360, v, -1, cv2.LINE_AA, SH); return m
def over(img, m, c, k=1.0):
    """colour (or picture) c where the mask is"""
    ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    if not len(ys): return img
    s = np.s_[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]; a = m[s].astype(np.float32)[..., None] / 255 * k; c = np.asarray(c, np.float32); img[s] += (c[s] - img[s] if c.ndim == 3 else c - img[s]) * a; return img
def bloom(img, k=.16, scales=(4, 12, 36)):
    hot = np.maximum(img - .6, 0); return img + sum(blur(hot, s) * k for s in scales)
def finish(img, exposure=1.0, grain=.006, seed=0, vignette=.25):
    """from light to picture"""
    x = (XX / w - .5) * 2; y = (YY / h - .5) * 2; img = np.maximum(img * exposure, 0) * (1 - vignette * smooth(.5, 2.2, x * x + y * y))[..., None]
    img = (img * (2.51 * img + .03)) / (img * (2.43 * img + .59) + .14)      # a soft shoulder
    img = np.clip(img, 0, 1) ** (1 / 2.2); img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    img = img + (img - blur(img, .8)) * .35 + np.random.default_rng(seed).standard_normal((H, W, 1)) * grain
    return (np.clip(img, 0, 1) * 255).round().astype(np.uint8)


# ---- people ----
CLOTH = ['#23262c', '#3a3f4a', '#4b3a31', '#6e6a63', '#1d2b3e', '#8a8377', '#5a2d2b', '#2f3b33', '#b6aea2', '#39415c', '#74604a', '#15171a', '#48606e', '#9a5b3c']
def person(img, x, y, size, step, coat, legs='#1b1d22', hair='#16110e', skin='#b98a6a', way=1, light=1.0, still=False, long_=.5, bag=None, umbrella=None):
    """someone who walks, seen from the side and behind; (x, y): where they stand, step: how far along in a pace"""
    X0, Y0 = max(0, int(x - .75 * size)), max(0, int(y - 1.55 * size)); img = img[Y0:min(h, int(y + .12 * size) + 2), X0:min(w, int(x + .75 * size))]; x, y = x - X0, y - Y0
    if img.shape[0] < 2 or img.shape[1] < 2: return
    size_ = img.shape[:2]
    s = size; a = 0 if still else math.sin(step * 2 * math.pi) * .46; up = 0 if still else abs(math.cos(step * 2 * math.pi)) * .012 * s; y0 = y - up; hip = y0 - .48 * s; sh = y0 - .82 * s; lean = 0 if still else .015 * s * way
    def part(pts, c, shade=.55):
        m = np.zeros(size_, np.uint8)
        for p in pts: poly(p, m) if not callable(p) else p(m)
        bx, by, bw, bh = cv2.boundingRect(m)
        if not bw: return
        k = np.arange(bw, dtype=np.float32) / max(1, bw - 1); tone = (1 - shade * .5) + shade * np.sin(np.clip(k * 1.25 - .05, 0, 1) * math.pi) * .8; c = np.asarray(col(c) if isinstance(c, str) else c) * light * tone[:, None]
        d = img[by:by + bh, bx:bx + bw]; d += (c - d) * (m[by:by + bh, bx:bx + bw].astype(np.float32)[..., None] / 255)
    def leg(t, near):
        kx = x + math.sin(t) * .24 * s * way; ky = hip + math.cos(t) * .25 * s; bend = max(0, -t) * .9; fx = kx + math.sin(t - bend) * .24 * s * way; fy = min(y, ky + math.cos(t - bend) * .24 * s); g = .052 * s
        return [[(x - g, hip), (x + g, hip), (kx + g * .8, ky), (fx + g * .55, fy), (fx - g * .55, fy), (kx - g * .8, ky)], [(fx - .035 * s, fy), (fx + .075 * s * way, fy + .012 * s), (fx + .07 * s * way, fy - .025 * s), (fx, fy - .05 * s)]]
    if still: part(leg(.10, 1) + leg(-.06, 0), legs)
    else: part(leg(-a, 0), np.asarray(col(legs)) * .7); part(leg(a, 1), legs)
    def arm(t): ex = x + lean + math.sin(t) * .17 * s * way; ey = sh + .05 * s + math.cos(t) * .18 * s; hx = ex + math.sin(t + .35) * .15 * s * way; hy = ey + math.cos(t + .35) * .15 * s; return lambda m: (line(m, [(x + lean, sh + .05 * s), (ex, ey), (hx, hy)], .062 * s))
    if not still: part([arm(-a * 1.1)], np.asarray(col(coat)) * .6)
    hem = hip + .02 * s + long_ * .22 * s
    part([[(x + lean - .10 * s, sh + .015 * s), (x + lean - .05 * s, sh - .02 * s), (x + lean + .05 * s, sh - .02 * s), (x + lean + .10 * s, sh + .015 * s), (x + .105 * s, hip - .05 * s), (x + (.115 + .05 * long_) * s, hem), (x - (.115 + .05 * long_) * s, hem), (x - .105 * s, hip - .05 * s)]], coat)
    if still: part([lambda m: line(m, [(x - .105 * s, sh + .05 * s), (x - .135 * s, sh + .2 * s), (x - .125 * s, sh + .34 * s)], .055 * s), lambda m: line(m, [(x + .105 * s, sh + .05 * s), (x + .135 * s, sh + .2 * s), (x + .125 * s, sh + .34 * s)], .055 * s)], np.asarray(col(coat)) * .82)
    else: part([arm(a * 1.1)], coat)
    if bag: part([[(x - .07 * s, sh + .05 * s), (x + .07 * s, sh + .05 * s), (x + .08 * s, sh + .27 * s), (x - .08 * s, sh + .27 * s)]], bag)
    hx, hy = x + lean * 1.6, y0 - .915 * s
    part([lambda m: line(m, [(hx, sh), (hx, hy)], .05 * s)], np.asarray(col(skin)) * .8); part([lambda m: disc(m, hx, hy, .052 * s, .066 * s)], skin if not still else hair, .4)
    if not still: part([lambda m: disc(m, hx - .012 * s * way, hy - .018 * s, .054 * s, .056 * s)], hair, .4)
    if umbrella:
        ux, uy = x + .02 * s, y0 - 1.16 * s; part([lambda m: line(m, [(x + .1 * s, sh + .3 * s), (ux, uy)], .014 * s)], '#3a3a3a')
        t = np.linspace(math.pi, 2 * math.pi, 40); top = [(ux + .36 * s * math.cos(a), uy + .07 * s + .22 * s * math.sin(a)) for a in t]; low = [(ux + .36 * s - .72 * s * k, uy + .07 * s + .022 * s * abs(math.sin(k * 5 * math.pi)) ) for k in np.linspace(0, 1, 41)]
        part([top + low], umbrella, .9)


def pool(img, x, y, rx, ry, c, k, soft):
    """a soft shadow on the ground"""
    e = 3 * soft + 2; X0, Y0, X1, Y1 = (int(v) for v in (max(0, x - rx - e), max(0, y - ry - e), min(w, x + rx + e), min(h, y + ry + e)))
    if X1 - X0 < 2 or Y1 - Y0 < 2: return
    m = np.zeros((Y1 - Y0, X1 - X0), np.uint8); disc(m, x - X0, y - Y0, rx, ry); over(img[Y0:Y1, X0:X1], blur(m, soft), col(c), k)


# ---- the eight scenes: each returns (moment, exposed) in linear light ----
def road():
    """夜晚车流: from a bridge, the road goes away in a long curve; the lamps of the cars"""
    r = np.random.default_rng(4); f = 1.05 * w; hz = .40 * h; cam = 9.0
    def centre(z): return 1.5 + 16 * np.sin(np.asarray(z, float) / 95 + .15) * (np.asarray(z) / 120) - 1.0
    def at(x, y, z): z = np.asarray(z, float); return np.stack([w * .47 + f * (centre(z) + x - 1.2) / z, hz + f * (cam - y) / z], -1)
    img = gradient([(0, '#101d3c'), (.16, '#25406f'), (.28, '#6d6f93'), (.36, '#e0936a'), (.40, '#ffc27c'), (.41, '#2a2a38'), (1, '#14161f')])
    cl = smooth(.05, .9, noise(3, 700, 60, 5)) * smooth(.42, .2, YY / h); img = img * (1 - .45 * cl[..., None]) + cl[..., None] * col('#a8657a') * .25
    sky = img.copy()
    for depth, n, lo, hi, tone in ((0, 46, 18, 120, '#3f4666'), (1, 30, 26, 190, '#232a42'), (2, 14, 40, 250, '#131829')):       # the town: three rows of houses
        x = -40.
        while x < w + 40:
            bw = r.uniform(30, 95) * (1 + depth * .25); away = abs(x + bw / 2 - w * .5) / w; bh = (r.uniform(lo, hi) * (.35 + 1.5 * away)); y0 = hz + 8 + depth * 5; m = poly([(x, y0), (x, y0 - bh), (x + bw, y0 - bh), (x + bw, y0)]); over(img, m, col(tone) * r.uniform(.8, 1.2), .97)
            gx, gy = 9 + depth * 2, 12 + depth * 2; lit = r.uniform(.2, .55)
            for wy in np.arange(y0 - bh + 8, y0 - 8, gy):
                for wx in np.arange(x + 5, x + bw - 7, gx):
                    if r.random() < lit: c = col(r.choice(['#ffd596', '#ffe9c4', '#ffb866', '#cfe2ff'])) * r.uniform(.35, 1.3); img[int(wy):int(wy) + gy // 2, int(wx):int(wx) + gx // 2] += c * (.5 + .25 * depth)
            x += bw + r.uniform(0, 14)
    z = np.geomspace(6, 900, 260); ground = poly([(0, hz + 6), (w, hz + 6), (w, h), (0, h)]); g = blur(noise(9, 300, 40, 5), 2); over(img, ground, col('#0d1016') * (1 + .5 * g[..., None]) * (1.2 + 1.5 * smooth(h, hz, YY)[..., None]))
    left, right = at(-9.5, 0, z), at(9.5, 0, z); asphalt = poly(np.concatenate([left, right[::-1]])); tex = 1 + .22 * noise(12, 90, 9, 4); over(img, asphalt, (col('#2a2c33') * (1.1 + 1.4 * smooth(h * 1.05, hz, YY)[..., None])) * tex[..., None])
    for x in (-9.2, 9.2, -.25, .25): over(img, poly(np.concatenate([at(x - .09, 0, z), at(x + .09, 0, z)[::-1]])), col('#c9c4b4') * .8, .8)
    for x in (-4.6, 4.6):
        for a in np.arange(8, 260, 12): over(img, poly(np.concatenate([at(x - .08, 0, [a, a + 5]), at(x + .08, 0, [a + 5, a])])), col('#c9c4b4') * .7, .8)
    for x in (-10.4, 10.4): over(img, poly(np.concatenate([at(x, 0, z), at(x, .8, z)[::-1]])), col('#5b606c') * .5, .7)
    for side in (-1, 1):                               # street lamps, and the light under them
        for a in np.arange(16, 420, 24):
            b, t = at(side * 12.0, 0, a), at(side * 12.0, 9.2, a); m = np.zeros((h, w), np.uint8); line(m, [b, t, at(side * 9.6, 9.6, a)], max(1, .16 * f / a)); over(img, m, col('#20242c'), .9)
            p = at(side * 9.4, 9.5, a); k = f / a; pool = at(side * 7.5, 0, a); img += (np.exp(-((XX - p[0]) ** 2 + (YY - p[1]) ** 2) / (2 * (.22 * k + 1.0) ** 2)) * 9)[..., None] * col('#ffcf8e')
            if a < 200: img += (np.exp(-(((XX - pool[0]) / (4.2 * k)) ** 2 + ((YY - pool[1]) / (1.5 * k + 1)) ** 2)) * .10)[..., None] * col('#ffc27a')
    cars = []
    for lane, v in ((-6.9, -1), (-2.5, -1), (2.5, 1), (6.9, 1)):
        a = r.uniform(10, 30)
        while a < 420: cars.append((lane + r.uniform(-.4, .4), a, v * r.uniform(.8, 1.15), r.uniform(.62, .95) if r.random() < .8 else 1.5, r.choice(['#ffffff', '#fff0d2', '#dfeaff']))); a += r.uniform(18, 60) * (1 + a / 200)
    mom = img.copy()
    for x, a, v, lh, c in sorted(cars, key=lambda q: -q[1]):
        k = f / a; p, q = at(x - .95, .35, a), at(x + .95, .35, a); top = at(x, 1.5, a); m = poly([(p[0], p[1]), (p[0], (p[1] + top[1]) / 2), (p[0] + .3 * k, top[1]), (q[0] - .3 * k, top[1]), (q[0], (q[1] + top[1]) / 2), (q[0], q[1])]); over(mom, m, col('#11131a') * 1.3)
        for d in (-.72, .72):
            e = at(x + d, lh if lh < 1.2 else .9, a); s = .09 * k + .8; g = np.exp(-((XX - e[0]) ** 2 + (YY - e[1]) ** 2) / (2 * s * s)); mom += g[..., None] * (col(c) * 14 if v < 0 else col('#ff2a1a') * 7)
    exp = img.copy(); trail = np.zeros((h, w, 3), np.float32)
    for x, a, v, lh, c in cars:
        span = 150 * abs(v); za, zb = (a, a + span) if v > 0 else (max(5.5, a - span), a); z2 = np.geomspace(max(5.5, za), zb, 90); sway = x + .25 * np.sin(z2 / 37 + a)
        for d in (-.72, .72):
            pts = at(0, 0, z2); pts = np.stack([w * .47 + f * (centre(z2) + sway + d - 1.2) / z2, hz + f * (cam - lh) / z2], -1)
            for i in range(len(pts) - 1):
                t = .10 * f / z2[i]; m = trail; cv2.line(m, tuple(int(q * 16) for q in pts[i]), tuple(int(q * 16) for q in pts[i + 1]), tuple(float(q) for q in np.maximum(m[min(h - 1, max(0, int(pts[i][1]))), min(w - 1, max(0, int(pts[i][0])))], (col(c) * 2.4 if v < 0 else col('#ff2416') * 2.0))), max(1, int(round(t))), cv2.LINE_AA, SH)
    exp = exp + trail + blur(trail, 9) * .30 + blur(trail, 34) * .22
    wet = blur(trail, 5, 26) * .10; exp += wet * (asphalt[..., None] / 255.)
    return bloom(mom), bloom(exp, .10)


def fall():
    """丝绸瀑布: two steps between mossy rocks; the water is the same noise, drawn out along its way down"""
    y, x = YY / h, XX / w
    def rocks(seed, scale, crack):
        r = np.random.default_rng(seed); p = r.uniform(-.1, 1.1, (scale, 2)) * (w, h); d = np.full((h, w), 1e9, np.float32); e = d.copy(); who = np.zeros((h, w), np.int32); wx, wy = XX + 26 * noise(seed + 1, 160, 160, 4), YY * 1.35 + 26 * noise(seed + 2, 160, 160, 4)
        for i, (a, b) in enumerate(p): q = np.hypot(wx - a, wy - b * 1.35); near = q < d; e = np.where(near, d, np.minimum(e, q)); who = np.where(near, i, who); d = np.minimum(d, q)
        edge = smooth(0, crack, e - d); bump = blur(edge, 9) * 26 + 9 * noise(seed + 3, 60, 44, 6, .6) + r.uniform(0, 8, scale).astype(np.float32)[who]; gy, gx = np.gradient(blur(bump, 1.4)); return edge, gx, gy, r.uniform(.72, 1.25, scale).astype(np.float32)[who]
    edge, gx, gy, tone = rocks(21, 90, 26); n = 1 / np.sqrt(1 + gx * gx + gy * gy); lit = np.clip((-.25 * gx + .8 * -gy * -1 * -1 + .55) * n, 0, 1.4); up = smooth(.05, .55, gy)
    stone = (col('#6f6a62') * (.20 + .95 * lit[..., None])) * tone[..., None] * (.25 + .75 * edge[..., None]); moss = col('#6a7648') * (.20 + 1.15 * lit[..., None]) * (1 + .5 * noise(40, 14, 12, 3)[..., None]); mk = smooth(.25, .7, up + .35 * noise(41, 120, 90, 4) + .12) * smooth(.96, .5, y); img = stone * (1 - mk[..., None] * .8) + moss * mk[..., None] * .8
    wood = gradient([(0, '#dde3c0'), (.16, '#94a272'), (.30, '#39452f'), (1, '#1e2a1c')]) * (1 + .9 * noise(50, 70, 60, 6, .62)[..., None]).clip(.1, 3); tr = np.random.default_rng(6)
    for _ in range(26): a = tr.uniform(0, w); t = tr.uniform(5, 20); m = poly([(a, 0), (a + t, 0), (a + t * 1.1 + tr.uniform(-8, 8), h * .4), (a - t * .1, h * .4)]); over(wood, blur(m, 1.6), col('#20291a') * tr.uniform(.5, 1.6), .85)
    wood = blur(wood, 2.2); ridge = .245 + .05 * noise(52, 260, 999, 5)[0] + .10 * np.abs(np.linspace(-1, 1, w)) ** 2 * -1 + .02; img = np.where((y < ridge[None])[..., None], wood, img * smooth(-.02, .16, y - ridge[None])[..., None] * .8 + img * .2)
    lip = .245 + .012 * noise(60, 120, 999, 4)[0]; mid = .60 + .016 * noise(61, 150, 999, 4)[0]; pool = .83
    c1, h1 = .52 + .018 * np.sin(y * 9), .085 + .16 * (y - .24); c2, h2 = .47 + .02 * np.sin(y * 11 + 1), .19 + .16 * (y - .6); rough = .022 * noise(62, 60, 200, 4)
    top = smooth(.022, -.012, np.abs(x - c1) - h1 + rough) * smooth(-.006, .006, y - lip[None]) * smooth(.014, -.012, y - mid[None] - .02); low = smooth(.03, -.016, np.abs(x - c2) - h2 + rough) * smooth(-.008, .01, y - mid[None]) * smooth(.05, -.02, y - pool); mask = np.maximum(top, low)
    for a, b, s in ((.30, .05, 5), (.72, .035, 7), (.645, .02, 8)): mask = np.maximum(mask, .85 * smooth(.016, -.004, np.abs(x - a - .012 * np.sin(y * 17 + s)) - b * (.35 + .9 * smooth(.3, .85, y)) + rough * .8) * smooth(.34 + .05 * (s % 3), .40 + .05 * (s % 3), y) * smooth(pool + .03, pool - .04, y))
    bulge = smooth(.28, .85, blur(np.maximum(0, noise(64, 52, 40, 3)), 2)); hole = 1 - .55 * bulge * smooth(.5, .1, np.abs(top - .5)); mask = mask * hole
    vx = 1.1 * (x - np.where(y < .6, c1, c2)) * 2 + .10 * noise(66, 130, 60, 3); vy = np.ones_like(vx); rn = np.random.default_rng(8); fine = rn.standard_normal((h, w)).astype(np.float32); drops = blur(fine, 1.5) * 2.6 + blur(rn.standard_normal((h, w)).astype(np.float32), 4) * 5.5 + blur(rn.standard_normal((h, w)).astype(np.float32), 9) * 7
    def drawn(tex, n, step):
        s = np.zeros_like(tex); px, py = XX.copy(), YY.copy()
        for i in range(n): s += cv2.remap(tex, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); k = cv2.remap(vx, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); px -= k * step; py -= step
        return s / n
    silk = drawn(drops, 90, 3.2) * 5.2; rag = drawn(drops, 4, 2.0) * .55
    deep = blur(mask, 16); shade = .42 + .58 * smooth(.1, .95, deep); water = col('#e4eef4')
    def lay_(tex, hard): v = np.clip(.62 + .30 * tex, .08 if hard else .30, 1.35) * shade; a = mask * np.clip(.80 + (.55 if hard else .22) * tex, .12 if hard else .45, 1); return img * (1 - a[..., None]) + water * (v * 1.15)[..., None] * a[..., None]
    out = []
    for hard, tex in ((1, rag), (0, silk)):
        p = lay_(tex, hard); wy = smooth(pool - .03, pool + .02, y + .01 * noise(70, 200, 999, 3))
        rip = noise(71 + hard, 170 if hard else 420, 9 if hard else 15, 5 if hard else 3); flat = cv2.flip(p, 0); shift = int(h * (1 - 2 * pool)); mirror = np.roll(flat, int(round(2 * pool * h - h)), 0); mirror = cv2.remap(mirror, XX + rip * (26 if hard else 5), YY + rip * (20 if hard else 6), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        mirror = blur(mirror, 2 if hard else 7, 4 if hard else 22) * .55 + col('#1c2c27') * .5 + np.clip(rip if hard else rip * .35, 0, 1)[..., None] ** 2 * col('#dfe9ec') * (.55 if hard else .25); foam = np.exp(-((y - pool) / (.035 if hard else .06)) ** 2) * smooth(.42, .1, np.abs(x - .47)); fo = foam * (np.clip(.5 + .9 * noise(73, 26, 14, 4), 0, 1.3) if hard else .85)
        p = p * (1 - wy[..., None]) + mirror * wy[..., None]; p = p * (1 - .8 * fo[..., None].clip(0, 1)) + col('#e9f1f5') * .8 * fo[..., None].clip(0, 1)
        if hard:
            m = np.zeros((h, w), np.uint8); q = np.random.default_rng(12)
            for _ in range(1500): a = q.normal(.49, .15); b = q.choice([q.normal(.62, .05), q.normal(.82, .05), q.uniform(.25, .9)]); disc(m, a * w, b * h, q.uniform(.5, 2.2))
            over(p, m, col('#f4f9fc') * 1.1, .8)
        else: mist = np.exp(-(((x - .47) / .30) ** 2 + ((y - pool + .03) / .075) ** 2)); p = p * (1 - .42 * mist[..., None]) + col('#dfe9ee') * .42 * mist[..., None]
        out.append(p)
    lump = 7 * noise(80, 70, 52, 6, .62); gy, gx = np.gradient(blur(lump, 1.2)); grit = 1 + .30 * noise(84, 9, 9, 3)
    for p in out:                                      # stones in front, dark and wet
        for a, b, s, t in ((.05, 1.02, .20, 0), (.25, 1.07, .12, 1), (.93, 1.01, .21, 2), (.74, 1.08, .13, 3)):
            q = np.linspace(0, 2 * math.pi, 60); rr = s * (1 + .09 * np.sin(2 * q + t * 2) + .05 * np.sin(5 * q + t) + .03 * np.sin(9 * q + 2 * t)); m = poly(np.stack([(a + rr * np.cos(q)) * w, b * h + rr * np.sin(q) * .60 * w], -1))
            nx, ny = (XX - a * w) / (s * w), (YY - b * h) / (s * .60 * w); d = np.clip(-ny * .75 - nx * .28 - gy * .55 - gx * .30 + .10, 0, 1.3); over(p, m, (col('#77786f') * (.05 + .62 * d ** 1.5)[..., None] + col('#dfe8ee') * (.5 * smooth(.95, 1.25, d))[..., None]) * grit[..., None])
    return out


def mean(draw, n):
    s = np.zeros((h, w, 3), np.float32)
    for i in range(n): s += draw((i + .5) / n)
    return s / n


def crowd():
    """人潮里的一个人: a hall; one stands, the others walk for a quarter of a second"""
    hz = .44 * h; cx = .5 * w; img = gradient([(0, '#3c4a57'), (.44, '#9aa7ab'), (.45, '#6e757a'), (1, '#3b4047')]); f = .9 * w
    def at(x, y, z): return np.array([cx + f * x / z, hz + f * (1.9 - y) / z])
    def quad(a, b, c, d, colr, k=1.): over(img, poly([at(*a), at(*b), at(*c), at(*d)]), col(colr) if isinstance(colr, str) else colr, k)
    quad((-7, 0, 1.2), (7, 0, 1.2), (7, 0, 60), (-7, 0, 60), '#767d82'); quad((-7, 6, 1.2), (7, 6, 1.2), (7, 6, 60), (-7, 6, 60), '#56616b')
    for s in (-1, 1): quad((7 * s, 0, 1.2), (7 * s, 6, 1.2), (7 * s, 6, 60), (7 * s, 0, 60), '#8c9694' if s < 0 else '#7d8886')
    for a in np.arange(2, 60, 4):
        fade = math.exp(-a / 42); quad((-2.2, 5.98, a), (2.2, 5.98, a), (2.2, 5.98, a + 2.4), (-2.2, 5.98, a + 2.4), col('#fff6df') * (2.6 * fade + .9)); quad((-4.9, 5.98, a), (-4.2, 5.98, a), (-4.2, 5.98, a + 2.4), (-4.9, 5.98, a + 2.4), col('#fff6df') * 1.3); quad((4.2, 5.98, a), (4.9, 5.98, a), (4.9, 5.98, a + 2.4), (4.2, 5.98, a + 2.4), col('#fff6df') * 1.3)
        for s in (-1, 1): quad((6.98 * s, 0, a), (6.98 * s, 6, a), (6.98 * s, 6, a + .5), (6.98 * s, 0, a + .5), col('#4d575c'), .9); quad((6.96 * s, 1.2, a + 1.0), (6.96 * s, 3.6, a + 1.0), (6.96 * s, 3.6, a + 3.2), (6.96 * s, 1.2, a + 3.2), col(['#d8b04a', '#3f88a8', '#c4573e', '#e8e4d8', '#5d9a78'][int(a / 4) % 5]) * (1.1 * fade + .4), .95)
    quad((-7, 0, 60), (7, 0, 60), (7, 6, 60), (-7, 6, 60), col('#fdf3da') * 1.5); floor = smooth(hz + 4, h, YY); refl = blur(np.roll(cv2.flip(img, 0), int(2 * hz - h) + 0, 0), 7, 26); m = (YY > hz + 3).astype(np.float32) * (.34 * (1 - .5 * floor)); img = img * (1 - m[..., None]) + refl * m[..., None]
    for x in np.arange(-7, 7.1, 1): over(img, line(np.zeros((h, w), np.uint8), [at(x, 0, 1.6), at(x, 0, 60)], 1.4), col('#565d62'), .5)
    for a in np.geomspace(1.8, 50, 22): over(img, line(np.zeros((h, w), np.uint8), [at(-7, 0, a), at(7, 0, a)], 1.2), col('#565d62'), .4)
    r = np.random.default_rng(17); folk = []
    for i in range(34):
        z = r.choice([r.uniform(3.4, 4.6), r.uniform(5.6, 9), r.uniform(9, 20)], p=[.2, .42, .38]); way = r.choice([-1, 1]); folk.append((z, r.uniform(-1.05, 1.05) * min(5.5, .52 * z + .8), way, r.uniform(.95, 1.5), r.random(), r.choice(CLOTH), r.uniform(1.58, 1.84), r.uniform(.1, 1), r.choice(['#1b1d22', '#2a3040', '#3b3630', '#15161a']), r.choice(['#16110e', '#2c1d14', '#3d2a1c'])))
    folk.sort(key=lambda p: -p[0]); HZ = 4.75
    def shadow(p, x, z, k=.45): a = at(x, 0, z); g = f / z; pool(p, a[0], a[1] + .02 * g, .32 * g, .06 * g, '#14171b', k, .05 * g + 1)
    def draw(t, T):
        p = img.copy(); done = 0
        for z, x0, way, v, ph, c, tall, lg, leg, hair in folk + [(0,) * 10]:
            if not done and z < HZ: g = at(.04, 0, HZ); shadow(p, .04, HZ, .6); person(p, g[0], g[1], f * 1.70 / HZ, 0, '#f0b21e', legs='#22324a', still=True, long_=.9, light=1.55, bag='#7c3b22'); done = 1
            if not z: break
            x = x0 + way * v * (t - .5) * T; g = at(x, 0, z); haze = math.exp(-z / 40); q = p if z < 9 else p; shadow(q, x, z); person(q, g[0], g[1], f * tall / z, ph + v * (t - .5) * T / 1.5, c, leg, hair, way=way, light=.9 + .5 * (1 - haze), long_=lg)
        return p
    return bloom(draw(.5, 0), .05), bloom(mean(lambda t: draw(t, .62), 44), .05)


def square():
    """消失的人群: a square before a town hall at dusk; sixty-four exposures, and whoever walks is gone"""
    hz = .60 * h; img = gradient([(0, '#4d74ab'), (.28, '#9fb4cb'), (.48, '#f2cda6'), (.60, '#ffdcae'), (.61, '#a39a8c'), (1, '#6f6a63')])
    wide = noise(90, 460, 130, 6, .55, (h, w + 500))
    def clouds(t): a = wide[:, int(t * 300):int(t * 300) + w]; return smooth(.12, .95, a + .15) * smooth(.58 * h, .2 * h, YY)
    stone, dark, cx = '#cbb692', '#75644e', .5 * w; town = np.zeros((h, w, 3), np.float32); tm = np.zeros((h, w), np.uint8)
    def part(pts, c, k=1.): over(town, poly(pts), np.asarray(col(c) if isinstance(c, str) else c), k); poly(pts, tm)
    def box(x0, y0, x1, y1, c, k=1.): part([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c, k)
    u = w / 100; base = hz + 2
    for s in (-1, 1):                                  # wings, with their rows of windows
        a, b = (cx - 46 * u, cx - 15 * u) if s < 0 else (cx + 15 * u, cx + 46 * u); box(a, base - 17 * u, b, base, col(stone) * (.95 if s < 0 else .78)); box(a - .6 * u, base - 18 * u, b + .6 * u, base - 16.9 * u, col(stone) * 1.1); box(a - .3 * u, base - 9.2 * u, b + .3 * u, base - 8.5 * u, col(stone) * 1.05); part([(a, base - 18 * u), (b, base - 18 * u), (b - 1.6 * u, base - 21 * u), (a + 1.6 * u, base - 21 * u)], '#4c5560')
        for i in range(9):
            x = a + (i + .5) * (b - a) / 9; box(x - .85 * u, base - 15.3 * u, x + .85 * u, base - 11 * u, col('#ffd58c') * 1.1 if (i * 7 + s) % 3 == 0 else '#3b4148'); q = [(x - 1.0 * u, base), (x - 1.0 * u, base - 5.2 * u)] + [(x - 1.0 * u * math.cos(t), base - 5.2 * u - 1.1 * u * math.sin(t)) for t in np.linspace(0, math.pi, 14)] + [(x + 1.0 * u, base)]; part(q, col('#ffbf6e') * (.95 if i % 2 else .7)); part([(p0 * .0 + x + (p0 - x) * .7, base - (base - p1) * .9) for p0, p1 in q], col('#5d4529'), .8)
    box(cx - 15 * u, base - 21 * u, cx + 15 * u, base, col(stone) * .9); part([(cx - 16.4 * u, base - 21 * u), (cx + 16.4 * u, base - 21 * u), (cx, base - 27.5 * u)], col(stone) * 1.16); part([(cx - 12.6 * u, base - 21.8 * u), (cx + 12.6 * u, base - 21.8 * u), (cx, base - 26.5 * u)], col(stone) * .8); box(cx - 16.2 * u, base - 21.9 * u, cx + 16.2 * u, base - 19.8 * u, col(stone) * 1.12)
    box(cx - 13.4 * u, base - 19.4 * u, cx + 13.4 * u, base - 1, '#4a3d2e')
    for i in range(7): x = cx + (i - 3) * 4.3 * u; k = np.linspace(.72, 1.25, 1); [box(x + d * u, base - 19.4 * u, x + (d + .3) * u, base - 1.2 * u, col(stone) * (1.3 - 1.1 * abs(d + .55) ** 1.2)) for d in np.arange(-1.05, .95, .28)]; box(x - 1.45 * u, base - 20 * u, x + 1.45 * u, base - 19 * u, col(stone) * 1.2); box(x - 1.5 * u, base - 1.5 * u, x + 1.5 * u, base, col(stone) * 1.05)
    for i in range(6): x = cx + (i - 2.5) * 4.3 * u; box(x - 1.0 * u, base - 8 * u, x + 1.0 * u, base - .5 * u, col('#ffb75c') * (1.1 if i in (2, 3) else .5)); box(x - .8 * u, base - 16 * u, x + .8 * u, base - 11 * u, col('#ffcf8a') * .55)
    box(cx - 4.2 * u, base - 38 * u, cx + 4.2 * u, base - 25.4 * u, col(stone) * .95); box(cx + 1.6 * u, base - 38 * u, cx + 4.2 * u, base - 25.6 * u, col(stone) * .7); box(cx - 4.9 * u, base - 39 * u, cx + 4.9 * u, base - 37.7 * u, col(stone) * 1.15); part([(cx - 4.4 * u, base - 39 * u), (cx + 4.4 * u, base - 39 * u), (cx + .5 * u, base - 47 * u), (cx - .5 * u, base - 47 * u)], '#4c6a62'); box(cx - .12 * u, base - 50 * u, cx + .12 * u, base - 46.8 * u, '#3b4148')
    m = disc(np.zeros((h, w), np.uint8), cx, base - 33 * u, 2.5 * u); over(town, m, col('#fff2cf') * 1.3); m = np.zeros((h, w), np.uint8); line(m, [(cx, base - 33 * u), (cx + .1 * u, base - 35 * u)], 3); line(m, [(cx, base - 33 * u), (cx + 1.3 * u, base - 32.4 * u)], 3); over(town, m, col('#2c2a26'))
    for i in range(4): box(cx - (17 + 1.1 * i) * u, base + i * .55 * u, cx + (17 + 1.1 * i) * u, base + (i + 1) * .55 * u, col(stone) * (1.05 - .12 * (i % 2)))
    town *= (1 + .10 * noise(95, 60, 40, 5))[..., None]; f = .8 * w
    def at(x, z): return cx + f * x / z, hz + f * 1.75 / z
    ground = img.copy(); over(ground, poly([(0, hz), (w, hz), (w, h), (0, h)]), (gradient([(0, '#b9a78e'), (.60, '#c2ae92'), (1, '#77716a')]) * (1 + .16 * noise(97, 120, 16, 5))[..., None]))
    for x in np.arange(-16, 16.1, 1.6): over(ground, line(np.zeros((h, w), np.uint8), [at(x, 2), at(x, 90)], 1.6), col('#6b635a'), .42)
    for z in np.geomspace(2.3, 60, 22): over(ground, line(np.zeros((h, w), np.uint8), [(0, at(0, z)[1]), (w, at(0, z)[1])], 1.5), col('#6b635a'), .35)
    lamp = np.zeros((h, w, 3), np.float32)
    def scene(t):
        c = clouds(t)[..., None]; p = ground * 1; sky = (YY < hz)[..., None]; p = np.where(sky, p * (1 - .62 * c) + (col('#f3dccb') * .9 + gradient([(0, '#5d6f8d'), (.6, '#ffc08a'), (1, '#ffc08a')]) * .5) * .62 * c, p); a = tm[..., None] / 255.; p = p * (1 - a) + town * a
        re = np.roll(cv2.flip(p, 0), int(round(2 * hz - h + 8)), 0); k = (.20 * smooth(hz + 2, hz + 12, YY) * smooth(h * 1.02, hz, YY))[..., None]; return p * (1 - k) + blur(re, 4, 16) * k
    r = np.random.default_rng(23); folk = []
    for i in range(46): z = r.choice([r.uniform(3.6, 6), r.uniform(6, 12), r.uniform(12, 32)], p=[.17, .40, .43]); folk.append((z, r.uniform(-1, 1) * .62 * z, r.choice([-1, 1]), r.uniform(.9, 1.5), r.random(), r.choice(CLOTH + ['#b5402f', '#d9d2c2', '#3f6f8c', '#c99a3a']), r.uniform(1.55, 1.85), r.uniform(.1, 1), r.choice(['#1b1d22', '#2a3040', '#3b3630']), r.choice(['#16110e', '#2c1d14'])))
    folk.sort(key=lambda p: -p[0])
    seen = {}
    def draw(t, T, who):
        q = int(t * 12); p = seen.setdefault(q, scene(q / 12) if q not in seen else None).copy()
        for z, x0, way, v, ph, c, tall, lg, leg, hair in who:
            span = .66 * z * 2 + 2; x = (x0 + way * v * t * T + span / 2) % span - span / 2; gx, gy = at(x, z); g = f / z; pool(p, gx + .5 * g, gy + .01 * g, .62 * g, .05 * g, '#3c3832', .5, .03 * g + 1); person(p, gx, gy, f * tall / z, ph + v * t * T / 1.5, c, leg, hair, way=way, light=1.15, long_=lg)
        return p
    return bloom(draw(0, 0, folk), .05), bloom(mean(lambda t: draw(t, 64, folk), 64), .05)


def pan():
    """追焦: the camera goes along with the rider; what stands still is drawn across"""
    r = np.random.default_rng(41); wide = w + 900; street = np.zeros((h, wide, 3), np.float32); street[:] = col('#b9c3c9'); gy = int(.70 * h)
    def box(x0, y0, x1, y1, c): street[max(0, int(y0)):int(y1), max(0, int(x0)):int(x1)] = np.asarray(col(c) if isinstance(c, str) else c)
    x = 0
    while x < wide:
        bw = r.uniform(150, 290); c = col(r.choice(['#b5654a', '#d8c39a', '#5f7f86', '#c98f4e', '#8f9a82', '#ad4a3f', '#e3dccb', '#466079'])) * .9; box(x, 0, x + bw, gy, c)
        for fx in np.arange(x + 18, x + bw - 40, 56):
            for fy in (20, 150): box(fx - 4, fy - 4, fx + 38, fy + 84, c * 1.35); box(fx, fy, fx + 34, fy + 80, col(r.choice(['#2e3a44', '#3c4c58', '#ffd79a'], p=[.5, .35, .15]))); box(fx + 16, fy, fx + 19, fy + 80, c * 1.35)
        sy = gy - 250; box(x + 6, sy, x + bw - 6, gy, '#26292c'); box(x + 16, sy + 56, x + bw - 16, gy - 26, col(r.choice(['#ffdf9f', '#ffe9c8', '#cfe3e8'])) * r.uniform(.8, 1.5)); aw = r.choice(['#c23b2e', '#2f6d5c', '#e0a22e', '#2f4a78', '#e9e2d2'])
        for i, sx in enumerate(np.arange(x + 6, x + bw - 6, 20)): box(sx, sy + 10, min(sx + 20, x + bw - 6), sy + 54, aw if i % 2 else '#efe8da')
        for _ in range(7): q = r.uniform(x + 20, x + bw - 40); box(q, gy - r.uniform(60, 120), q + r.uniform(8, 26), gy - 28, r.choice(['#8f3f2f', '#3a5a4a', '#e6dcc8', '#c9992f', '#2b3440']))
        x += bw
    pave = np.linspace(0, 1, h - gy)[:, None, None]; street[gy:] = col('#8b8a86') * (1 - .35 * pave); street[gy + 46:gy + 58] = col('#c9c6be'); street[gy + 58:] = col('#4a4c50') * (1.15 - .25 * np.linspace(0, 1, h - gy - 58)[:, None, None]); street[gy + 58:] *= (1 + .18 * noise(44, 26, 10, 4, .6, (h - gy - 58, wide)))[..., None]
    for lx in np.arange(60, wide, 330): box(lx, 0, lx + 9, gy + 40, '#1f2326'); cv2.circle(street, (int(lx + 4), 60), 17, tuple(float(q) for q in col('#fff3d6') * 3.2), -1, cv2.LINE_AA)
    for tx in np.arange(200, wide, 470):
        box(tx, gy - 260, tx + 12, gy + 36, '#3b2e24')
        for _ in range(70): cv2.circle(street, (int(tx + r.normal(6, 46)), int(gy - 320 + r.normal(0, 46))), int(r.uniform(8, 20)), tuple(float(q) for q in col(r.choice(['#54732f', '#6f8f3c', '#3d5a28', '#8fae4e'])) * r.uniform(.7, 1.3)), -1, cv2.LINE_AA)
    street = blur(street, 1.1); move = 210
    def back(off): return street[:, 300 + int(off):300 + int(off) + w].copy()
    still_, gone = back(move / 2), np.mean([back(o) for o in np.arange(0, move, 2)], 0).astype(np.float32); X, Y = .47 * w, .895 * h; R = .118 * h * 1.0
    def rider(p, turn, n=1, sp=0.):
        a, b = (X - 1.62 * R, Y - R), (X + 1.62 * R, Y - R); m = np.zeros((h, w), np.uint8); disc(m, X, Y + 5, 2.9 * R, .13 * R); over(p, blur(m, 9, 4), col('#17181a'), .62)
        for q in (a, b):
            rim = np.zeros((h, w), np.uint8); cv2.circle(rim, (int(q[0] * 16), int(q[1] * 16)), int(R * 16), 255, 8, cv2.LINE_AA, 4); over(p, rim, col('#16181b')); rim[:] = 0; cv2.circle(rim, (int(q[0] * 16), int(q[1] * 16)), int((R - 7) * 16), 255, 3, cv2.LINE_AA, 4); over(p, rim, col('#b9bfc4'))
            k = np.zeros((h, w), np.float32)
            for j in range(n):
                s = np.zeros((h, w), np.uint8)
                for i in range(14): t = turn + sp * j / max(1, n) + i * math.pi / 7; line(s, [q, (q[0] + (R - 8) * math.cos(t), q[1] + (R - 8) * math.sin(t))], 1)
                k += s
            over(p, (k / n).astype(np.uint8), col('#d5dadd'), .9)
        bb, seat, head = (X - .30 * R, Y - .98 * R), (X - .62 * R, Y - 2.22 * R), (X + 1.02 * R, Y - 2.30 * R); fr = np.zeros((h, w), np.uint8)
        for l in ((a, bb), (a, seat), (bb, seat), (bb, head), ((seat[0] + .03 * R, seat[1] + .2 * R), head), (head, b)): line(fr, l, 9)
        line(fr, [seat, (seat[0] - .06 * R, seat[1] - .22 * R)], 7); line(fr, [head, (head[0] - .06 * R, head[1] - .3 * R), (head[0] + .28 * R, head[1] - .34 * R), (head[0] + .36 * R, head[1] - .12 * R)], 7); over(p, fr, col('#d23b2a') * 1.25); s = np.zeros((h, w), np.uint8); line(s, [(seat[0] - .3 * R, seat[1] - .24 * R), (seat[0] + .24 * R, seat[1] - .24 * R)], 12); over(p, s, col('#15171a')); m = disc(np.zeros((h, w), np.uint8), *bb, .17 * R); over(p, m, col('#2a2d30'))
        hip, sho, hand = (seat[0] - .02 * R, seat[1] - .40 * R), (X + .28 * R, Y - 3.72 * R), (head[0] + .26 * R, head[1] - .36 * R)
        def limb(j, k, l1, l2, out): d = math.hypot(k[0] - j[0], k[1] - j[1]); d = min(d, l1 + l2 - 1); t = math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)); g = math.atan2(k[1] - j[1], k[0] - j[0]) + out * t; return j[0] + l1 * math.cos(g), j[1] + l1 * math.sin(g)
        for side, dark in ((math.pi, .62), (0, 1)):
            t = .5 + side; foot = (bb[0] + .34 * R * math.cos(t), bb[1] + .34 * R * math.sin(t)); kn = limb(hip, (foot[0] - .04 * R, foot[1] - .12 * R), .98 * R, .98 * R, -1); l = np.zeros((h, w), np.uint8); line(l, [bb, foot], 7); over(p, l, col('#8d9296') * dark); l[:] = 0; line(l, [hip, kn], .38 * R); line(l, [kn, (foot[0] - .05 * R, foot[1] - .14 * R)], .27 * R); over(p, l, col('#2b3a55') * 1.3 * dark); l[:] = 0; poly([(foot[0] - .22 * R, foot[1] - .02 * R), (foot[0] + .28 * R, foot[1] + .02 * R), (foot[0] + .22 * R, foot[1] - .14 * R), (foot[0] - .08 * R, foot[1] - .24 * R), (foot[0] - .2 * R, foot[1] - .2 * R)], l); over(p, l, col('#efece4') * dark)
        t = poly([(hip[0] - .24 * R, hip[1] + .12 * R), (hip[0] + .28 * R, hip[1] + .16 * R), (sho[0] + .24 * R, sho[1] + .22 * R), (sho[0] + .16 * R, sho[1] - .12 * R), (sho[0] - .22 * R, sho[1] - .08 * R), (hip[0] - .22 * R, hip[1] - .5 * R)]); sh = (.72 + .5 * smooth(hip[0] + .8 * R, hip[0] - .5 * R, XX - .25 * YY + .25 * hip[1]))[..., None]; over(p, blur(t, .8), col('#f1b52c') * 1.15 * sh); m = poly([(hip[0] - .30 * R, hip[1] - .30 * R), (hip[0] + .02 * R, hip[1] - .52 * R), (sho[0] - .20 * R, sho[1] + .06 * R), (sho[0] - .42 * R, sho[1] - .04 * R), (sho[0] - .92 * R, sho[1] + .62 * R)]); over(p, blur(m, 2), col('#25505a') * 1.25)
        el = limb((sho[0] + .04 * R, sho[1] + .1 * R), hand, .78 * R, .74 * R, 1); l = np.zeros((h, w), np.uint8); line(l, [(sho[0] + .04 * R, sho[1] + .1 * R), el, hand], .22 * R); over(p, l, col('#d99a1c') * 1.1); m = disc(np.zeros((h, w), np.uint8), *hand, .11 * R); over(p, m, col('#c08d6c'))
        hd = (sho[0] + .34 * R, sho[1] - .46 * R); l = np.zeros((h, w), np.uint8); line(l, [(sho[0] + .06 * R, sho[1]), hd], .22 * R); over(p, l, col('#b98a6a') * .8); over(p, disc(np.zeros((h, w), np.uint8), *hd, .25 * R, .31 * R, 10), col('#c79a7a')); hm = np.zeros((h, w), np.uint8); cv2.ellipse(hm, (int((hd[0] - .03 * R) * 16), int((hd[1] - .07 * R) * 16)), (int(.37 * R * 16), int(.31 * R * 16)), 12, 175, 368, 255, -1, cv2.LINE_AA, 4); over(p, hm, col('#f4f1ea') * 1.15)
        return p
    return rider(still_, .2), bloom(rider(gone, .2, 16, .9), .04)


def stars():
    """星轨: two hours of the northern sky over a tent"""
    r = np.random.default_rng(55); sky = gradient([(0, '#0b1530'), (.45, '#1a2c55'), (.72, '#3a4a70'), (.80, '#6d6277'), (1, '#2b2a33')]) * .62; band = np.exp(-((XX * .55 + YY - .74 * h) / (.17 * h)) ** 2); sky += (band * np.clip(.55 + .55 * noise(56, 130, 110, 6, .6), 0, 2))[..., None] * col('#8b93b8') * .10; px, py = .60 * w, .30 * h
    n = 1500; rad = np.sqrt(r.uniform(0, 1, n)) * 1.05 * w; ang = r.uniform(0, 2 * math.pi, n); mag = r.pareto(1.7, n) * .16 + .07; mag = np.minimum(mag, 2.6); tint = np.array([col(c) for c in r.choice(['#ffffff', '#bcd0ff', '#ffe0b8', '#ffc894', '#dbe6ff'], n)])
    def splat(a, b, m_, c, s):
        out = np.zeros((h, w, 3), np.float32); x0, y0 = np.floor(a).astype(int), np.floor(b).astype(int); fx, fy = a - x0, b - y0
        for dx, dy, k in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            ok = (x0 + dx >= 0) & (x0 + dx < w) & (y0 + dy >= 0) & (y0 + dy < h); np.add.at(out, (y0[ok] + dy, x0[ok] + dx), c[ok] * (m_ * k)[ok, None])
        return blur(out, s) * (2 * math.pi * s * s)
    one = splat(px + rad * np.cos(ang), py + rad * np.sin(ang), np.minimum(mag, 1.5) * 1.6, tint, 1.35); acc = np.zeros((h, w, 3), np.float32); arc = math.radians(31)
    for i in range(len(rad)):
        k = float(mag[i]); pts = [(px + rad[i] * math.cos(ang[i] + arc * t), py + rad[i] * math.sin(ang[i] + arc * t)) for t in np.linspace(0, 1, 28)]
        m = np.zeros((h, w), np.uint8) if k > 1e9 else None; cv2.polylines(acc, [np.round(np.array(pts) * 16).astype(np.int32)], False, tuple(float(q) for q in np.maximum(tint[i] * min(1.3, k * 1.25 + .05), 0)), 2 if k > .6 else 1, cv2.LINE_AA, 4)
    out = []
    for light, s in ((one, 0), (acc, 1)):
        p = sky + light + blur(light, 5) * .25
        for d, (lev, amp, c, sd) in enumerate(((.74, .10, '#26304a', 61), (.82, .085, '#151b2b', 62), (.90, .05, '#0a0d15', 63))):
            ridge = lev * h - amp * h * (noise(sd, 300 - 60 * d, 999, 6, .5)[0] + .25); m = (smooth(-1.2, 1.2, YY - ridge[None]) * 255).astype(np.uint8); over(p, m, col(c) * (1 + .6 * smooth(0, 90, YY - ridge[None])[..., None]))
        rt = np.random.default_rng(64)
        for _ in range(34):
            x = rt.choice([rt.uniform(-10, .30 * w), rt.uniform(.72 * w, w + 10)]); t = rt.uniform(50, 130); y = .93 * h + rt.uniform(0, 30); m = np.zeros((h, w), np.uint8)
            for j in range(9): k = j / 9; hw = t * .20 * (1 - k * .9) * (1 + .15 * (j % 2)); yy = y - t * k; poly([(x - hw, yy), (x + hw, yy), (x, yy - t * .24)], m)
            over(p, m, col('#05070b'))
        over(p, poly([(0, .945 * h), (w, .925 * h), (w, h), (0, h)]), col('#0a0c10')); tx, ty, q = .44 * w, .945 * h, .085 * w; glow = np.exp(-(((XX - tx) / (1.9 * q)) ** 2 + ((YY - ty) / (.7 * q)) ** 2)); p += glow[..., None] * col('#ff9a3c') * .16
        tent = poly([(tx - q, ty), (tx - .12 * q, ty - .78 * q), (tx + .10 * q, ty - .78 * q), (tx + 1.05 * q, ty)]); over(p, tent, col('#ff8a2a') * (1.55 * np.exp(-(((XX - tx - 4) / (.62 * q)) ** 2 + ((YY - ty + .2 * q) / (.5 * q)) ** 2)) + .32)[..., None]); dr = poly([(tx - .26 * q, ty), (tx, ty - .66 * q), (tx + .24 * q, ty)]); over(p, dr, col('#ffd08a') * 1.5, .75); m = np.zeros((h, w), np.uint8); line(m, [(tx - .0 * q, ty - .78 * q), (tx - .03 * q, ty)], 3); line(m, [(tx - 1.0 * q, ty), (tx - .12 * q, ty - .78 * q), (tx + .10 * q, ty - .78 * q), (tx + 1.05 * q, ty)], 3); over(p, m, col('#8a3c10'), .9); out.append(p)
    return out


def torch():
    """光绘: a lamp goes round and round in the dark; whoever swings it stays a shadow"""
    hz = .73 * h; base = gradient([(0, '#0a0f1e'), (.5, '#141b2e'), (.72, '#26303f'), (.74, '#10151d'), (1, '#07090d')]) * .55; cl = smooth(-.1, 1, noise(71, 500, 120, 5)) * smooth(hz, 0, YY); base += cl[..., None] * col('#3d4a66') * .10; r = np.random.default_rng(72)
    for lev, amp, c, sd in ((.70, .05, '#0b101a', 73), (.735, .02, '#05070b', 74)): ridge = lev * h - amp * h * (noise(sd, 260, 999, 6)[0] + .2); over(base, (smooth(-1.2, 1.2, YY - ridge[None]) * smooth(hz + 3, hz, YY) * 255).astype(np.uint8), col(c))
    for _ in range(26): x = r.uniform(0, w); base += (np.exp(-((XX - x) ** 2 + (YY - hz + 9) ** 2) / 6.))[..., None] * col(r.choice(['#ffcf8a', '#ff9a4a', '#cfe0ff'])) * r.uniform(.3, 1.6)
    cx, cy, R = .5 * w, .455 * h, .262 * h; light = np.zeros((h, w, 3), np.float32); n = 46
    for i in range(n):
        ph = math.pi * i / n; t = np.linspace(0, 2 * math.pi, 120); k = 1 + .012 * math.sin(i * 2.4); x = cx + R * k * np.cos(t) * math.cos(ph) + 2.2 * math.sin(i * 1.7); y = cy + R * k * np.sin(t) + 2.0 * math.cos(i * 2.9); z = np.cos(t) * math.sin(ph)
        for j in range(119): v = .55 + .45 * z[j]; a = light; q = a[min(h - 1, int(y[j])), min(w - 1, int(x[j]))] if 0 <= int(y[j]) < h else 0; cv2.line(a, (int(x[j] * 16), int(y[j] * 16)), (int(x[j + 1] * 16), int(y[j + 1] * 16)), tuple(float(c) for c in np.minimum(q * .5 + col('#ff9d2e') * (1.0 + 1.3 * v), 5)), 2, cv2.LINE_AA, 4)
    sp = np.zeros((h, w, 3), np.float32)               # sparks that fly off and fall
    for _ in range(420):
        a = r.uniform(0, 2 * math.pi); x, y = cx + R * math.cos(a), cy + R * math.sin(a); s = r.choice([-1, 1]); v = min(6.5, r.gamma(2.2, 1.2)); vx, vy = -math.sin(a) * s * v + r.normal(0, .5), math.cos(a) * s * v + r.normal(0, .5); pts = []
        for _ in range(int(r.uniform(6, 26))):
            pts.append((x, y)); x += vx; y += vy; vy += .30; vx *= .96
            if y > hz + .16 * h: break
        if len(pts) > 1: cv2.polylines(sp, [np.round(np.array(pts) * 16).astype(np.int32)], False, tuple(float(q) for q in col('#ffb24a') * r.uniform(.25, 1.5)), 1, cv2.LINE_AA, 4)
    def world(l, amb):
        p = base + col('#ff8a2a') * (amb * np.exp(-(((XX - cx) / (.36 * w)) ** 2 + ((YY - hz) / (.30 * h)) ** 2)))[..., None] * .16 + l + blur(l, 7) * .35 + blur(l, 30) * .35
        rip = noise(76, 150, 7, 4); m = np.roll(cv2.flip(p, 0), int(round(2 * hz - h)), 0); m = cv2.remap(m, XX + rip * (3 + 9 * smooth(hz, h, YY)), YY + rip * 5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); a = smooth(hz - 1, hz + 1, YY)[..., None]; return p * (1 - a) + (blur(m, 1.2, 4) * .50 + col('#0c1016') * .2) * a
    def body(p, arm): person(p, cx, hz + 12, .335 * h, 0, '#07080b', '#050608', '#050505', '#050505', still=True, long_=.35, light=.6); m = np.zeros((h, w), np.uint8); a = (cx + .026 * h, hz - .222 * h); line(m, [a, (a[0] + .045 * h, a[1] - .012 * h), (a[0] + .075 * h, a[1] - .060 * h)], 7); line(m, [(a[0] + .075 * h, a[1] - .060 * h), arm], 1); over(p, m, col('#050608')); return p
    e = (cx + R * math.cos(-.75), cy + R * math.sin(-.75)); dot = (np.exp(-((XX - e[0]) ** 2 + (YY - e[1]) ** 2) / (2 * 4.6 ** 2)) * 16)[..., None] * col('#ffb24a')
    return body(world(dot, .25), e), body(world(light + sp, 1.7), (cx + .12 * h, hz - .30 * h))


def zoom():
    """变焦爆炸: a street of signs; half of the time still, then the ring is turned"""
    r = np.random.default_rng(81); cx, cy = .5 * w, .50 * h; f = .62 * w; img = gradient([(0, '#0a1022'), (.45, '#1d2340'), (.52, '#2a2433'), (1, '#0f1016')]) * .8
    def at(x, y, z): return cx + f * x / z, cy + f * (1.7 - y) / z
    def quad(s, y0, y1, z0, z1, c, k=1., x=6.): over(img, poly([at(s * x, y0, z0), at(s * x, y1, z0), at(s * x, y1, z1), at(s * x, y0, z1)]), np.asarray(col(c) if isinstance(c, str) else c), k)
    over(img, poly([at(-6, 0, 1.5), at(6, 0, 1.5), at(6, 0, 80), at(-6, 0, 80)]), col('#23242c') * (1 + .25 * noise(82, 40, 10, 4))[..., None])
    m = poly([(cx - 26, cy + 20), (cx + 26, cy + 20), (cx + 17, cy - 190), (cx - 17, cy - 190)]); over(img, m, col('#30406a') * 1.2)
    for i in range(15): y = cy - 182 + i * 13; over(img, poly([(cx - 15 - i * .6, y), (cx + 15 + i * .6, y), (cx + 15 + i * .6, y + 5), (cx - 15 - i * .6, y + 5)]), col('#ffe2a0' if i % 3 else '#9fd0ff') * 2.0)
    over(img, line(np.zeros((h, w), np.uint8), [(cx, cy - 190), (cx, cy - 238)], 4), col('#ff5a4a') * 2); NEON = ['#ff3b5c', '#ffb52e', '#36d6e8', '#ff6a2a', '#8be04e', '#ff4fb0', '#ffd9a0', '#5a86ff']
    for s in (-1, 1):
        z = 60.
        while z > 1.9:
            d = z * r.uniform(.14, .24); z0 = z - d; quad(s, 0, r.uniform(9, 20), z0, z, col('#1c2030') * r.uniform(.7, 1.4))
            for fl in range(1, 6):
                for k in np.linspace(.12, .78, 4): 
                    if r.random() < .45: quad(s, fl * 2.9 + .6, fl * 2.9 + 1.9, z0 + d * k, z0 + d * (k + .13), col(r.choice(['#ffdca0', '#ffc46e', '#cfe2ff'])) * r.uniform(.4, 1.3))
            quad(s, .3, 2.7, z0 + d * .1, z0 + d * .9, col(r.choice(['#e8a95a', '#d9b071', '#c98a4a', '#8fb0b8'])) * r.uniform(.25, .75)); z = z0
        for z in np.geomspace(2.6, 40, 13):
            c = col(r.choice(NEON)) * r.uniform(.7, 1.2); y = r.uniform(3.2, 7.5); tall = r.uniform(1.2, 3.4); out = r.uniform(.9, 1.7); a, b, e, g = at(s * 6, y, z), at(s * (6 - out), y, z), at(s * (6 - out), y + tall, z), at(s * 6, y + tall, z); over(img, poly([a, b, e, g]), c * .30); n = max(1, int(tall / .8))
            for i in range(n): u0, u1 = (i + .18) / n, (i + .82) / n; p = lambda q, v: (a[0] + (b[0] - a[0]) * q, a[1] + (g[1] - a[1]) * v); over(img, poly([p(.2, u0), p(.8, u0), p(.8, u1), p(.2, u1)]), c * 1.9 + .12, .95)
    for i in range(40): z = 2.6 * 1.085 ** i; y = 7.5 + .7 * math.sin(i); [over(img, disc(np.zeros((h, w), np.uint8), *at(x, y - .35 * (1 - (x / 5) ** 2) * 2, z), max(1.2, .07 * f / z)), col('#ffe3a8') * 4) for x in np.linspace(-5, 5, 7)] if i % 5 == 0 else None
    wet = np.roll(cv2.flip(img, 0), int(round(2 * (cy + 24) - h)), 0); a = smooth(cy + 20, cy + 60, YY)[..., None]; img = img * (1 - .55 * a) + blur(wet, 4, 24) * .55 * a
    g = np.random.default_rng(83)
    for i in range(9): z = g.uniform(5, 22); x = g.uniform(-3.4, 3.4); q = at(x, 0, z); person(img, q[0], q[1], f * 1.7 / z, g.random(), '#14161d', '#0c0d11', way=g.choice([-1, 1]), light=1.2)
    img = bloom(img, .10); s = np.zeros_like(img); n = 90
    for i in range(n): k = 1 + 1.15 * (i / n) ** 1.15; M = np.float32([[k, 0, cx * (1 - k)], [0, k, cy * (1 - k)]]); s += cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return img, img * .34 + s / n * .95


SCENES = {'road': (road, 1.15, 1.0), 'fall': (fall, 1.15, 1.1), 'crowd': (crowd, .95, .95), 'square': (square, .85, .85), 'pan': (pan, .9, .95), 'stars': (stars, 1.5, 1.35), 'torch': (torch, 1.3, 1.15), 'zoom': (zoom, .95, 1.15)}
def render(name):
    draw, a, b = SCENES[name]; m, e = draw(); return finish(m, a, .010, 1), finish(e, b, .004, 2)


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for n in sys.argv[2:] or SCENES:
        for i, p in enumerate(render(n)): cv2.imencode('.png', p[..., ::-1])[1].tofile(str(out / f'{n}-{i}.png'))
