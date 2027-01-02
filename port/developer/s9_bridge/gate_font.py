"""gate_font.py [app font folder]: the outlines of the Gate panel -> sim/gate_font.inc

Latin and digits: Barlow Medium, labels: Barlow Condensed SemiBold (both SIL OFL 1.1, from design/ui/assets.json).
Chinese: only the characters in the texts of SOURCES, Glow Sans SC Medium (SIL OFL 1.1, from design/ui2/fonts.json), and the
common signs of LUT names in sim/gate_words.txt. Run it again after a text has changed; a sign that is missing in fonts.json is
added by design/ui2/export_fonts.py <font folder of the 片门 app> "Gate UI|500".
Every point is 3 bytes: x + 64 (11 bits), y + 256 (11 bits), on the curve, last point of its contour; 1000 units = 1 em.
"""
import base64
import io
import json
import re
from pathlib import Path

from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parents[2] / 'design'
SOURCES = 'gate_main.c gate_g100d.inc gate_films.inc gate_menu.inc gate_recipes.inc gate_rows.inc gate_i18n.c feat_g100d.c gate_tables.inc'.split()
LATIN = ''.join(chr(c) for c in range(33, 127) if chr(c) not in '"$;<=>@[\\]^_`{|}~') + '·−×'
LABEL = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-.+/'


def outline(font, cp, tabular, error=0):
    error = error or (3.0 if cp > 0x3000 else 1.2)     # thousandths of an em
    glyphs, name = font.getGlyphSet(), font.getBestCmap()[cp]
    name = tabular.get(name, name)
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(Cu2QuPen(pen, error * font['head'].unitsPerEm / 1000, all_quadratic=True))
    k, out, cur = 1000 / font['head'].unitsPerEm, [], []
    for op, args in pen.value:
        if op == 'moveTo':
            cur = [(*args[0], 1)]
        elif op == 'lineTo':
            cur.append((*args[0], 1))
        elif op == 'qCurveTo':
            if args[-1] is None:                       # a contour without a point on the curve: begin half way between two controls
                (ax, ay), (bx, by) = args[0], args[-2]
                cur = [((ax + bx) / 2, (ay + by) / 2, 1)] + [(*p, 0) for p in args[:-1]]
            else:
                cur += [(*p, 0) for p in args[:-1]] + [(*args[-1], 1)]
        elif op in ('closePath', 'endPath'):
            pts = [(round(x * k), round(y * k), on) for x, y, on in cur]
            if len(pts) > 1 and pts[0][:2] == pts[-1][:2] and pts[-1][2]:
                pts.pop()
            keep = []                                # a point in the middle of its two control points is implied
            for i, (x, y, on) in enumerate(pts):
                (ax, ay, a), (bx, by, b) = pts[i - 1], pts[(i + 1) % len(pts)]
                if i and on and not a and not b and abs(ax + bx - 2 * x) <= 2 and abs(ay + by - 2 * y) <= 2:
                    continue
                keep.append((x, y, on))
            assert keep[0][2], chr(cp)
            out.append(keep)
    return round(font['hmtx'][name][0] * k), out


def tnum(font):
    if 'GSUB' not in font:
        return {}
    gsub = font['GSUB'].table
    look = {i for f in gsub.FeatureList.FeatureRecord if f.FeatureTag == 'tnum' for i in f.Feature.LookupListIndex}
    out = {}
    for i in look:
        for st in gsub.LookupList.Lookup[i].SubTable:
            out.update(getattr(getattr(st, 'ExtSubTable', st), 'mapping', {}))
    return out


def table(name, parts):
    data, rows, sizes = bytearray(), [], []
    for font, text in parts:
        tab = tnum(font)
        for ch in text:
            adv, contours = outline(font, ord(ch), tab)
            start = len(data)
            for c in contours:
                for i, (x, y, on) in enumerate(c):
                    assert 0 <= x + 64 < 2048 and 0 <= y + 256 < 2048, ch
                    v = (x + 64) << 13 | (y + 256) << 2 | on << 1 | (i == len(c) - 1)
                    data += v.to_bytes(3, 'little')
            rows.append((ord(ch), adv, start, len(data)))
            sizes.append(len(data) - start)
    rows.sort()
    assert len(data) < 3 * 65536 and len({r[0] for r in rows}) == len(rows)
    lines = [f'static const gf_glyph {name}[] = {{']
    lines += ['    ' + ' '.join('{%d,%d,%d,%d},' % (cp, adv, a // 3, (b - a) // 3) for cp, adv, a, b in rows[i:i + 8]) for i in range(0, len(rows), 8)]
    lines += ['};', f'static const u8 {name}_pts[] = {{']
    lines += ['    ' + ''.join(f'{b},' for b in data[i:i + 40]) for i in range(0, len(data), 40)] + ['};']
    print(name, len(rows), 'glyphs', len(data) + 8 * len(rows), 'bytes; biggest', max(sizes))
    return lines


def texts():
    out = []
    for name in SOURCES:
        code = re.sub(r'/\*.*?\*/', '', (HERE / 'sim' / name).read_text(encoding='utf8'), flags=re.S)
        out += [c for text in re.findall(r'"((?:[^"\\\n]|\\.)*)"', code) for c in text if ord(c) > 0x3000]
    out += [c for c in (HERE / 'sim/gate_words.txt').read_text(encoding='utf8') if ord(c) > 0x3000]
    return ''.join(sorted(set(out)))


def load(blob):
    return TTFont(io.BytesIO(base64.b64decode(blob)))


if __name__ == '__main__':
    old, new = json.loads((DESIGN / 'ui/assets.json').read_text()), json.loads((DESIGN / 'ui2/fonts.json').read_text())
    zh = texts()
    otf = HERE.parents[2] / 'toolbox/web/gate_ui_medium.otf'
    zh_font = TTFont(str(otf)) if otf.is_file() else load(new['Gate UI|500'])
    out = ['/* generated by gate_font.py: Barlow, Barlow Condensed, Glow Sans SC; SIL Open Font License 1.1 */',
           'typedef struct { u16 cp, adv, off, n; } gf_glyph;']
    out += table('GF_TEXT', [(load(old['Barlow-Medium']), LATIN), (zh_font, zh)])
    out += table('GF_LABEL', [(load(old['BarlowCondensed-SemiBold']), LABEL)])
    (HERE / 'sim/gate_font.inc').write_text('\n'.join(out) + '\n', encoding='utf8', newline='\n')
