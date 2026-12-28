"""Add the 29 shareable films of 片门 GATE to films.json, as LUTs of one group of their own.
python gate_films.py <gate.json: fitted 9x9x9 tables> <films.json>
Tables: 片门胶片包 (gate-pack.json, "shareable": true), CC BY-SA 4.0 and CC BY 4.0, authors kept in "credits".
Labels: painted by the firmware's can.c, so each is one of its three layouts and five inks (ramp, level), chosen after what the film does."""
import json, pathlib, re, sys
gate, out = (pathlib.Path(p) for p in sys.argv[1:3])
RAMP = [(0x040303, 0, 0xFFFCF6, 0), (0x050608, 0x878F98, 0xF4F7FA, 150), (0x080402, 0xF4A81C, 0xFFF2D2, 185), (0x080202, 0xDF262D, 0xFFD8D4, 150), (0x080302, 0xEA5D1E, 0xFFDEC9, 160),
        (0x060102, 0x9C1320, 0xF6C4C8, 120), (0x020604, 0x13894B, 0xD0F5DF, 140), (0x040208, 0x5A2D8A, 0xE9DCF7, 120), (0x020508, 0x1E77C6, 0xD5EBFF, 150), (0x050403, 0x4C3B2E, 0xDCCAB6, 130)]
def ink(r, lv):
    lo, mid, hi, at = RAMP[r]; a, b, t, n = (lo, hi, lv, 255) if not at else (lo, mid, lv, at) if lv <= at else (mid, hi, lv - at, 255 - at)
    return tuple((a >> s & 255) + ((b >> s & 255) - (a >> s & 255)) * t // n for s in (16, 8, 0))
hexa = lambda c: '#%02X%02X%02X' % tuple(c)
SLUG = 'chrome25 chrome64 azure poppy weekend corner linen blossom riviera peel poolday lilac party honey tungsten neon ferris redscale cross dacha nights fair silence silver25 street ortho infra newsprint salt'.split()
WORD = 'CHROME CHROME AZURE POPPY WEEKEND CORNER LINEN BLOSSOM RIVIERA PEEL,APART POOL,DAY LILAC,FRAME PARTY,FLASH HONEY,SQUARE TUNGSTEN NEON,RAIN FERRIS REDSCALE CROSS,PROCESS DACHA NOCHI YARMARKA TISHINA SILVER STREET ORTHO INFRA NEWSPRINT SALT,PRINT'.split()
SPEED = {'晴天': 64, '日常': 400, '相纸': 100, '夜灯': 800, '北方': 100, '黑白': 400}
# layout (0 band, 1 cap, 2 stripes), then ground, band, accent, word, number
G, M, A, R, O, C, E, V, B, L = range(10)
LABEL = {'chrome25': (2, (G, 238), (G, 0), (R, 150), (B, 80), (R, 150)), 'chrome64': (2, (B, 62), (G, 0), (R, 165), (G, 240), (A, 186)), 'azure': (2, (B, 158), (G, 0), (A, 200), (G, 245), (G, 245)),
         'poppy': (0, (G, 238), (R, 150), (R, 140), (G, 245), (G, 24)), 'weekend': (0, (A, 188), (G, 238), (G, 24), (G, 24), (G, 24)), 'corner': (0, (G, 238), (E, 140), (E, 120), (G, 245), (E, 110)),
         'linen': (1, (G, 236), (L, 205), (L, 150), (L, 70), (L, 60)), 'blossom': (0, (C, 232), (G, 244), (C, 130), (C, 120), (C, 120)), 'riviera': (2, (B, 205), (G, 0), (O, 165), (B, 70), (O, 158)),
         'peel': (1, (G, 240), (V, 200), (V, 120), (G, 24), (V, 110)), 'poolday': (1, (E, 228), (G, 240), (E, 150), (E, 90), (E, 90)), 'lilac': (1, (V, 226), (V, 190), (V, 110), (V, 90), (V, 90)),
         'party': (0, (G, 20), (R, 150), (C, 200), (G, 245), (G, 240)), 'honey': (1, (G, 240), (A, 205), (O, 150), (L, 60), (A, 150)), 'tungsten': (0, (B, 62), (O, 165), (O, 185), (G, 18), (G, 240)),
         'neon': (2, (V, 88), (G, 0), (O, 170), (B, 215), (O, 178)), 'ferris': (0, (C, 84), (C, 222), (C, 200), (C, 84), (C, 222)), 'redscale': (2, (O, 135), (G, 0), (G, 20), (G, 20), (G, 20)),
         'cross': (0, (E, 88), (A, 192), (A, 192), (G, 20), (A, 205)), 'dacha': (2, (L, 110), (G, 0), (A, 186), (A, 225), (A, 195)), 'nights': (2, (G, 246), (G, 0), (B, 205), (B, 130), (B, 165)),
         'fair': (0, (R, 140), (A, 190), (A, 205), (B, 70), (G, 244)), 'silence': (2, (M, 215), (G, 0), (M, 120), (M, 60), (M, 70)), 'silver25': (2, (M, 178), (G, 0), (G, 30), (G, 20), (G, 20)),
         'street': (0, (G, 20), (G, 240), (G, 170), (G, 18), (G, 240)), 'ortho': (0, (G, 238), (G, 20), (R, 150), (G, 240), (R, 150)), 'infra': (2, (G, 18), (G, 0), (C, 130), (G, 240), (C, 215)),
         'newsprint': (0, (G, 186), (G, 24), (G, 40), (G, 200), (G, 28)), 'salt': (1, (L, 226), (L, 170), (L, 100), (L, 60), (L, 70))}
def lum(c): v = [x / 255 for x in c]; v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]; return .2126 * v[0] + .7152 * v[1] + .0722 * v[2] + .05
over = lambda c: (246, 244, 238) if lum(c) < .25 else (18, 18, 18)
data = json.loads(out.read_text(encoding='utf-8')); data['films'] = [f for f in data['films'] if f['g'] != '片门']; data['tables'] = {k: v for k, v in data['tables'].items() if k[0] != 'G'}
for i, f in enumerate(json.loads(gate.read_text(encoding='utf-8'))):
    d = f['drawer']; n = re.search(r'\d+$', f['title']); iso = int(n[0]) if n else SPEED[d]; word, _, sub = WORD[i].partition(',')
    style, *spec = LABEL[SLUG[i]]; ground, band, accent, txt, num = (ink(*k) for k in spec)
    c = [hexa(k) for k in ((band, txt, ground, num) if style == 0 else (band, over(band), ground, num) if style == 1 else (ground, txt, accent, over(accent)))]
    data['films'].append({'id': f'G{i}', 'n': f['title'], 'br': '片门 ' + d, 'w': word, 'm': str(iso) if n else sub or str(iso), 'g': '片门', 'c': c, 'iso': iso, 'd': f['about'], 'bw': int(d == '黑白'), 'st': round(f['strength'] * 100),
                          'spec': [style, spec, 'GATE', word, str(iso), sub]})
    data['tables'][f'G{i}'] = f['t']
data['credits'] = [{'who': w, 'l': l} for w, l in (('Pat David、Pavlov Dmitry、Michael Ezra（RawTherapee Film Simulation Collection）', 'CC BY-SA 4.0'), ('tema935（HaldCLUT FilmN）', 'CC BY-SA 4.0'), ('slay（slaycamera.com）', 'CC BY 4.0'), ('Glass Works（GlassMeter）', 'CC BY 4.0'))]
out.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8'); print(len(data['films']), 'looks', out.stat().st_size // 1024, 'KB')
