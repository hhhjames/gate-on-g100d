"""The eight bags of the second level, 960 x 640, made from the pictures of the app GATE (its first page: a bag with five pockets and a key).
The app's folder is only read. For every theme: front = the bag from its edge to the lower end of the display, things = what looks out of its five
pockets (things.png, see things.py), key = the strap, ribbon or eclair that carries the value, charm = the part of it that is taken hold of.
python bags.py <out folder> : writes them as pictures to look at."""
import base64, io, os, pathlib, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw
APP = pathlib.Path(os.environ.get('GATE_APP') or pathlib.Path(__file__).resolve().parents[4] / 'lumix x') / 'app/src/main/assets/bag'      # the sources of the app are not public
K = 999 / 1440                                                # five pockets of 192 points each across the display
#      paper, front, things                                   the order of the page: lime, leather, nylon, dots, satin, straw, cake, red
WHICH = [('nylon', None), ('leather', 'mist'), ('nylon', 'stone'), None, ('satin', 'blush'), ('straw', 'gingham'), ('cake', 'pistachio'), ('leather', 'mist')]
SLANT = [-4, 2, 3, -2, 5]; TW, TH_ = 132, 124                 # picture, camera, film, screen, label: things.py draws them for every theme
rgb = lambda c: np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
load = lambda n: Image.open(APP / f'{n}_day.webp').convert('RGBA')
arr = lambda im: np.asarray(im, float)
img = lambda a: Image.fromarray(a.clip(0, 255).round().astype(np.uint8), 'RGBA')
def shrink(im, w, h):                                         # premultiplied, so that no dark rim grows
    a = arr(im); a[..., :3] *= a[..., 3:] / 255; a = np.dstack([arr(Image.fromarray(a[..., i].astype(np.float32), 'F').resize((w, h), Image.LANCZOS)) for i in range(4)])
    al = a[..., 3:].clip(0, 255); a[..., :3] = np.where(al > 2, a[..., :3] * 255 / np.maximum(al, 1), 0); a[..., 3:] = al; return a.clip(0, 255)
def stack(a, parts, high, soft=10):
    """pieces of a picture one below the other: (first row, last row) or (first, last, height) for a piece that is laid on again and again, every second one upside down"""
    out = np.zeros((0, a.shape[1], 4))
    for p in parts:
        q = a[p[0]:p[1]]
        if len(p) > 2:
            n = p[2] + (soft if len(out) else 0); w = np.concatenate([q if i % 2 == 0 else q[::-1] for i in range(n // len(q) + 1)])[:n]
            lo = cv2.GaussianBlur(w[..., :3].mean(2), (0, 0), 26); w = w.copy(); w[..., :3] *= (np.mean(lo, 0, keepdims=True) / np.maximum(lo, 1))[..., None]   # no bands
            q = w
        if len(out) and len(p) > 3 - 1 or len(out) and p[0] != last:
            t = np.linspace(0, 1, soft)[:, None, None]; out = np.concatenate([out[:-soft], out[-soft:] * (1 - t) + q[:soft] * t, q[soft:]])
        else: out = np.concatenate([out, q])
        last = p[1]
    if len(out) < high: out = np.concatenate([out, out[::-1][:high - len(out)]])
    return out[:high]
def front(name):
    im = load(name + '_front'); a = shrink(im, 999, round(876 * K)); return a[:, 19:979]
def hsv(a): return np.asarray(Image.fromarray(a[..., :3].clip(0, 255).astype(np.uint8)).convert('HSV'), float)
def tint(a, lo, hi, least, to, gain=1.):
    """colours between two hues become another one and keep their light"""
    h = hsv(a); m = ((h[..., 0] >= lo) & (h[..., 0] <= hi)) * np.clip((h[..., 1] - least) / 40, 0, 1); o = a.copy()
    o[..., :3] = a[..., :3] * (1 - m[..., None]) + (rgb(to) * (h[..., 2] / 255 * gain)[..., None]).clip(0, 255) * m[..., None]; return o
def black(a, k=.40, p=1.25, warm=(1.03, 1., .98)):
    l = a[..., :3] @ [.3, .59, .11]; o = a.copy(); o[..., :3] = ((l / 110) ** p * 110 * k)[..., None] * warm; return o
def red_leather(a):                                           # the brown one in black, sewn with red thread
    thread = np.clip((a[..., 2] - 84) / 60, 0, 1)[..., None]; l = (a[..., :3] @ [.3, .59, .11])[..., None]; o = black(a, .36, 1.35)
    o[..., :3] = o[..., :3] * (1 - thread) + rgb('#D2222A') * (l / 205) * thread; return o
def grain(h, w, amount, seed=3):
    g = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, (h, w)), (0, 0), .7); return g / g.std() * amount
def lime_front(high):                                         # a painted camera body: no cloth, no thread
    a = np.zeros((high, 960, 4)); y = np.arange(high)[:, None]; l = 25 - 6 * np.clip(y / high, 0, 1) + grain(high, 960, 1.1)
    l += 46 * np.exp(-(y / 1.1) ** 2) - 7 * np.exp(-((y - 4) / 3.) ** 2)
    a[..., :3] = l[..., None] * np.array([.985, 1.02, .985]); a[..., 3] = 255; return a
B8 = np.array([[0, 32, 8, 40, 2, 34, 10, 42], [48, 16, 56, 24, 50, 18, 58, 26], [12, 44, 4, 36, 14, 46, 6, 38], [60, 28, 52, 20, 62, 30, 54, 22], [3, 35, 11, 43, 1, 33, 9, 41], [51, 19, 59, 27, 49, 17, 57, 25], [15, 47, 7, 39, 13, 45, 5, 37], [63, 31, 55, 23, 61, 29, 53, 21]]) / 64
WARM = [rgb(c) for c in ('#FFF1DA', '#FFD39A', '#FFA552', '#E4662C', '#9E3B1E')]
def dots_front(high, top):                                    # a sheet of particles, lit by the key at its foot
    a = np.zeros((high, 960, 4)); a[..., :3] = rgb('#07080D'); a[..., 3] = 255; c = 6
    for j in range(high // c):
        for i in range(160):
            x, y = i * c + 3, j * c + 3 + top; d = np.hypot(max(abs(x - 446) - 388, 0), (y - 588)) - 36; d = d if y > 494 else 999; wave = .5 + .5 * np.sin(x / 74 + y / 41) * np.sin(x / 133 - y / 57 + 1.2)
            v = np.exp(-max(d, 0) / 26) * .95 * (d > 3) + .16 * wave * np.clip((y - 520) / 60, 0, 1)
            if v > B8[j % 8, i % 8] + .02:
                k = min(3.99, max(d, 0) / 20); q = WARM[int(k)] * (1 - k % 1) + WARM[int(k) + 1] * (k % 1); s = 4 if v > .5 else 3; a[j * c + 1:j * c + 1 + s, i * c + 1:i * c + 1 + s, :3] = q * (.5 + .5 * min(1, v * 1.6))
    a[:3, ::6, :3] = a[:3, 1::6, :3] = a[:3, 2::6, :3] = rgb('#8C90A4'); return a
def keys(im, w, h, cut, mid):
    """the key without its clasp, as long as it is wanted: its right end at both ends, its middle laid on again and again"""
    k = h / im.height; a = shrink(im, round(im.width * k), h); c = round((im.width - cut) * k); r = a[:, -c:]; m = a[:, round(mid[0] * k):round(mid[1] * k)]; n = w - 2 * c
    body = np.concatenate([m if i % 2 == 0 else m[:, ::-1] for i in range(n // m.shape[1] + 1)], 1)[:, :n]
    return np.concatenate([r[:, ::-1], body, r], 1)
def crop(im): return im.crop(im.getchannel('A').point(lambda v: 255 if v > 90 else 0).getbbox())
SS = 4
def plate(w, h, r, top, low, edge, brush, seed=5):            # turned metal, for the red theme
    big = Image.new('L', (w * SS, h * SS)); ImageDraw.Draw(big).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), r * SS, fill=255); m = arr(big.resize((w, h), Image.LANCZOS)); y = np.linspace(0, 1, h)[:, None]
    l = top + (low - top) * y + 16 * np.exp(-((y - .16) / .1) ** 2); g = np.random.default_rng(seed).normal(0, 1, (h, 1)) * brush + np.random.default_rng(seed + 1).normal(0, 1, (h, w)) * brush * .3
    l = l + g; l[:2] += edge; l[-2:] -= 50; a = np.zeros((h, w, 4)); a[..., :3] = (l * np.ones((h, w)))[..., None] * np.array([1., .99, .965]); a[..., 3] = m; return a
def capsule(w, h):                                            # the gate of light: a dark slot with a burning rim
    big = Image.new('RGBA', (w * SS, h * SS)); d = ImageDraw.Draw(big)
    for i, (c, al) in enumerate([((158, 59, 30), 90), ((228, 102, 44), 190), ((255, 178, 92), 255), ((255, 236, 205), 255)]): d.rounded_rectangle((i * SS, i * SS, w * SS - 1 - i * SS, h * SS - 1 - i * SS), h * SS // 2, fill=(*c, al))
    d.rounded_rectangle((5 * SS, 5 * SS, w * SS - 1 - 5 * SS, h * SS - 1 - 5 * SS), h * SS // 2, fill=(13, 11, 14, 255)); return arr(big.resize((w, h), Image.LANCZOS))
def disc(d, col, rim=0):                                      # an enamel dot
    y, x = np.mgrid[0:d * SS, 0:d * SS] / (d * SS / 2) - 1; r = np.hypot(x, y); l = 1.06 - .24 * (y + .2) + .5 * np.exp(-((x + .32) ** 2 + (y + .42) ** 2) / .05); a = np.zeros((d * SS, d * SS, 4)); a[..., :3] = (rgb(col) * l[..., None]).clip(0, 255)
    if rim: a[r > 1 - rim, :3] = np.array([236, 232, 224]) * (1.05 - .4 * (y[r > 1 - rim][:, None] + .5))
    a[..., 3] = np.clip((1 - r) * d * SS / 2, 0, 1) * 255; return arr(img(a).resize((d, d), Image.LANCZOS))
def make():
    """for every theme: front = the stuff of the bag over the whole display, things [picture, slant], key, charm"""
    out = []; sheet = arr(Image.open(pathlib.Path(__file__).parent / 'things.png').convert('RGBA'))
    for k, w in enumerate(WHICH):
        if k == 0: f = lime_front(640)
        elif w is None: f = dots_front(640, 0)
        else:                                                 # a narrow piece of its edge above, the plain stuff, its foot
            a = front(w[1])
            if k in (1, 7):
                if k == 7: a = red_leather(a)
                f = stack(a, [(44, 104), (250, 607, 590)], 640)
            elif k == 2: a[222:290, :, :3] = a[222:290, :, :3] * .5 + a[222:290, :, :3].mean((0, 1)) * .46; f = stack(a, [(85, 130), (222, 290, 491), (296, 400)], 640)   # calmer where it is written on
            elif k == 4: f = stack(a, [(43, 92), (152, 210, 460), (211, 360)], 640)
            elif k == 5: f = stack(a, [(66, 134), (168, 196, 433), (197, 360)], 640)
            else: f = stack(a, [(44, 150), (152, 198, 389), (199, 380)], 640); al = f[..., 3:] / 255; f[..., :3] = f[..., :3] * al + rgb('#F6DEDB') * (1 - al); f[..., 3] = 255
        things = [(sheet[k * TH_:k * TH_ + TH_, i * TW:i * TW + TW], 0 if w is None else SLANT[i]) for i in range(5)]
        if k in (1, 2, 4, 5, 6): im = crop(load(w[1] + '_key'))
        W, H = 844, 72
        if k == 0: im = crop(load('stone_key')); key = keys(im, W, H, 560, (400, 560)); charm = arr(im)[30:-30, 24:122]
        elif k == 1: key = keys(im, W, H, 620, (300, 620))
        elif k == 2: key = keys(im, W, H, 560, (400, 560))
        elif w is None: key = capsule(W, H)
        elif k == 4: key = keys(im, W, H, 660, (400, 660))
        elif k == 5: key = keys(im, W, H, 620, (320, 620))
        elif k == 6: key = keys(im, W, H, 560, (300, 560))
        else: key = plate(W, H, 7, 214, 176, 30, 2.2)
        out.append(dict(front=f, things=things, key=key, src=w))
    # what is taken hold of
    def cut(n, box, d): return shrink(load(n).crop(box), *d)
    def round_(a): h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w]; a = a.copy(); a[..., 3] = np.minimum(a[..., 3], np.clip(w / 2 - np.hypot(x - w / 2 + .5, y - h / 2 + .5), 0, 1) * 255); return a
    im = load('stone_key'); a = arr(im); h = hsv(a); m = (h[..., 1] > 150) & (h[..., 2] > 150) & (a[..., 3] > 200); ys, xs = np.flatnonzero(m.sum(1) > 20), np.flatnonzero(m.sum(0) > 20); box = (xs[0], ys[0], xs[-1] + 1, ys[-1] + 1); print('pull', box)
    pull = shrink(im.crop(box), 27, 50); mask = Image.new('L', (27 * 4, 50 * 4)); ImageDraw.Draw(mask).rounded_rectangle((0, 0, 107, 199), 20, fill=255); pull[..., 3] = arr(mask.resize((27, 50), Image.LANCZOS))
    stud = round_(cut('mist_key', (86, 86, 178, 178), (40, 40))); mark = lambda t, d: shrink(Image.open(APP / f'{t}_mark_day.webp').convert('RGBA'), d, d)
    cell = np.zeros((26, 26, 4))
    for j in range(3):
        for i in range(3): q = 1 if (i, j) == (1, 1) else .78 if 1 in (i, j) else .42; cell[j * 9:j * 9 + 7, i * 9:i * 9 + 7] = [*(rgb('#FFB35C') * q + 24 * q), 255]
    for o, c in zip(out, [tint(pull, 0, 60, 60, '#D7FF3E', 1.06), stud, pull, cell, mark('satin', 44), mark('straw', 52), mark('cake', 50), disc(38, '#E2242C', .09)]): o['charm'] = c
    return out
def uri(a, q=None):
    b = io.BytesIO(); im = img(a); im.save(b, 'WEBP', method=5, **({'quality': q, 'alpha_quality': 90} if q else {'lossless': True})); return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
def data(): return [dict(front=uri(b['front'], 86), things=[dict(p=uri(t, 90), s=s) for t, s in b['things']], key=uri(b['key'], 90), charm=uri(b['charm'])) for b in make()]
if __name__ == '__main__':
    S = pathlib.Path(sys.argv[1]); B = make(); s = Image.new('RGB', (2 * 970, 4 * 650))
    for k, b in enumerate(B):
        im = img(b['front']).copy()
        for i, (t, sl) in enumerate(b['things']): im.alpha_composite(img(t), (40 + 180 * i, 200))
        im.alpha_composite(img(b['key']), (24, 552)); c = img(b['charm']); im.alpha_composite(c, (420 - c.width // 2, 588 - c.height // 2)); s.paste(im.convert('RGB'), (k % 2 * 970, k // 2 * 650))
    s.save(S / 'bagsheet.png')
