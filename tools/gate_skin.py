"""The stuff of the eight themes for the menu of Gate 1.3 -> GATESKIN.BIN (on the card), and the eight handles -> sim/gate_charms.inc (in the firmware).

    python tools/gate_skin.py <GATESKIN.BIN> [preview.png]

The pictures come from design/ui3: bags.py (materials of the app GATE, only read) and things.png. The letters are those of the app, SIL OFL 1.1:
Gate Song for leather and the jewel box, Gate Hand for the straw bag.

File:  "GSKN", u16 version 1, u16 themes, then {u32 offset, u32 length} for every theme; "SHOT", u32 pictures, then the same for
every picture of 创意拍法 (tools/gate_shots.py).
Theme: 128 bytes of head, then pixels and letters. Every offset counts from the beginning of the theme and is a multiple of 4.
   0  "SKIN"   4 length   8 check (FNV-1a over the words after this one)
  12  u16 period, edge, middle, foot      rows of the stuff: the upper edge once, the middle again and again, the foot once
  20  u32 three palettes, rows (4 bit)
  28  u16 height of the key, its left end, its middle, 0; u32 palette, rows (4 bit). The right end is the left one turned round
  44  five things: {u8 w, h; s16 0; u32 palette, pixels}, twelve bytes each
 104  u32 letters, points; u16 number of letters, u16 wide (1/1000 em between two letters); 0 = none
 116  u32 cells, u16 first row, u16 rows: a field of points, 160 in a row, 6 x 6 pixels each (4 bit; 8 and more is a larger point); u32 palette
Colours are u32, RRGGBBAA, multiplied by their alpha, as the layer of the camera has them."""
import io, os, pathlib, re, struct, sys

import cv2
import numpy as np
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
FW = ROOT / 'port/developer/s9_bridge'
sys.path[:0] = [str(ROOT / 'design/ui3'), str(FW)]
import bags
import gate_font
import gate_shots
from fontTools.ttLib import TTFont

FONTS = pathlib.Path(os.environ.get('GATE_APP') or ROOT.parents[1] / 'lumix x') / 'app/src/main/res/font'      # the sources of the app are not public
PERIOD, ROOM = 192, 106496                            # the work memory of the menu, see g_lease_pool
#         edge, from, to of the middle, rows of the foot   (rows of the sheet bags.make() draws)
CUT = [(6, 200, 264, 0), (60, 200, 328, 0), (44, 180, 244, 104), None, (50, 200, 280, 148), (68, 200, 264, 162), (106, 230, 294, 180), (60, 200, 328, 0)]
HAND = [None, 'gate_song.ttf', None, None, 'gate_song.ttf', 'gate_hand.ttf', None, None]
PLATE = '固件开关用不机次未装已接电源镜头电量快门次数色相饱和分原样照厂识别外前拨轮看背正面胶片'   # written by gate_menu.inc itself
G100 = '画幅比例照片格调当前显示颗粒计数移植'                       # the rows only the DC-G100 has: one GATESKIN.BIN for both cameras
SCALE = (1.08, .74, .74, .74, .74)
BIG = (46, 38, 46, 26, 42, 50, 48, 34)                 # how high the handle stands on the key


def words(rgba):
    a = np.asarray(rgba, float); al = a[:, 3:] / 255
    c = np.concatenate([a[:, :3] * al, a[:, 3:]], 1).clip(0, 255).round().astype(np.uint32)
    return (c[:, 0] << 24 | c[:, 1] << 16 | c[:, 2] << 8 | c[:, 3]).astype('<u4')


def sixteen(a, clear, dither=0.0, seed=1):
    """RGBA -> 16 colours (premultiplied, k-means), index picture. clear: colour 0 is nothing at all."""
    h, w = a.shape[:2]; al = a[..., 3:].clip(0, 255) / 255
    p = np.concatenate([a[..., :3] * al, a[..., 3:]], 2).reshape(-1, 4).astype(np.float32)
    use = p[:, 3] > 6 if clear else np.ones(len(p), bool)
    n = 15 if clear else 16
    cv2.setRNGSeed(seed)
    src = p[use]
    k = min(n, len(np.unique(src.round(), axis=0)))
    _, lab, cen = cv2.kmeans(src, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 60, .2), 4, cv2.KMEANS_PP_CENTERS)
    solid = cen[:, 3] > 246; cen[solid, 3] = 255
    order = np.argsort(cen @ [.3, .59, .11, .2]); cen = cen[order]
    first = n - k + (1 if clear else 0)
    pal = np.zeros((16, 4), np.float32); pal[first:first + k] = cen
    out = np.zeros(len(p), np.uint8)
    if not dither:
        d = ((p[use, None] - cen[None]) ** 2).sum(2); out[use] = first + d.argmin(1)
    else:                                              # a fixed pattern would show; a little of the error goes to the neighbours
        q = p.reshape(h, w, 4).copy(); o = np.zeros((h, w), np.uint8)
        for y in range(h):
            for x in range(w):
                if clear and q[y, x, 3] <= 6: continue
                i = int(((cen - q[y, x]) ** 2).sum(1).argmin()); o[y, x] = first + i; e = (q[y, x] - cen[i]) * dither
                q[y, (x + 1) % w] += e * .4375
                if y + 1 < h: q[y + 1, x - 1] += e * .1875; q[y + 1, x] += e * .3125; q[y + 1, (x + 1) % w] += e * .0625
        out = o.reshape(-1)
    c = pal.copy(); c[:, :3] = np.minimum(c[:, :3], c[:, 3:])
    v = c.clip(0, 255).round().astype(np.uint32)
    return (v[:, 0] << 24 | v[:, 1] << 16 | v[:, 2] << 8 | v[:, 3]).astype('<u4'), out.reshape(h, w)


def nibbles(ix):
    h, w = ix.shape; assert w % 2 == 0
    return (ix[:, 0::2] | ix[:, 1::2] << 4).astype(np.uint8).tobytes()


def round_x(a, x0, mix=24):                            # a piece one period wide that fits to itself
    p = a[:, x0:x0 + PERIOD].copy(); t = np.linspace(0, 1, mix)[None, :, None]
    p[:, -mix:] = p[:, -mix:] * (1 - t) + a[:, x0 - mix:x0] * t
    return p


def round_y(a, y0, y1, mix=12):
    p = a[y0:y1].copy(); t = np.linspace(0, 1, mix)[:, None, None]
    p[-mix:] = p[-mix:] * (1 - t) + a[y0 - mix:y0] * t
    return p


def quiet(m):                                          # no bands from top to bottom when the piece is laid on again and again
    lo = cv2.GaussianBlur(np.tile(m[..., :3].mean(2), (3, 1)), (0, 0), 20)[len(m):2 * len(m)]
    m = m.copy(); m[..., :3] *= (lo.mean(0, keepdims=True) / np.maximum(lo, 1))[..., None]
    return m


def strap(f, rows):
    """the sewn strap of the leather: in the picture it bends over every pocket and shines on one side. Its calm half, made straight and even, then the
    same turned round: nothing steps where one piece ends and the next begins. Both cuts go through the middle of a gap between two stitches."""
    q = f[:rows, 192:384, :3]; l = q.max(2) - q.min(2) * (q[..., 2:].mean() < 60)
    sew = l[8:12].mean(0); sew = sew > (sew.max() + sew.min()) / 2; ends = np.flatnonzero(np.diff(sew.astype(int)))      # where a stitch begins or ends
    gaps = [(a + b + 1) / 2 for a, b in zip(ends, ends[1:]) if not sew[a + 1] and b - a > 2]
    a, b = (min(gaps, key=lambda g: abs(g - w)) for w in (78, 166)); xs = np.linspace(a, b, PERIOD // 2)
    at = np.arange(0, 192, 12); top = np.array([l[2:20, x:x + 12].mean(1) @ np.arange(2, 20) / l[2:20, x:x + 12].mean(1).sum() for x in at]); bend = np.polyval(np.polyfit(at + 6, top, 2), xs); bend -= bend.mean()
    y, x = np.mgrid[:rows, :len(xs)]; p = cv2.remap(f[:rows, 192:384].astype(np.float32), (xs[x]).astype(np.float32), (y + bend[x]).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(float)
    lo = cv2.GaussianBlur(np.concatenate([p[:, ::-1], p, p[:, ::-1]], 1)[..., :3].mean(2), (0, 0), 12)[:, len(xs):2 * len(xs)]
    p[..., :3] *= (lo.mean(1, keepdims=True) / np.maximum(lo, 1))[..., None]; p[..., 3] = 255
    return np.concatenate([p, p[:, ::-1]], 1).clip(0, 255)


def texts():
    """the names of the pages and rows, off and on, and the plate; the other choices stay in the letters of the interface"""
    code = re.sub(r'/\*.*?\*/', '', (FW / 'sim/gate_rows.inc').read_text(encoding='utf8'), flags=re.S)
    strings = [r[0] for r in re.findall(r'\{ \{"([^"]*)", "([^"]*)"\}, \{"', code)] + re.findall(r'TAB\("([^"]*)"', code) + re.findall(r'THEME_ZH\[\] = \{([^}]*)\}', code) + [PLATE, G100]
    return sorted({c for s in strings for c in s if ord(c) > 0x2e80} | set(chr(c) for c in range(33, 127) if chr(c) not in '"$;<=>@[\\]^_`{|}~') | set('·−×'))


def refit(c, tol):
    """the same contour with fewer points: between two corners as few quadratic pieces as stay within tol"""
    c = [(x, y) if on else (x, y, 0) for x, y, on in c]; dense, corner = [], []
    full = []                                          # implied points written out
    for i, p in enumerate(c):
        q = c[i - 1]
        if len(p) == 3 and len(q) == 3: full.append(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))
        full.append(p)
    while len(full[0]) == 3: full.append(full.pop(0))
    i = 0; n = len(full)
    while i < n:
        a = full[i]; b = full[(i + 1) % n]
        if len(b) == 2: dense.append(a); i += 1; corner.append(1); continue
        d = full[(i + 2) % n]; k = 6
        for t in range(k): u = t / k; dense.append(((1 - u) ** 2 * a[0] + 2 * u * (1 - u) * b[0] + u * u * d[0], (1 - u) ** 2 * a[1] + 2 * u * (1 - u) * b[1] + u * u * d[1])); corner.append(t == 0)
        i += 2
    P = np.array(dense); n = len(P)
    if n < 6: return [(round(x), round(y), 1) for x, y in P]
    v = np.roll(P, -1, 0) - P; ln = np.hypot(*v.T); keep = ln > .01; P = P[keep]; corner = np.array(corner)[keep]; n = len(P)
    v = np.roll(P, -1, 0) - P; ang = np.arctan2(v[:, 1], v[:, 0]); turn = np.abs((ang - np.roll(ang, 1) + np.pi) % (2 * np.pi) - np.pi)
    cut = [i for i in range(n) if corner[i] and turn[i] > .45] or [0]
    out = []
    def piece(a, b):                                   # dense points a..b (b may pass the end)
        ix = [j % n for j in range(a, b + 1)]; q = P[ix]; p0, p1 = q[0], q[-1]
        line = p1 - p0; L = np.hypot(*line) or 1
        if np.abs((q[:, 0] - p0[0]) * line[1] - (q[:, 1] - p0[1]) * line[0]).max() / L <= tol * .7: out.append((*p0, 1)); return
        # the control point that fits best
        s_ = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); t = (s_ / s_[-1])[1:-1, None]
        w = 2 * t * (1 - t); m = ((q[1:-1] - (1 - t) ** 2 * p0 - t * t * p1) * w).sum(0) / (w * w).sum()
        u = np.linspace(0, 1, 24)[:, None]; fit = (1 - u) ** 2 * p0 + 2 * u * (1 - u) * m + u * u * p1
        err = np.sqrt(((q[:, None] - fit[None]) ** 2).sum(2)).min(1).max()
        if err <= tol or b - a < 3: out.append((*p0, 1)); out.append((*m, 0)); return
        h = (a + b) // 2; piece(a, h); piece(h, b)
    for a, b in zip(cut, cut[1:] + [cut[0] + n]): piece(a, b)
    r = [(round(x), round(y), on) for x, y, on in out]
    return r if len(r) > 2 else [(round(x), round(y), 1) for x, y in P]


def letters(name):
    font = TTFont(str(FONTS / name)); cmap = font.getBestCmap(); tab = gate_font.tnum(font)
    data, rows = bytearray(), []
    for ch in texts():
        if ord(ch) not in cmap: print('   no', ch, 'in', name); continue
        adv, contours = gate_font.outline(font, ord(ch), tab); start = len(data) // 3
        for c in contours:
            c = min(c, refit(c, 9.0 if ord(ch) > 0x3000 else 4.0), key=len)
            for i, (x, y, on) in enumerate(c):
                data += (min(max(x + 64, 0), 2047) << 13 | min(max(y + 256, 0), 2047) << 2 | on << 1 | (i == len(c) - 1)).to_bytes(3, 'little')
        rows.append(struct.pack('<4H', ord(ch), adv, start, len(data) // 3 - start))
    return b''.join(rows), bytes(data), len(rows)


def dots_field():
    """the points round the key of the dot theme, as bags.dots_front draws them: 160 cells in a row"""
    f = bags.dots_front(640, 0); pal, out = [], None
    cells = np.zeros((640 // 6, 160, 4))
    for j in range(640 // 6):
        for i in range(160):
            c = f[j * 6 + 1, i * 6 + 1, :3]; big = f[j * 6 + 4, i * 6 + 4, :3]
            if np.abs(c - bags.rgb('#07080D')).sum() > 12: cells[j, i] = [*c, 1 + (np.abs(big - bags.rgb('#07080D')).sum() > 12)]
    rows = np.flatnonzero(cells[1:, :, 3].any(1)) + 1; r0, r1 = rows[0], rows[-1] + 1; cells = cells[r0:r1]
    ix = np.zeros(cells.shape[:2], np.uint8); pal = np.zeros((16, 4))
    for big in (0, 1):
        m = cells[..., 3] == big + 1; src = cells[m][:, :3].astype(np.float32); k = 8 if big else 7
        cv2.setRNGSeed(1); _, lab, cen = cv2.kmeans(src, min(k, len(src)), None, (3, 50, .2), 3, cv2.KMEANS_PP_CENTERS)
        first = 8 if big else 1; pal[first:first + len(cen), :3] = cen; pal[first:first + len(cen), 3] = 255; ix[m] = first + lab[:, 0]
    return words(pal), ix, r0


def key_parts(k, key):
    """left end, middle"""
    h, w = key.shape[:2]
    ends = [44, 40, 44, 40, 60, 40, 68, 12]; mids = [64, 120, 64, 8, 64, 64, 120, 64]
    l, m = ends[k], mids[k]; return key[:, :l], key[:, l + 40:l + 40 + m]


def theme(k, b):
    blob = bytearray(128)
    def add(data):
        while len(blob) % 4: blob.append(0)
        at = len(blob); blob.extend(data); return at
    f = b['front'][..., :]; f = np.dstack([f[..., :3], np.full(f.shape[:2], 255.)])
    if CUT[k]:
        edge, m0, m1, foot = CUT[k]; x0 = 192 if k != 2 else 288
        e = strap(f, edge) if k in (1, 7) else round_x(f[:edge], x0); m = quiet(round_y(round_x(f, x0), m0, m1)); g = round_x(f[640 - foot:], x0) if foot else np.zeros((0, PERIOD, 4))
        # the edge runs into the middle, the foot comes out of it: no step where they meet
        if k not in (4, 5, 6): n = min(10, edge); t = np.linspace(0, 1, n)[:, None, None]; e[-n:] = e[-n:] * (1 - t) + m[-n:] * t
        parts = [(p, *sixteen(p, 0, d)) for p, d in ((e, .6), (m, .75), (g, .6)) if len(p)]
        pals = [p[1] for p in parts] + [np.zeros(16, '<u4')] * (3 - len(parts)); ix = np.concatenate([p[2] for p in parts])
        struct.pack_into('<4H2I', blob, 12, PERIOD, edge, m1 - m0, foot, add(b''.join(p.tobytes() for p in pals)), add(nibbles(ix)))
    else:
        pal, ix, r0 = dots_field()
        c = words(np.array([[7, 8, 13, 255]] + [[140, 144, 164, 255]] + [[0, 0, 0, 255]] * 14)); edge = np.zeros((4, 6), np.uint8); edge[:3, :3] = 1
        mid = np.zeros((4, 6), np.uint8)
        struct.pack_into('<4H2I', blob, 12, 6, 4, 4, 0, add(c.tobytes() * 3), add(nibbles(np.concatenate([edge, mid]))))
        struct.pack_into('<I2HI', blob, 116, add(nibbles(ix)), r0 * 6, len(ix), add(pal.tobytes()))
    l, m = key_parts(k, b['key']); pal, ix = sixteen(np.concatenate([l, m], 1), 1, .4)
    struct.pack_into('<4H2I', blob, 28, 72, l.shape[1], m.shape[1], 0, add(pal.tobytes()), add(nibbles(ix)))
    for i, (t, slant) in enumerate(b['things']):
        w, h = round(132 * SCALE[i] / 2) * 2, round(124 * SCALE[i] / 2) * 2
        a = t.copy(); a[..., :3] *= a[..., 3:] / 255
        if k == 3:
            a = np.dstack([cv2.resize(a[..., c].astype(np.float32), (w, h), interpolation=cv2.INTER_AREA if SCALE[i] < 1 else cv2.INTER_LINEAR) for c in range(4)])
        else:
            M = cv2.getRotationMatrix2D((66, 62), -slant, SCALE[i]); M[0, 2] += w / 2 - 66; M[1, 2] += h / 2 - 62
            big = cv2.GaussianBlur(a, (0, 0), .45 / SCALE[i]) if SCALE[i] < 1 else a
            a = cv2.warpAffine(big.astype(np.float32), M, (w, h), flags=cv2.INTER_CUBIC)
        al = a[..., 3:].clip(0, 255); a = np.dstack([np.where(al > 2, a[..., :3] * 255 / np.maximum(al, 1), 0).clip(0, 255), al])
        pal, ix = sixteen(a, 1, .45)
        struct.pack_into('<2Bh2I', blob, 44 + 12 * i, w, h, 0, add(pal.tobytes()), add(nibbles(ix)))
    if HAND[k]:
        rows, pts, n = letters(HAND[k]); struct.pack_into('<2I2H', blob, 104, add(rows), add(pts), n, 0)
    while len(blob) % 4: blob.append(0)
    blob[:4] = b'SKIN'; struct.pack_into('<I', blob, 4, len(blob)); h = 0x811c9dc5
    for v in struct.unpack(f'<{len(blob) // 4 - 3}I', bytes(blob[12:])): h = (h ^ v) * 0x01000193 & 0xffffffff
    struct.pack_into('<I', blob, 8, h)
    assert len(blob) <= ROOM, (k, len(blob)); return bytes(blob)


def charms(B):
    out = ['/* generated by tools/gate_skin.py: the eight handles, 16 colours each (RRGGBBAA, multiplied by alpha) */']
    for k, b in enumerate(B):
        c = b['charm']; h = BIG[k] // 2 * 2; w = round(c.shape[1] * h / c.shape[0] / 2) * 2; c = bags.shrink(bags.img(c), w, h)
        if k == 3: c = np.zeros((26, 26, 4)); [c.__setitem__((slice(j * 9, j * 9 + 8), slice(i * 9, i * 9 + 8)), [*(bags.rgb('#FFB35C') * q + 24 * q).clip(0, 255), 255]) for j in range(3) for i in range(3) for q in [1 if (i, j) == (1, 1) else .78 if 1 in (i, j) else .42]]; h = w = 26
        pal, ix = sixteen(c, 1, .3)
        out += [f'static const u32 CHARM{k}_pal[16] = {{ ' + ', '.join(f'0x{v:08X}' for v in pal) + ' };', f'static const u8 CHARM{k}_pix[{w * h // 2}] = {{ ' + ','.join(map(str, nibbles(ix))) + ' };']
        out.append(f'#define CHARM{k} {{ {w}, {h}, CHARM{k}_pal, CHARM{k}_pix }}')
    out.append('static const sprite CHARMS[8] = { ' + ', '.join(f'CHARM{k}' for k in range(8)) + ' };')
    (FW / 'sim/gate_charms.inc').write_text('\n'.join(out) + '\n', encoding='utf8', newline='\n'); print('charms', sum(len(l) for l in out), 'characters')


def preview(blob, path):
    """the stuff as the camera lays it: for a look"""
    n = struct.unpack_from('<H', blob, 6)[0]; S = Image.new('RGB', (2 * 970, (n + 1) // 2 * 650))
    def rgba(pal): v = np.array(pal, np.uint32); return np.stack([v >> 24, v >> 16 & 255, v >> 8 & 255, v & 255], -1).astype(float)
    def pix(t, at, w, h): a = np.frombuffer(t, np.uint8, w * h // 2, at); return np.stack([a & 15, a >> 4], -1).reshape(h, w)
    for k in range(n):
        o, ln = struct.unpack_from('<2I', blob, 8 + 8 * k); t = blob[o:o + ln]
        per, e, m, f, pal, px = struct.unpack_from('<4H2I', t, 12); P = [rgba(np.frombuffer(t, '<u4', 16, pal + 64 * i)) for i in range(3)]; rows = pix(t, px, per, e + m + f); im = np.zeros((640, 960, 4))
        for y in range(640):
            r, p = (y, 0) if y < e else (e + m + y - (640 - f), 2) if y >= 640 - f else (e + (y - e) % m, 1); line = P[p][rows[r]]; im[y] = np.tile(line, (960 // per + 1, 1))[:960]
        c, r0, cn, cp = struct.unpack_from('<I2HI', t, 116)
        if c:
            ix = pix(t, c, 160, cn); cpal = rgba(np.frombuffer(t, '<u4', 16, cp))
            for j in range(cn):
                for i in range(160):
                    v = ix[j, i]; s = 4 if v > 7 else 3
                    if v: im[r0 + 6 * j + 1:r0 + 6 * j + 1 + s, 6 * i + 1:6 * i + 1 + s] = cpal[v]
        def lay(a, x, y): h, w = a.shape[:2]; d = im[y:y + h, x:x + w]; d[:] = a + d * (255 - a[..., 3:]) / 255
        h, l, mm, _, kp, kx = struct.unpack_from('<4H2I', t, 28); a = rgba(np.frombuffer(t, '<u4', 16, kp))[pix(t, kx, l + mm, h)]; L, M_ = a[:, :l], a[:, l:]
        body = np.concatenate([M_ if i % 2 == 0 else M_[:, ::-1] for i in range(844 // mm + 2)], 1)[:, :844 - 2 * l]; lay(np.concatenate([L, body, L[:, ::-1]], 1), 24, 552)
        for i in range(5):
            w, h, _, tp, tx = struct.unpack_from('<2Bh2I', t, 44 + 12 * i); lay(rgba(np.frombuffer(t, '<u4', 16, tp))[pix(t, tx, w, h)], 30 + 180 * i, 200)
        S.paste(Image.fromarray(im[..., :3].clip(0, 255).astype(np.uint8)), (k % 2 * 970, k // 2 * 650))
    S.save(path)


if __name__ == '__main__':
    B = bags.make(); charms(B)
    T = [theme(k, b) for k, b in enumerate(B)]; shots = gate_shots.all_(); head = bytearray(struct.pack('<4s2H', b'GSKN', 1, len(T))); at = 16 + 8 * (len(T) + len(shots))
    for t in T: head += struct.pack('<2I', at, len(t)); at += len(t)
    head += struct.pack('<4sI', b'SHOT', len(shots))
    for t in shots: head += struct.pack('<2I', at, len(t)); at += len(t)
    out = bytes(head) + b''.join(T + shots); pathlib.Path(sys.argv[1]).write_bytes(out); print([len(t) for t in T], len(out))
    if len(sys.argv) > 2: preview(out, sys.argv[2])
