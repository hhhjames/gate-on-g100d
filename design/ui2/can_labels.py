"""The cans of the 29 films as the 片门 app paints them (FilmCanisterStrip.ours, FilmCartridge.sheet), turned into label textures of the firmware's can.c:
320 x 150 texels, 16 inks. An ink is (ramp, level); ramps 2-8 are filled with the film's own colours while its can is drawn (new: the firmware has ten fixed ones)."""
import pathlib, random, re, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
CREAM, SILVER, DARK, LIGHT = (0xF3, 0xEF, 0xE4), (0xEC, 0xEE, 0xF0), (0x1A, 0x1B, 0x1D), (0xF2, 0xEF, 0xE8)
hx = lambda s: tuple(int(s[-6:][i:i + 2], 16) for i in (0, 2, 4))
blend = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def shelf(app):
    """name -> (number, drawer, its colour, its speed, three colours of the film), read from the app's own list"""
    t = (pathlib.Path(app) / 'app/src/main/java/com/lumixstudio/app/nativebridge/GateFilms.kt').read_text(encoding='utf-8'); fam = {k: (hx(c), int(i)) for k, c, i in re.findall(r'MasterFamily\("(\w+)", "[^"]+", 0xFF(\w{6})L, (\d+)', t)}
    first = dict(re.findall(r'"(gate_\w+)" to "([A-Z]+)"', re.search(r'GateSceneDrawers.*', t)[0])); col = {k: [hx(c) for c in re.findall(r'0xFF(\w{6})L', v)] for k, v in re.findall(r'"(gate_\w+)" -> listOf\(([^)]*)\)', t)}; res = {}
    for i, n in re.findall(r'BuiltInLutPreset\("(gate_\w+)", "([^"]+)"', t): res[n] = (first[i], col[i])
    for n, s, c in re.findall(r'GateMasterSpec\("gate_\w+", "([^"]+)", "([A-Z]+)".*?listOf\(([^)]*)\)', t): res[n] = (s, [hx(x) for x in re.findall(r'0xFF(\w{6})L', c)])
    return {n: (k + 1, s, *fam[s], c) for k, (n, (s, c)) in enumerate(res.items())}
def colours(film):
    _, key, drawer, _, (deep, skin, sky) = film
    main = (0x24, 0x24, 0x26) if key == 'MONO' else blend(sky, CREAM, .42) if key == 'INSTANT' else blend(deep, (0x7A, 0x2E, 0x22), .52) if key == 'RUSSIAN' else blend(deep, drawer, .10)
    return {'main': main, 'second': blend(sky, main, .22), 'third': blend(skin, CREAM, .30), 'paper': SILVER if key in ('NIGHT', 'MONO') else CREAM, 'stripe': (0xC9, 0xA2, 0x4B) if key == 'RUSSIAN' else drawer, 'dark': DARK, 'over': DARK if key == 'INSTANT' else LIGHT}
speed = lambda name, film: (re.search(r'\d+$', name) or [str(film[3])])[0]
TW, TH, Z = 320, 150, 8
def label(name, film, fonts):
    """-> palette, texels, gloss and leader as can.c keeps them, and the ramps it needs"""
    fonts = pathlib.Path(fonts); c = colours(film); key = film[1]; w, h = 66., 68.; kx, ky = 160 / w * Z, TH / h * Z; left, right = w * .235, w * .70
    def face(kind, size):
        f = ImageFont.truetype(str(fonts / {'bold': 'gate_sans.ttf', 'medium': 'gate_sans.ttf', 'narrow': 'gate_din_narrow.ttf', 'serif': 'gate_garamond.ttf'}[kind]), max(1, round(size * ky)))
        if kind in ('bold', 'medium'): f.set_variation_by_axes([700 if kind == 'bold' else 500])
        if kind == 'serif': f.set_variation_by_axes([600])
        return f
    im = Image.new('RGB', (TW * Z, TH * Z), tuple(map(round, c['main']))); d = ImageDraw.Draw(im); q = lambda col: tuple(map(round, col))
    band = lambda a, b, col: d.rectangle((0, round(a * TH) * Z, TW * Z, max(round(a * TH) + 1, round(b * TH)) * Z - 1), q(col))
    def text(t, x, y, size, col, kind, track=0., room=None, end=False):
        """Letters set flat, then drawn to the width the can wants, as the app does"""
        f = face(kind, size); step = track * size * ky; wide = sum(f.getlength(g) + step for g in t); m = Image.new('L', (int(wide + size * ky) + 4, int(size * ky * 1.6))); g = ImageDraw.Draw(m); at = 2.
        for ch in t: g.text((at, size * ky * 1.2), ch, 255, f, 'ls'); at += f.getlength(ch) + step
        have = wide / ky; room = room or right - left; z = min(1, max(.62, room / have)) if have > room else 1; shrink = min(1, room / (have * z)); m = m.resize((max(1, round(m.width * kx / ky * z * shrink)), max(1, round(m.height * shrink))), Image.Resampling.LANCZOS)
        X = (80 * Z + x * kx) - (wide * kx / ky * z * shrink if end else 0); im.paste(q(col), (round(X), round(y * h * ky - size * ky * 1.2 * shrink)), m)
    iso = speed(name, film); frames = '8' if key == 'INSTANT' else '36'; D, O, P, M, S2, S3, A = (c[k] for k in ('dark', 'over', 'paper', 'main', 'second', 'third', 'stripe')); short = name if len(name) < 13 else re.sub(r' \d+$', '', name); hand = 'serif' if any(ord(k) > 127 for k in name) else 'bold'; big = 1 if hand == 'bold' else 1.22
    def fast(y, size, col): text(iso, left, y, size, col, 'bold', -.045); text('ISO', left + .3, y - size * .92 / h, 3.6, col, 'medium', .08)
    def count(y, col): text(frames, right, y, 6.2, col, 'bold', -.02, 12, True); text('EXP', right, y + 4.1 / h, 2.9, col, 'medium', .08, 12, True)
    if key in ('NEGATIVE', 'INSTANT'): band(0, .50, P); band(.50, .535, A); band(.90, .92, S2); fast(.37, 16.5, D); count(.45, D); text(short, left, .68, 7 * big, O, hand, .02); text('35 mm  24 × 36', left, .775, 3.3, O, 'medium', .04)
    elif key == 'SLIDE': band(0, 1, P); band(0, .115, S3); band(.115, .235, S2); band(.235, .37, M); band(.86, 1, M); band(.835, .86, A); fast(.665, 17, D); count(.72, D); text(short, left, .795, 4.8 * big, D, hand, .03, 22); text('35 mm', left, .955, 3.6, O, 'medium', .05)
    elif key == 'MONO': band(.085, .10, A); fast(.44, 21, O); band(.55, .56, A); band(.56, .80, P); text(short, left, .675, 7 * big, D, hand, .02); text('BLACK & WHITE', left, .755, 3.2, D, 'medium', .06); count(.90, O)
    else: band(.24, .265, A); band(.265, .72, P); band(.72, .735, A); band(.80, .815, S2); fast(.585, 17, D); count(.645, D); text(short, left, .165, 6.4 * big, O, hand, .02); text('35 mm FILM', left, .905, 3.3, O, 'medium', .06)
    steel, black = (190, 192, 194), (18, 18, 19); r = random.Random(name); cell = 4.3; x0 = w * .775
    for y in range(6):
        for n in range(2): a, b = 80 * Z + (x0 + n * cell) * kx, (h * .30 + y * cell * 1.02) * ky; d.rectangle((a, b, a + (cell - .25) * kx, b + (cell - .25) * ky), steel if not n and not y or r.random() < .52 else black)
    for y in range(7): a, b = 80 * Z + w * .055 * kx, (h * .32 + y * 2.6) * ky; d.rectangle((a, b, 80 * Z + w * (.055 + .10 + .03 * ((y * 7) % 4) / 3) * kx, b + .55 * ky), q(blend(O if key == 'MONO' else D, M if key == 'MONO' else P, .5)))
    # inks: a colour of its own gets a ramp, darker and lighter steps of it make the edges of the letters
    lum = lambda k: (.299 * k[0] + .587 * k[1] + .114 * k[2]) / 255; base = [P, M, S2, S3, A]; at = [round(96 + 134 * lum(k)) for k in base]; table = np.zeros((5, 256, 3))
    for i, (k, n) in enumerate(zip(base, at)):
        for v in range(256): table[i, v] = blend(blend(k, (0, 0, 0), .97), k, v / n) if v <= n else blend(k, blend(k, (255, 255, 255), .86), (v - n) / (255 - n))
    gray = np.array([blend((4, 3, 3), (255, 252, 246), v / 255) for v in range(256)]); metal = 205
    inks = [(2 + i, n) for i, n in enumerate(at)] + [(2, round(at[0] * .68)), (2, round(at[0] * .36)), (3, round(at[1] + (255 - at[1]) * .40)), (3, round(at[1] + (255 - at[1]) * .72)), (0, 27), (0, 240), (1, metal), (0, 16)]
    if key == 'INSTANT': inks[7:9] = [(3, round(at[1] * .68)), (3, round(at[1] * .36))]
    shown = np.array([(190, 192, 194) if r == 1 else gray[l] if r == 0 else table[r - 2, l] for r, l in inks]); px = np.asarray(im.resize((TW, TH), Image.Resampling.BOX)).astype(float); k = ((px[:, :, None] - shown) ** 2).sum(-1).argmin(-1).astype(np.uint8)
    ramps = {i + 2: [0xFF000000 | int(r) << 16 | int(g) << 8 | int(b) for r, g, b in table[i].clip(0, 255)] for i in range(5)}; flat = k.T.reshape(-1)
    return struct.pack('<16H', *([r << 12 | l * 4095 // 255 for r, l in inks] + [0] * (16 - len(inks)))) + struct.pack('<4i', len(inks), 220, 9, 1900), bytes(flat[0::2] | flat[1::2] << 4), ramps, key in ('NIGHT', 'MONO')
