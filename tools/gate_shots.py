"""The pictures of 创意拍法 as the camera reads them: two for every recipe, a moment and the finished photograph, 432 x 288.

    python tools/gate_shots.py            draw them again (design/shots/scenes.py) -> design/shots/*.jpg

tools/gate_skin.py puts them behind the themes in GATESKIN.BIN. A picture is packed like a JPEG, blocks of 8 x 8 with the colour at half
the size, but so that every square of 16 x 16 can be unpacked by itself: sim/gate_recipes.inc draws only the squares it needs.

    u32 "SHOT", u32 length, u32 FNV of what follows, u16 27, u16 18        squares across and down
    u16 at[27 * 18]                        where a square begins in the bits
    u8 step[2][64]                         what a number counts, brightness and colour, in the order of the numbers
    u8 count[3][16], then the symbols      three sets of codes: the first number of a block, the others of brightness, of colour
    the bits"""
import pathlib
import struct
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent.parent / 'design/shots'
NAMES = 'road fall crowd square pan stars torch zoom'.split()      # the order of RECIPES in sim/gate_recipes.inc
W, H, LIMIT = 432, 288, 22528                         # LIMIT: the memory for one of them, gate_shot_mem()
ZIG = sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8))
STEP_Y = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92, 49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]
STEP_C = [17, 18, 24, 47, 99, 99, 99, 99, 18, 21, 26, 66, 99, 99, 99, 99, 24, 26, 56, 99, 99, 99, 99, 99, 47, 66] + [99] * 38
COS = np.array([[np.cos((2 * x + 1) * u * np.pi / 16) * (.5 if u else .5 / np.sqrt(2)) for x in range(8)] for u in range(8)])


def blocks(p): h, w = p.shape; b = p.reshape(h // 8, 8, w // 8, 8).swapaxes(1, 2); return COS @ b @ COS.T
def size_of(v): return int(abs(int(v))).bit_length()
def codes(freq):
    """lengths of at most 16 bits; -> counts, symbols in their order, {symbol: (code, length)}"""
    import heapq
    q = [(n, i, (s,)) for i, (s, n) in enumerate(sorted(freq.items()))]; heapq.heapify(q); ln = dict.fromkeys(freq, 0 if len(q) > 1 else 1); k = len(q)
    while len(q) > 1:
        a, b = heapq.heappop(q), heapq.heappop(q); k += 1; heapq.heappush(q, (a[0] + b[0], k, a[2] + b[2]))
        for s in a[2] + b[2]: ln[s] += 1
    if max(ln.values()) > 16: return codes({s: (n + 1) // 2 for s, n in freq.items()})
    syms = sorted(ln, key=lambda s: (ln[s], s)); code, last, out = 0, 0, {}
    for s in syms: code <<= ln[s] - last; last = ln[s]; out[s] = (code, last); code += 1
    return [sum(v == i + 1 for v in ln.values()) for i in range(16)], syms, out


def pack(rgb, q):
    """one picture at quality q"""
    f = 50 / q if q < 50 else 2 - q / 50; steps = [[max(1, min(255, int(s[i] * f + .5))) for i in ZIG] for s in (STEP_Y, STEP_C)]
    a = rgb.astype(np.float64); y = a @ [.299, .587, .114]; cb, cr = (a[..., 2] - y) * .564, (a[..., 0] - y) * .713
    half = lambda p: p.reshape(H // 2, 2, W // 2, 2).mean((1, 3)); parts = [blocks(y - 128), blocks(half(cb)), blocks(half(cr))]
    def numbers(b, s): v = b.reshape(64)[ZIG] / s; n = np.sign(v) * np.floor(np.abs(v) + .42); n[0] = np.round(v[0]); return n.astype(int)
    S = [np.array(s) for s in steps]; squares, freq = [], [{}, {}, {}]
    for j in range(H // 16):
        for i in range(W // 16):
            out, last = [], 0
            for k in range(6):
                n = numbers(parts[0][2 * j + k // 2, 2 * i + k % 2], S[0]) if k < 4 else numbers(parts[k - 3][j, i], S[1])
                if k > 3: last = 0
                d, last = int(n[0]) - last, int(n[0]); out.append((0, size_of(d), d)); t, run = 1 + (k > 3), 0; end = max(np.flatnonzero(n[1:]), default=-1) + 1
                for v in n[1:end + 1]:
                    if not v: run += 1; continue
                    while run > 15: out.append((t, 0xF0, 0)); run -= 16
                    out.append((t, run << 4 | size_of(v), int(v))); run = 0
                if end < 63: out.append((t, 0, 0))
            squares.append(out)
            for t, s, _ in out: freq[t][s] = freq[t].get(s, 0) + 1
    tab = [codes(f) for f in freq]; at, bits = [], bytearray()
    for out in squares:
        at.append(len(bits)); acc, n = 0, 0
        for t, s, v in out:
            c, l = tab[t][2][s]; acc = acc << l | c; n += l; z = s & 15 if t else s
            if z: acc = acc << z | (v if v > 0 else v + (1 << z) - 1); n += z
        pad = -n % 8; bits += (acc << pad | (1 << pad) - 1).to_bytes((n + pad) // 8, 'big')
    body = struct.pack(f'<{2 + len(at)}H', W // 16, H // 16, *at) + bytes(steps[0] + steps[1]) + bytes(sum((t[0] for t in tab), [])) + bytes(sum((t[1] for t in tab), []))
    body += bytes(bits) + bytes(4); body += bytes(-len(body) % 4); h = 0x811c9dc5
    for w in struct.unpack(f'<{len(body) // 4}I', body): h = (h ^ w) * 0x01000193 & 0xffffffff
    return struct.pack('<4s2I', b'SHOT', len(body) + 12, h) + body


def fit(rgb):
    """as good as the memory allows"""
    lo, hi, best = 20, 96, None
    while lo <= hi:
        q = (lo + hi) // 2; b = pack(rgb, q)
        if len(b) <= LIMIT: best, lo = (q, b), q + 1
        else: hi = q - 1
    return best


def one(path):
    from PIL import Image
    return fit(np.asarray(Image.open(path).convert('RGB')))


def all_():
    """the sixteen pictures, packed"""
    from concurrent.futures import ProcessPoolExecutor
    files = [HERE / f'{n}-{i}.jpg' for n in NAMES for i in (0, 1)]
    with ProcessPoolExecutor(6) as p: got = list(p.map(one, files))
    print('pictures:', ' '.join(f'{f.stem} q{q} {len(b)}' for f, (q, b) in zip(files, got))); return [b for _, b in got]


if __name__ == '__main__':
    from PIL import Image
    sys.path.insert(0, str(HERE)); import scenes
    for n in sys.argv[1:] or NAMES:
        for i, p in enumerate(scenes.render(n)): Image.fromarray(p).save(HERE / f'{n}-{i}.jpg', quality=96, subsampling=0)
