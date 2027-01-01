"""The five small things that look out of the pockets of the bag, drawn for every theme in the craft of that theme. Each one is the plain picture of its page:
a picture, a camera, a film camera or a clapperboard, a screen, a label with an i.
Every thing is a relief: outlines (distances, in points of the display) laid one on the other with a height, a rounded edge and a stuff, and then one light from the upper left.
python things.py : writes things.png, 8 rows (lime, leather, nylon, dots, satin, straw, cake, red) of 5 pictures, 132 x 124 each, for bags.py."""
import pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import cv2
import numpy as np
from PIL import Image
W, H, S = 132, 124, 4
Y0, X0 = np.mgrid[0:H * S, 0:W * S].astype(np.float32) / S + .5 / S
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
def noise(s, seed): a = blur(np.random.default_rng(seed).normal(0, 1, X0.shape).astype(np.float32), s); return a / a.std()
def norm(v): v = np.array(v, np.float32); return v / np.linalg.norm(v)
# ---- stuffs: colour, gloss 0..1, metal, grain and how much of it
def M(c, g=.25, metal=0, grain='', n=0.): return dict(c=rgb(c), g=g, m=metal, t=grain, n=n)
def grain(kind, seed):
    if kind == 'leather': a = noise(2.6, seed); b = noise(4.2, seed + 1); return -np.exp(-(a / .34) ** 2) * .8 - np.exp(-(b / .3) ** 2) * .5 + noise(1., seed + 2) * .12
    if kind == 'felt': return noise(.9, seed) * .7 + noise(4, seed + 1) * .4
    if kind == 'biscuit': a = noise(3.2, seed); return noise(9, seed + 1) * .7 + np.where(a < -1.5, (a + 1.5) * 1.6, 0) + noise(1.3, seed + 2) * .16
    if kind == 'icing': return noise(13, seed) * .9
    if kind == 'rubber': return noise(1.1, seed) * .2
    if kind == 'paper': return noise(1.4, seed) * .25 + noise(6, seed + 1) * .2
    if kind == 'linen': return (np.sin(X0 * 5.2 + noise(8, seed) * .5) + np.sin(Y0 * 5.2 + noise(8, seed + 1) * .5)) * .5
    if kind == 'wood': return np.sin((Y0 + noise(30, seed) * 1.5) * 3.1 + noise(9, seed + 1) * .6) * .5
    return 0
L = norm((-.5, -.72, .86)); HALF = norm(L + np.array([0, 0, 1]))
def env(up, side):                                            # a light box above and to the left, a dark line at eye height, a pale floor
    return .30 + .62 * np.clip((up + .1) / .9, 0, 1) + 1.15 * np.exp(-((up - .42) / .17) ** 2) * np.clip(.75 - side * .8, .15, 1) - .20 * np.exp(-((up + .1) / .12) ** 2) + .25 * np.clip(-up, 0, 1)
class Relief:
    def __init__(s, wobble=0., seed=1, slack=6.):
        s.X = X0 + noise(slack * S, seed) * wobble if wobble else X0; s.Y = Y0 + noise(slack * S, seed + 9) * wobble if wobble else Y0; z = X0.shape; s.h = np.zeros(z, np.float32); s.a = np.zeros(z, np.float32); s.c = np.zeros(z + (3,), np.float32); s.g = np.zeros(z, np.float32); s.m = np.zeros(z, np.float32); s.bump = np.zeros(z, np.float32); s.seed = seed * 31
    # outlines: below nought is inside
    def box(s, cx, cy, w, h, r=0., turn=0., at=None):
        x, y = s.X - cx, s.Y - cy
        if turn: t = np.deg2rad(turn); px, py = at or (0, 0); x, y = s.X - px, s.Y - py; x, y = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t); x -= cx; y -= cy
        s.u, s.v = x, y; qx, qy = abs(x) - w / 2 + r, abs(y) - h / 2 + r; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    def disc(s, cx, cy, r, ry=None):
        if ry: k = np.hypot((s.X - cx) / r, (s.Y - cy) / ry); return (k - 1) * min(r, ry)
        return np.hypot(s.X - cx, s.Y - cy) - r
    def line(s, pts, r):
        d = np.full(X0.shape, 1e3, np.float32)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            px, py, ex, ey = s.X - ax, s.Y - ay, bx - ax, by - ay; t = np.clip((px * ex + py * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, np.hypot(px - ex * t, py - ey * t))
        return d - r
    def poly(s, pts, r=0.):
        d = np.full(X0.shape, 1e9, np.float32); sg = np.ones(X0.shape, np.float32); n = len(pts)
        for i in range(n):
            (ax, ay), (bx, by) = pts[i], pts[i - 1]; ex, ey = bx - ax, by - ay; wx, wy = s.X - ax, s.Y - ay; t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
            c1, c2, c3 = s.Y >= ay, s.Y < by, ex * wy > ey * wx; sg = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -sg, sg)
        return sg * np.sqrt(d) - r
    def scallop(s, d, pitch=8., deep=1.6):                    # a wavy edge
        gy, gx = np.gradient(blur(d.astype(np.float32), 5), 1 / S); t = s.X * gy - s.Y * gx; return d + deep * (1 - abs(np.sin(t * np.pi / pitch)) * 1.6)
    def add(s, d, mat, h=3., edge=2.5, shape='round', sink=0, flat=1):
        cov = np.clip(.5 - d * S, 0, 1).astype(np.float32); ins = cov > .6
        if not ins.any(): return s
        z = float(np.median(s.h[ins & (s.a > .5)])) if flat and (ins & (s.a > .5)).any() else 0.; base = z if flat else s.h; t = np.clip(-d / max(edge, .05), 0, 1)
        p = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) if shape == 'round' else t if shape == 'cut' else np.sqrt(np.clip(-d / max(1e-3, float(-d.min())), 0, 1)) if shape == 'dome' else t * t * (3 - 2 * t)
        new = base + (h * p if not sink else -h * p); s.h = s.h * (1 - cov) + new * cov; s.a = np.maximum(s.a, cov); s.c = s.c * (1 - cov[..., None]) + mat['c'] * cov[..., None]
        s.g = s.g * (1 - cov) + mat['g'] * cov; s.m = s.m * (1 - cov) + mat['m'] * cov; s.seed += 7; b = grain(mat['t'], s.seed) * mat['n'] if mat['t'] else 0; s.bump = s.bump * (1 - cov) + b * cov; return s
    def stitch(s, d, mat, inset=4., long=5., gap=3., thick=.95, h=1.1):
        gy, gx = np.gradient(blur(d.astype(np.float32), 2), 1 / S); t = s.X * gy - s.Y * gx; p = long + gap; u = (t % p) - p / 2; v = d + inset; q = np.hypot(np.maximum(abs(u) - long / 2 + thick, 0), v) - thick
        g = np.hypot(np.maximum(abs(u) - long / 2, 0), v) - thick * 1.7; c = np.clip(.5 - g * S, 0, 1); s.h -= blur(c.astype(np.float32), 3) * .7; return s.add(q, mat, h, thick, flat=0)
    def light(s, warm=(1., .985, .96), amb=.50, dif=.78, cast=1.):
        hh = blur(s.h, 1.1); z = hh + blur(s.bump, .8); gy, gx = np.gradient(z * 1., 1 / S); n = np.dstack([-gx, -gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
        shade = np.zeros(X0.shape, np.float32)
        for k in range(1, 15):                                # what stands higher on the way to the light
            dx, dy = L[0] / L[2] * k * .75, L[1] / L[2] * k * .75; t = np.float32([[1, 0, -dx * S], [0, 1, -dy * S]]); o = cv2.warpAffine(hh, t, (W * S, H * S), borderValue=0); shade = np.maximum(shade, np.clip((o - hh - k * .75) / 1.6, 0, 1) * (1 - k / 18))
        shade = blur(shade, 2.2) * .62 * cast; ao = np.clip((blur(s.h, 3.2 * S) - s.h) * .055, 0, .34) * s.a; nl = np.clip(n @ L, 0, 1) / L[2]
        lin = s.c ** 2.2; lit = (amb * (1 - ao * 1.4) * (.82 + .30 * -n[..., 1]) + dif * nl * (1 - shade))[..., None] * np.array(warm); r = 2 * n[..., 2:] * n - np.array([0, 0, 1]); e = env(-r[..., 1] + (.30 - Y0 / H * .42) * s.m, r[..., 0] + (X0 / W - .5) * .5 * s.m) * (1 - ao) * (1 - shade * .5)
        nh = np.clip(n @ HALF, 0, 1); spec = (.03 + .85 * s.g ** 2) * nh ** (6 + 420 * s.g ** 3) * (1 - shade); coat = s.g[..., None] * (.05 + .55 * (1 - n[..., 2:]) ** 2) * e[..., None]
        rough = lin * lit + spec[..., None] + coat; metal = lin * (e * (.62 + .85 * s.g) + .26 * nl)[..., None] + (spec * .8)[..., None] * (.4 + .6 * s.c); o = rough * (1 - s.m[..., None]) + metal * s.m[..., None]
        o = np.clip(o, 0, None); o = o / (1 + np.maximum(o - .82, 0) * .55); o = np.clip(o, 0, 1) ** (1 / 2.2); a = np.clip(s.a, 0, 1); q = np.dstack([o * a[..., None], a]); q = cv2.resize(q.astype(np.float32), (W, H), interpolation=cv2.INTER_AREA); al = q[..., 3:]
        return np.dstack([np.where(al > .004, q[..., :3] / np.maximum(al, .004), 0), al]).clip(0, 1) * 255
# ================================================================ the crafts
LIME, INK, PAPER = '#D2F53A', '#232624', '#F3F1EA'
def hills(r, x0, x1, y0, y1, far, near, sun, h=1.2, edge=1.2, cut=None, s=(.70, .30, .11), fm=None):
    """a landscape between x0 and x1, y0 and y1, cut off at the window"""
    w, k = x1 - x0, y1 - y0; P = lambda *p: [(x0 + w * a, y0 + k * b) for a, b in p]; c = (lambda d: np.maximum(d, cut)) if cut is not None else lambda d: d
    r.add(c(r.disc(x0 + w * s[0], y0 + k * s[1], w * s[2])), sun, h * 1.2, edge * 1.6); r.add(c(r.poly(P((-.1, 1.1), (-.1, .72), (.14, .52), (.32, .66), (.56, .42), (.80, .64), (1.1, .50), (1.1, 1.1)), .6)), far, h, edge); r.add(c(r.poly(P((-.1, 1.2), (-.1, .92), (.22, .62), (.42, .84), (.56, .74), (.86, 1.02), (1.1, .84), (1.1, 1.2)), .6)), near, h, edge)
def eye(r, x, y, k, rim, barrel, glass, ring=None, shine='#B9CBE8'):
    """a lens seen from the front; k = its half width"""
    r.add(r.disc(x, y, k), rim, 3.4, 2.2); r.add(r.disc(x, y, k - 3.2), barrel, 1.6, 1.2, sink=1)
    if ring: r.add(np.maximum(r.disc(x, y, k - 4.4), -r.disc(x, y, k - 6.6)), ring, .8, .8)
    r.add(r.disc(x, y, k - 8.4), glass, 2.4, 9, 'dome', flat=0); q = r.disc(x - k * .20, y - k * .24, k * .20, k * .13); cov = np.clip(.5 - q * S / 3, 0, 1)[..., None] * .75; r.c = r.c * (1 - cov) + rgb(shine) * cov; q = r.disc(x + k * .22, y + k * .24, k * .08); cov = np.clip(.5 - q * S / 3, 0, 1)[..., None] * .4; r.c = r.c * (1 - cov) + rgb(shine) * cov
def letter(r, x, y, k, dot, stem, h=1.6, edge=1.4, sink=0):   # an i, k = half its stem
    r.add(r.disc(x, y, k * 1.35), dot, h, edge, sink=sink); r.add(r.box(x, y + k * 1.9 + 15, k * 2, 29, k * .55), stem, h, edge, sink=sink)
def tag(r, w=76, top=16, r_=5.): a = w / 2; return r.poly([(66 - a + 17, top + r_), (66 + a - 17, top + r_), (66 + a - r_, top + 21), (66 + a - r_, 140), (66 - a + r_, 140), (66 - a + r_, top + 21)], r_)
GLASS = M('#141B2C', .92)
def lime(i):                                                  # painted metal and glass, one lime part on each
    r = Relief(seed=i + 1); body, face, pale, acc, dark = M('#232625', .46), M('#151716', .34), M('#DCDFDA', .35), M(LIME, .45), M('#151716', .5)
    if i == 0:
        r.add(r.box(66, 60, 114, 94, 5), pale, 3.2, 2.2); win = r.box(66, 54, 100, 72, 2); r.add(win, M('#6E7671', .5), 1.2, .9, sink=1); hills(r, 16, 116, 18, 90, M('#3F4642', .4), M('#242826', .4), acc, 1., 1., win + .6)
    if i == 1:
        r.add(np.minimum(r.box(66, 74, 116, 84, 11), r.poly([(44, 36), (51, 16), (81, 16), (88, 36)], 3)), body, 5, 4); r.add(r.box(66, 78, 117, 50, 2), face, .8, .8, sink=1); r.add(r.box(27, 31, 17, 7, 3), acc, 2.4, 1.6); r.add(r.box(106, 46, 11, 8, 2), pale, 1, .8); eye(r, 66, 66, 30, M('#4A4F4B', .6), dark, GLASS, acc)
    if i == 2:
        clap(r, body, face, pale, M('#1E2120', .4), acc, 3., 2.)
    if i == 3:
        r.add(r.box(66, 64, 118, 96, 8), body, 4, 3); r.add(r.box(66, 60, 104, 76, 3), M('#171A19', .85), 1.4, 1., sink=1); frame_(r, 66, 60, 76, 46, pale, acc)
    if i == 4:
        r.add(loop(r, 1.5), acc, 2.4, 1.5); d = tag(r); r.add(d, body, 3.6, 2.6); r.add(r.disc(66, 29, 6.4), pale, 1.4, 1.2); hole(r, 66, 29, 3.4); letter(r, 66, 50, 4.6, acc, pale)
    return r.light()
def loop(r, t): return np.maximum(abs(r.disc(66, 15, 9.5, 12.5)) - t, r.Y - 24)
def hole(r, x, y, k): d = r.disc(x, y, k); r.a *= 1 - np.clip(.5 - d * S, 0, 1); r.h *= 1 - np.clip(.5 - d * S, 0, 1)
def frill(r, cx, cy, w, h, k):                                # the edge of a butter biscuit
    d = r.box(cx, cy, w, h, 4); nx, ny = round(w / (k * 1.9)), round(h / (k * 1.9))
    for j in range(nx + 1):
        for b in (-1, 1): d = np.minimum(d, r.disc(cx - w / 2 + w * j / nx, cy + b * h / 2, k))
    for j in range(1, ny):
        for a in (-1, 1): d = np.minimum(d, r.disc(cx + a * w / 2, cy - h / 2 + h * j / ny, k))
    return d
def frame_(r, x, y, w, h, line, acc, t=1.5, n=13, centre=1):                # the marks of a finder
    for a in (-1, 1):
        for b in (-1, 1): r.add(r.line([(x + a * w / 2, y + b * (h / 2 - n * .8)), (x + a * w / 2, y + b * h / 2), (x + a * (w / 2 - n), y + b * h / 2)], t), line, .7, .7)
    if centre: r.add(r.box(x, y, 17, 13, 2), acc, .9, .8); r.add(r.box(x, y, 12, 8, 1), M('#171A19', .6), .5, .5, sink=1)
def bars(r, x, y, w, h, cols, cut, g=.5):                     # the colours that a screen is tested with
    k = w / len(cols)
    for j, c in enumerate(cols): r.add(np.maximum(r.box(x - w / 2 + k * (j + .5), y, k + .3, h, 0), cut), M(c, g), .25, .3)
def clap(r, body, face, pale, dark, acc, h=3., edge=2., r_=4., stripes=True, play=True, soft=.8):
    r.add(r.box(66, 86, 110, 78, r_), body, h, edge); r.add(r.box(66, 88, 100, 68, max(1, r_ - 2)), face, .8, .8, sink=1)
    low = r.box(66, 43, 112, 15, r_ * .7); r.add(low, pale, h * .8, edge)
    def cut(lo, u, d): return np.maximum(abs(((u + d * v_) % 27) - 13.5) - 6.7, lo + 1.)
    v_ = .55; r.box(66, 43, 112, 15, 0); u, v = r.u, r.v; r.add(np.maximum(abs(((u - v * .75) % 28) - 14) - 7, low + .9), dark, .5, soft)
    up = r.box(56, -9.5, 112, 15, r_ * .7, -11, (10, 36)); u, v = r.u, r.v; r.add(up, pale, h, edge); r.add(np.maximum(abs(((u + v * .75) % 28) - 14) - 7, up + .9), dark, .5, soft); r.add(r.disc(17, 33, 3.2), acc, 1.8, 1.8)
    if play: r.add(r.poly([(57, 60), (57, 84), (79, 72)], 2.), acc, 1.6, 1.4)
def reels(r, body, face, rim, hub, acc, glass, h=4., edge=3., n=5, dark=None):
    for cx, cy, k in ((42, 32, 24), (87, 29, 27)):
        r.add(r.disc(cx, cy, k), rim, h, edge); r.add(r.disc(cx, cy, k - 3.4), face, 1., 1., sink=1); r.add(r.disc(cx, cy, k * .24), hub, 1.8, 1.6)
        for j in range(n): t = j * 2 * np.pi / n + .5 + cx; r.add(r.disc(cx + np.cos(t) * k * .55, cy + np.sin(t) * k * .55, k * .17), dark or M('#1A1512', .2), 1.4, 1., sink=1)
    r.add(r.poly([(98, 72), (126, 62), (126, 100), (98, 90)], 2), rim, h, edge); r.add(r.box(58, 92, 92, 72, 9), body, h + 1.5, edge + .5); return r
def tele(r, body, screen, cols, rim, knob, ant, h=5., edge=4., tips=None, legs=0):
    for bx in (40, 92): r.add(r.line([(66, 30), (bx, 5)], 1.35), ant, 2, 1.3); r.add(r.disc(bx, 5, 3.4), tips or ant, 3, 3, 'dome')
    r.add(r.box(66, 72, 112, 88, 15), body, h, edge); r.add(r.box(55, 68, 74, 62, 12), rim, 1.5, 1.4); win = r.box(55, 68, 67, 55, 9.5); r.add(win, screen, 1.1, 1.1, sink=1); bars(r, 55, 68, 67, 55, cols, win + .7)
    for ky in (50, 69): r.add(r.disc(106, ky, 6), knob, 3, 2.4)
def leather(i):                                               # hide, brass and paper
    hide, dark, br, cream, thread = M('#A9552F', .30, 0, 'leather', .55), M('#3A2117', .30, 0, 'leather', .5), M('#F0BE62', .78, 1), M('#F1E3C8', .18, 0, 'paper', .5), M('#F6E7CB', .2)
    r = Relief(seed=i + 11)
    if i == 0:
        d = r.scallop(r.box(66, 60, 114, 94, 2), 5.2, .8); r.add(d, M('#FBF5E8', .25, 0, 'paper', .35), 2., 1.); win = r.box(66, 55, 98, 70, 1); r.add(win, M('#A8C7D6', .35), .7, .6, sink=1); hills(r, 17, 115, 20, 90, M('#7D8E74', .3), M('#4E5A3C', .3), M('#F4C25A', .35), .5, .6, win + .4)
        for x, a in ((9, 1), (123, -1)): r.add(r.poly([(x, 13), (x + a * 25, 13), (x, 38)], 1.6), hide, 2.4, 1.6)
    if i == 1:
        r.add(r.box(66, 76, 118, 92, 13), br, 4.5, 3.4); d = r.box(66, 84, 118, 62, 2); r.add(np.maximum(d, r.box(66, 76, 117, 91, 13)), hide, 1.2, 1.); r.add(r.box(30, 26, 19, 8, 3.5), br, 3, 2); r.add(r.box(98, 41, 22, 11, 2.5), M('#1F2A33', .9), 1, .8, sink=1); r.add(r.box(62, 41, 12, 9, 2), M('#1F2A33', .9), 1, .8, sink=1); eye(r, 66, 71, 28, br, M('#2A1B14', .5), GLASS, None)
    if i == 2: reels(r, hide, M('#D9A24C', .6, 1), br, br, br, GLASS); d = r.box(58, 92, 92, 72, 9); r.stitch(d, thread, 5); r.add(r.disc(58, 88, 13), br, 2, 1.8); r.add(r.poly([(54, 80), (54, 96), (67, 88)], 1.2), dark, 1, .8)
    if i == 3: tele(r, hide, M('#201A17', .9), ['#E9DCC0', '#DDB257', '#8FB0A8', '#7B9763', '#C4633C', '#4B3A52'], br, br, br); r.stitch(r.box(66, 72, 112, 88, 15), thread, 4.2, 5, 3)
    if i == 4:
        r.add(loop(r, 2.6), dark, 3, 2.4); d = tag(r, 78); r.add(d, hide, 4, 2.8); r.stitch(d, thread, 5); r.add(r.disc(66, 30, 7), br, 1.8, 1.6); hole(r, 66, 30, 3.5); letter(r, 66, 52, 4.8, br, br, 2.)
    return r.light()
def nylon(i):                                                 # soft rubber patches
    a, b, c, o, w = M('#4A4E50', .34, 0, 'rubber', .3), M('#26282A', .30, 0, 'rubber', .3), M('#9BA0A1', .34, 0, 'rubber', .3), M('#F0862B', .42, 0, 'rubber', .2), M('#ECEDEA', .36, 0, 'rubber', .2); r = Relief(seed=i + 21)
    if i == 0: d = r.box(66, 61, 116, 98, 13); r.add(d, b, 4, 3); win = r.box(66, 61, 104, 86, 8); r.add(win, c, 1.2, 1.2, sink=1); hills(r, 14, 118, 20, 96, a, b, o, 1.8, 1.8, win + .8); 
    if i == 1:
        body = np.minimum(r.box(66, 76, 118, 90, 13), r.poly([(44, 36), (50, 17), (82, 17), (88, 36)], 5)); r.add(body, b, 4, 3); r.add(body + 5, a, 1.8, 1.8); r.add(r.box(27, 31, 18, 9, 4), o, 3, 2.4); r.add(r.box(106, 46, 12, 8, 3), w, 1.6, 1.6)
        for k, m, z in ((31, b, 2.6), (26, c, 1.6), (20, b, 1.4), (13, o, 1.6), (6.5, b, 1.4)): r.add(r.disc(66, 68, k), m, z, 1.8)
        r.add(r.disc(58, 60, 3.4), w, 1.2, 1.4)
    if i == 2: clap(r, b, a, w, b, o, 4., 2.8, 7, soft=1.2)
    if i == 3:
        r.add(r.box(66, 65, 120, 100, 14), b, 4, 3); r.add(r.box(66, 62, 104, 78, 8), a, 1.4, 1.4, sink=1)
        for x in (-1, 1):
            for y in (-1, 1): r.add(r.line([(66 + x * 40, 62 + y * 13), (66 + x * 40, 62 + y * 25), (66 + x * 26, 62 + y * 25)], 2.5), w, 1.7, 1.7)
        r.add(r.disc(66, 62, 10), o, 2, 2); r.add(r.disc(66, 62, 4.4), b, 1.3, 1.2)
    if i == 4:
        r.add(loop(r, 2.9), o, 3.4, 2.7); d = tag(r, 82, 14, 9); r.add(d, b, 4, 3); r.add(d + 5, a, 1.7, 1.7); r.add(r.disc(66, 31, 8), b, 1.6, 1.6); hole(r, 66, 31, 3.8); letter(r, 66, 54, 5.4, o, w, 2, 2)
    return r.light()
def satin(i):                                                 # enamel in rose gold, and pearls
    g, rose, blush, cream, wine, pearl = M('#F7CBA6', .84, 1), M('#D98C9B', .80), M('#F2C6C6', .78), M('#FBF0E6', .78), M('#8E3A52', .78), M('#FBF3EC', .80); r = Relief(seed=i + 31)
    def beads(pts, k=3.3):
        for x, y in pts: r.add(r.disc(x, y, k), pearl, k * 1.1, k, 'dome')
    if i == 0:
        d = r.disc(66, 66, 55, 60); r.add(d, g, 4, 3); win = r.disc(66, 66, 45, 50); r.add(win, M('#F6DFD6', .8), 1.4, 1.2, sink=1); hills(r, 20, 112, 24, 100, rose, wine, cream, .9, .9, win + .5); beads([(66 + np.cos(t) * 50, 66 + np.sin(t) * 55) for t in np.linspace(0, 2 * np.pi, 41)[:-1]], 3.)
    if i == 1:
        r.add(r.box(66, 76, 116, 90, 17), g, 5, 4); r.add(r.box(66, 76, 109, 83, 14), blush, 1.2, 1.2, sink=1); r.add(r.box(66, 42, 109, 2.2, 0), g, 1.2, 1); beads([(28, 27)], 6.5); r.add(r.box(99, 35, 18, 8, 3), cream, 1, .9); eye(r, 66, 70, 28, g, M('#5B2A38', .7), M('#3A1D33', .95), None, '#F6CBD6'); beads([(66 + np.cos(t) * 31, 70 + np.sin(t) * 31) for t in np.linspace(0, 2 * np.pi, 25)[:-1]], 2.5)
    if i == 2: reels(r, blush, cream, g, g, g, GLASS, dark=rose); d = r.box(58, 92, 92, 72, 9); r.add(np.maximum(d, -(d + 3)), g, 1., 1.); r.add(r.poly([(52, 78), (52, 96), (68, 87)], 2), g, 2, 1.6)
    if i == 3: tele(r, blush, M('#4A2634', .9), ['#FBF0E6', '#EBB98F', '#F2C6C6', '#D98C9B', '#B25A74', '#6E2E46'], g, g, g, tips=pearl)
    if i == 4:
        r.add(tag(r, 78, 14, 7), g, 4, 3); r.add(tag(r, 78, 14, 7) + 3.6, cream, 1., 1., sink=1); r.add(r.disc(66, 31, 6.6), g, 1.6, 1.4); hole(r, 66, 31, 3.2)
        for a in (-1, 1): r.add(r.poly([(66, 15), (66 + a * 27, 3), (66 + a * 29, 25)], 3.), rose, 4, 4)
        r.add(r.disc(66, 15, 6), rose, 4.5, 4); letter(r, 66, 54, 5, pearl, g, 2.4, 2.2)
    return r.light(warm=(1., .97, .95), amb=.56)
def straw(i):                                                 # felt, sewn on by hand, with wood and buttons
    blue, sky, cream, yel, green, red, wood, th = (M(c, .08, 0, 'felt', .20) for c in ('#4F7FB4', '#A9CBE6', '#F7EFDD', '#F0C04A', '#7FA56B', '#D0574B', '#C99A5E', '#FFFFFF')); wood = M('#CF9F63', .34, 0, 'wood', .22); dk = M('#2E5480', .1); wt = M('#FFFDF6', .12); r = Relief(.34, i + 41, 9.)
    if i == 0:
        r.add(r.box(66, 8, 14, 11, 2), M('#E2B65A', .7, 1), 3, 2); r.add(r.disc(66, 66, 56), wood, 4.5, 3.4); win = r.disc(66, 66, 48.5); r.add(win, M('#DDEBF3', .06, 0, 'linen', .28), 2., 1.4, sink=1); hills(r, 17, 115, 24, 100, green, blue, yel, 1.8, 1.5, win + .5)
        for k in range(8): t = k * np.pi / 4; cx, cy = 17 + 98 * .70, 24 + 76 * .30; r.add(r.line([(cx + np.cos(t) * 13.5, cy + np.sin(t) * 13.5), (cx + np.cos(t) * 17.5, cy + np.sin(t) * 17.5)], .9), M('#E39B2E', .1), 1, .9)
    if i == 1:
        d = np.minimum(r.box(66, 77, 116, 90, 15), r.box(66, 29, 40, 22, 6)); r.add(d, blue, 4, 3.2); r.stitch(r.box(66, 77, 116, 90, 15), wt, 4.4, 4.6, 3.4); r.add(r.box(27, 30, 18, 10, 4), red, 3, 2.4); r.add(r.box(103, 47, 14, 10, 3), cream, 1.6, 1.4); r.add(r.disc(66, 71, 31), cream, 2.2, 1.8); r.add(r.disc(66, 71, 23), wood, 3.4, 2.4); r.add(r.disc(66, 71, 17), wood, 1.2, 1.2, sink=1)
        for a in (-1, 1):
            for b in (-1, 1): r.add(r.disc(66 + a * 5, 71 + b * 5, 2.5), M('#5B3B20', .1), 2, 1., sink=1)
        for a in (-1, 1): r.add(r.line([(66 - 5, 71 + 5 * a), (66 + 5, 71 + 5 * a)], 1.1), dk, 1.4, 1)
    if i == 2: clap(r, sky, cream, cream, red, red, 3.6, 2.8, 6, soft=1.); r.stitch(r.box(66, 86, 110, 78, 6), dk, 3.4, 4.4, 3.2, .8)
    if i == 3: tele(r, yel, M('#DDEBF3', .1), ['#F7EFDD', '#F0C04A', '#A9CBE6', '#7FA56B', '#D0574B', '#4F7FB4'], wood, red, wood, 4.5, 3.6, tips=red); r.stitch(r.box(66, 72, 112, 88, 15), wt, 4.2, 4.6, 3.4)
    if i == 4:
        r.add(loop(r, 1.9), M('#B98A4E', .15, 0, 'felt', .3), 3, 1.8); d = tag(r, 80, 15, 6); r.add(d, cream, 3.4, 2.6); r.stitch(d, dk, 4.6, 4.6, 3.4); r.add(r.disc(66, 31, 7), red, 1.8, 1.6); hole(r, 66, 31, 3.3); letter(r, 66, 54, 5.2, red, blue, 2, 1.8)
    return r.light(amb=.56, dif=.72)
def cake(i):                                                  # biscuits with royal icing
    bis, wh, pink, mint, lemon, choc, lilac, cherry = M('#D89A55', .16, 0, 'biscuit', .55), *(M(c, .55, 0, 'icing', .30) for c in ('#FFF9F0', '#F6A9B8', '#A9D6B4', '#FBD668', '#5B3222', '#BDA7DE', '#D92C43')); r = Relief(.42, i + 51, 8.); P = dict(h=2.6, edge=2.8)
    if i == 0: r.add(frill(r, 66, 62, 112, 96, 5.4), bis, 6, 5); r.add(r.box(66, 62, 104, 88, 9), wh, **P); win = r.box(66, 62, 94, 78, 6); r.add(win, M('#BFE3EE', .55, 0, 'icing', .3), 1., 1.2, sink=1); hills(r, 19, 113, 24, 98, mint, lilac, lemon, 2.2, 2.4, win + 1.)
    if i == 1:
        d = np.minimum(r.box(66, 77, 120, 94, 18), r.box(66, 29, 44, 26, 9)); r.add(d, bis, 6, 5); r.add(d + 6, pink, **P); r.add(r.box(27, 41, 15, 8, 4), cherry, 2.4, 2.4); r.add(r.disc(105, 50, 5), lemon, 2.4, 2.6); r.add(r.disc(66, 72, 30), wh, 3, 3); r.add(r.disc(66, 72, 23), choc, 2.2, 2.6); r.add(r.disc(66, 72, 13), M('#8A5038', .6, 0, 'icing', .3), 2, 3); r.add(r.disc(58, 64, 3.6, 2.6), wh, 1.4, 1.6)
    if i == 2: r.add(r.box(66, 88, 120, 88, 11), bis, 5, 4); r.add(r.box(56, -9.5, 120, 23, 6, -11, (10, 36)), bis, 5, 4); clap(r, choc, choc, wh, pink, lemon, 2.4, 2.6, 7, soft=1.6)
    if i == 3: tele(r, bis, wh, ['#FFF9F0', '#FBD668', '#A9D6B4', '#BFE3EE', '#F6A9B8', '#BDA7DE'], wh, cherry, M('#FFF9F0', .5), 6, 5, tips=cherry)
    if i == 4:
        r.add(loop(r, 2.4), cherry, 3.4, 2.4); d = tag(r, 84, 13, 9); r.add(d, bis, 6, 4.6); r.add(d + 6, wh, **P); r.add(r.disc(66, 32, 7.5), pink, 1.8, 2); hole(r, 66, 32, 3.4); letter(r, 66, 56, 5.6, cherry, choc, 2.6, 2.8)
        for x, y, c in ((44, 52, pink), (88, 60, mint), (46, 78, lemon), (87, 84, lilac), (48, 97, mint)): r.add(r.disc(x, y, 2.4), c, 2, 2.2)
    return r.light(amb=.56, dif=.74)
def red(i):                                                   # bright chrome, black hide, one red point
    ch, hide, blk, rd, wh = M('#ECEBE7', .80, 1), M('#2A2827', .34, 0, 'leather', .5), M('#191817', .5), M('#E2242C', .78), M('#F2F0EB', .3); r = Relief(seed=i + 61)
    if i == 0: r.add(r.box(66, 60, 116, 96, 4), ch, 3.4, 2.4); win = r.box(66, 57, 102, 78, 2); r.add(win, M('#EDEBE6', .5), 1.3, 1., sink=1); hills(r, 15, 117, 18, 94, M('#8C8985', .4), blk, rd, .9, .9, win + .5)
    if i == 1:
        r.add(r.box(66, 76, 120, 92, 15), ch, 4.6, 3.4); d = r.box(66, 86, 124, 62, 0); r.add(np.maximum(d, r.box(66, 76, 119, 91, 15)), hide, .8, .8); r.add(r.box(28, 27, 17, 8, 3.5), ch, 3, 2); r.add(r.box(99, 42, 21, 11, 2.5), M('#1D2B38', .92), 1, .8, sink=1); r.add(r.box(66, 41, 13, 8, 1.5), M('#1D2B38', .92), 1, .8, sink=1); r.add(r.box(40, 41, 9, 7, 1.5), M('#1D2B38', .92), 1, .8, sink=1); eye(r, 66, 74, 27, ch, blk, GLASS); r.add(r.disc(104, 64, 5.4), rd, 1.8, 1.8)
    if i == 2: reels(r, hide, M('#3A3837', .5), ch, ch, ch, GLASS, dark=M('#0E0D0D', .2)); r.add(r.box(58, 64, 92, 9, 2), ch, 1.2, 1.1); r.add(r.disc(58, 84, 7.5), rd, 2, 1.8)
    if i == 3: r.add(r.box(66, 65, 120, 100, 9), ch, 4, 3); r.add(r.box(66, 62, 106, 80, 4), M('#131313', .88), 1.4, 1.1, sink=1); frame_(r, 66, 61, 80, 50, wh, rd, 1.3, 14, 0); r.add(r.disc(66, 61, 6.5), rd, 1.6, 1.6)
    if i == 4:
        r.add(loop(r, 1.6), ch, 2.6, 1.6); d = tag(r, 78); r.add(d, hide, 4, 2.8); r.stitch(d, M('#D2222A', .3), 5); r.add(r.disc(66, 30, 7), ch, 1.8, 1.6); hole(r, 66, 30, 3.5); letter(r, 66, 52, 4.8, rd, ch, 1.8)
    return r.light(amb=.52)
B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
def dots(i):                                                  # drawn with points of 3: a bright rim, light as a grid, one burning colour
    n = (H // 3, W // 3); r = Relief(seed=i + 71); g = lambda v: M('#%02X%02X%02X' % ((round(v * 255),) * 3), 0); fire = None; col = {0: '#FFB04D', 1: '#FFA24A', 2: '#FF4A35', 3: '#63E58A', 4: '#FFB35C'}[i]
    lay = []                                                  # [outline, light inside (or a picture of it), coloured]
    if i == 0:
        o = r.box(66, 60, 114, 94, 3); win = r.box(66, 57, 99, 76, 0); lay = [(o, 0, 0), (win, np.clip((Y0 - 20) / 130, 0, .5), 0), (np.maximum(r.disc(88, 42, 11), win), 1, 1), (np.maximum(r.poly([(10, 110), (10, 76), (44, 46), (62, 66), (82, 50), (124, 84), (124, 110)]), win), np.clip(.95 - (Y0 - 46) / 52, .05, .8), 0)]
    if i == 1: o = np.minimum(r.box(66, 76, 117, 90, 9), r.poly([(44, 34), (51, 16), (81, 16), (88, 34)], 2)); lay = [(o, np.clip((96 - Y0) / 260, .03, .2), 0), (r.box(27, 31, 15, 6, 0), 1, 0), (r.box(105, 47, 12, 9, 0), 1, 1), (r.disc(66, 67, 31), .0, 0), (r.disc(66, 67, 23), np.clip(.8 - np.hypot(X0 - 58, Y0 - 58) / 30, .06, .9), 0), (r.disc(66, 67, 9), 1, 1)]
    if i == 2:
        lay = [(r.disc(42, 33, 24), .25, 0), (r.disc(87, 30, 27), .25, 0)] + [(r.disc(cx + np.cos(t) * k * .55, cy + np.sin(t) * k * .55, k * .2), 0, 0) for cx, cy, k in ((42, 33, 24), (87, 30, 27)) for t in np.arange(5) * 2 * np.pi / 5 + .6] + [(r.poly([(100, 76), (126, 64), (126, 104), (100, 92)], 0), .5, 0), (r.box(57, 96, 93, 74, 5), np.clip((110 - Y0) / 200, .03, .25), 0), (r.disc(57, 82, 8), 1, 1)]
    if i == 3:
        lay = [(r.line([(66, 26), (42, 3)], 1.5), 1, 0), (r.line([(66, 26), (90, 3)], 1.5), 1, 0), (r.box(66, 72, 117, 94, 7), 0, 0), (r.box(66, 70, 99, 72, 2), np.clip(.34 - np.hypot(X0 - 66, Y0 - 70) / 190, .03, .4), 0), (r.disc(66, 70, 10), 1, 1)]
        for a in (-1, 1):
            for b in (-1, 1): lay.append((r.line([(66 + a * 36, 70 + b * 12), (66 + a * 36, 70 + b * 24), (66 + a * 22, 70 + b * 24)], 1.6), 1, 0))
    if i == 4: lay = [(loop(r, 1.5), 1, 0), (tag(r, 82, 15, 3), np.clip((Y0 - 20) / 420, .02, .2), 0), (r.disc(66, 30, 7), 0, 0), (r.disc(66, 51, 7), 1, 1), (r.box(66, 82, 11, 38, 0), 1, 0)]
    small = lambda a: cv2.resize((a * np.ones(X0.shape)).astype(np.float32), n[::-1], interpolation=cv2.INTER_AREA); out = np.zeros(n + (4,), np.float32)
    for d, v, c in lay:
        q = small(d); inside = q <= 0; rim = inside & (q > -3); light = small(v); on = (np.tile(B4, (n[0] // 4 + 1, n[1] // 4 + 1))[:n[0], :n[1]] < light) & inside; full = not isinstance(v, np.ndarray) and v in (0, 1)
        out[inside] = [14, 15, 22, 255]; ink = rgb(col) * 255 if c else np.array([233, 234, 244], np.float32); out[on] = [*ink, 255]
        if not (c and full): out[rim] = [*(ink if c else np.array([233, 234, 244], np.float32)), 255]
    return np.kron(out, np.ones((3, 3, 1)))[:H, :W]
CRAFT = [lime, leather, nylon, dots, satin, straw, cake, red]
def one(a): k, i = a; o = np.zeros((H, W, 4), np.float32); q = CRAFT[k](i); o[:q.shape[0], :q.shape[1]] = q; return o
if __name__ == '__main__':
    which = [int(c) for c in sys.argv[1]] if len(sys.argv) > 1 else range(8); here = pathlib.Path(__file__).parent; f = here / 'things.png'; sheet = np.asarray(Image.open(f)).copy() if f.exists() else np.zeros((8 * H, 5 * W, 4), np.uint8); jobs = [(k, i) for k in which for i in range(5)]
    with ProcessPoolExecutor(8) as ex:
        for (k, i), a in zip(jobs, ex.map(one, jobs)): sheet[k * H:k * H + H, i * W:i * W + W] = a.clip(0, 255).round().astype(np.uint8)
    Image.fromarray(sheet, 'RGBA').save(f)
