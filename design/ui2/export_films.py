"""Film list, label colours and 9x9x9 colour tables for the prototype, taken from the firmware sources and the user's LUT pack.
python export_films.py <tables.json from the emulator> <MYLUTS.BIN> <out.json>
The tables are Y/Cb/Cr nodes in 8-bit code values, node order Y, Cb, Cr."""
import ast, base64, json, pathlib, re, struct, sys
root = pathlib.Path(__file__).resolve().parents[2]
tables, pack, out = (pathlib.Path(p) for p in sys.argv[1:4])
RAMP = [(0x040303, 0, 0xFFFCF6, 0), (0x050608, 0x878F98, 0xF4F7FA, 150), (0x080402, 0xF4A81C, 0xFFF2D2, 185), (0x080202, 0xDF262D, 0xFFD8D4, 150),
        (0x080302, 0xEA5D1E, 0xFFDEC9, 160), (0x060102, 0x9C1320, 0xF6C4C8, 120), (0x020604, 0x13894B, 0xD0F5DF, 140), (0x040208, 0x5A2D8A, 0xE9DCF7, 120),
        (0x020508, 0x1E77C6, 0xD5EBFF, 150), (0x050403, 0x4C3B2E, 0xDCCAB6, 130)]          # can.c RAMP_DEF
def ink(p):
    lo, mid, hi, at = RAMP[p[0]]; lv = p[1]
    a, b, t, n = (lo, hi, lv, 255) if not at else (lo, mid, lv, at) if lv <= at else (mid, hi, lv - at, 255 - at)
    return '#%06X' % sum(((a >> s & 255) + ((b >> s & 255) - (a >> s & 255)) * t // n) << s for s in (0, 8, 16))
G = 0; Am = 2; Rd = 3; Or = 4; Cr = 5; Gr = 6; Vi = 7; Bl = 8
PAINTED = {1: ((G, 226), (Am, 188), (G, 22), (G, 22)), 2: ((G, 20), (G, 20), (G, 238), (Rd, 150)), 3: ((Cr, 128), (Cr, 128), (G, 240), (Am, 188)),
           4: ((Am, 190), (Rd, 148), (G, 240), (G, 22)), 5: ((Gr, 140), (Gr, 70), (G, 240), (G, 240)), 6: ((Vi, 118), (Vi, 118), (G, 240), (Vi, 225)),
           7: ((G, 236), (G, 20), (G, 240), (G, 20)), 8: ((G, 18), (Am, 190), (G, 20), (G, 238))}   # can.c paint_builtin: number field, name field, name, number
def contrast(a, b):
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2] + .05
    return max(lum(a), lum(b)) / min(lum(a), lum(b))
films, group = [], ['', '彩负', '反转', '黑白', '电影', 'LUMIX', '创意']
src = (root / 'core/developer/src/filmdb.c').read_text(encoding='utf-8')
zh = dict(re.findall(r'^\s*"((?:[^"\\]|\\.)*)":\s*"((?:[^"\\]|\\.)*)",', (root / 'port/developer/s9_bridge/sim/gen_zh_font.py').read_text(encoding='utf-8'), re.M))
for i, line in enumerate(re.findall(r'^ (\{"[^\n]*\}),$', src, re.M), 1):
    r = ast.literal_eval(line.replace('{', '[').replace('}', ']'))
    name, brand, stock, desc, process, kind, iso, shelf = r[:8]; painter = r[12]; inks = r[15]; word, num = r[17], r[18]
    bg, band, txt, nm = [ink(p) for p in PAINTED[painter]] if painter else [ink(inks[k]) for k in (0, 1, 3, 4)]
    if brand == 'CINESTILL': stock = 'CineStill ' + stock
    if painter == 2: word, num = 'CINESTILL', '800T'                    # the painted label says more than the table
    if word.endswith(' ' + num): word = word[:-len(num) - 1]
    if contrast(band, txt) < 3: band = bg                              # "cap" labels print the name on the body colour
    assert contrast(band, txt) >= 3 and contrast(bg, nm) >= 2, (stock, band, txt, bg, nm)
    films.append({'id': str(i), 'n': stock, 'br': brand, 'w': word, 'm': num, 'g': group[shelf], 'c': [band, txt, bg, nm],
                  'iso': iso if shelf < 5 or shelf == 6 else 0, 'd': zh[desc], 'a': r[8:12]})
d = pack.read_bytes(); n, ng = struct.unpack_from('<2H', d, 6); tab0 = struct.unpack_from('<I', d, 12)[0]
gname = [d[16 + 20 * k:36 + 20 * k].split(b'\0')[0].decode() for k in range(ng)]
tabs = json.loads(tables.read_text()); at = 16 + 20 * ng
for i in range(n):
    r = d[at + 32 * i:at + 32 * i + 32]; nm = r[:20].split(b'\0')[0].decode(); t = tab0 + struct.unpack_from('<H', r, 22)[0] * 2188
    films.append({'id': f'L{i}', 'n': nm, 'br': gname[r[20]], 'w': nm, 'm': '', 'g': gname[r[20]], 'lut': 1})
    tabs[f'L{i}'] = base64.b64encode(bytes(v * 255 // 63 for v in d[t:t + 2187])).decode()
assert len(tabs) == len(films), (len(tabs), len(films))
out.write_text(json.dumps({'films': films, 'tables': tabs}, ensure_ascii=False), encoding='utf-8')
print(len(films), 'looks', out.stat().st_size // 1024, 'KB')
