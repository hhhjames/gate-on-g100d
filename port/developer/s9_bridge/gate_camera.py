"""gate_camera.py: the drawing of the camera in the menu -> sim/gate_cam.inc

One list of coordinates, 1160 units wide; a theme is another pen, not another picture. The same lists as in design/ui3/stand.js:
front and back of the camera, the lens, the bare mount, and the places a setting works on.
"""
import math
from pathlib import Path

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.svgLib.path import parse_path

HERE = Path(__file__).resolve().parent
FINE = 1.3                                            # how far a curve may be from its corners, units


def disc(x, y, r): return ('disc', x, y, r)


def rr(x, y, w, h, r=0):
    k = .5523 * r
    if not r: return f'M{x} {y}H{x + w}V{y + h}H{x}Z'
    return (f'M{x + r} {y}H{x + w - r}C{x + w - r + k} {y} {x + w} {y + r - k} {x + w} {y + r}V{y + h - r}C{x + w} {y + h - r + k} {x + w - r + k} {y + h} {x + w - r} {y + h}'
            f'H{x + r}C{x + r - k} {y + h} {x} {y + h - r + k} {x} {y + h - r}V{y + r}C{x} {y + r - k} {x + r - k} {y} {x + r} {y}Z')


def comb(x0, x1, y0, y1, n): return ('comb', y0, y1, [(x0 + x1) / 2 - (x1 - x0) / 2 * math.cos(math.pi * i / n) for i in range(1, n)])
def rays(x, y, a, b, n): return ('rays', x, y, a, b, n)


BODY_F = 'M42 232Q42 188 64 186H150V216H326V186H466L472 118Q478 88 496 82L530 20H776L816 82Q836 90 842 118L850 186H1096Q1114 188 1114 208V748Q1114 770 1092 772H420L412 778H98Q44 774 42 746Z'
FRONT = [(0, BODY_F), (1, rr(156, 150, 166, 66, 8)), (1, rr(268, 128, 176, 58, 8)), (2, comb(160, 318, 156, 212, 15)), (2, comb(272, 440, 134, 184, 17)), (1, 'M200 150Q204 142 216 142H262Q274 142 276 150'), (1, 'M92 186Q92 180 100 180H144Q152 180 152 186'),
         (1, 'M552 20V2H574V20M724 20V2H746V20'), (1, 'M492 76H818M470 168H844M464 206H836'), (2, 'M464 206L450 300M836 206L862 300'), (1, 'M842 114H852V184H848'), (1, 'M4 228H42V246H4ZM1114 228H1156V246H1114Z'), (1, 'M326 216Q334 262 322 330V776'),
         (2, 'M44 262Q180 250 318 262'), (1, disc(935, 227, 19)), (1, 'M886 462H970C991.5 462 1009 479.5 1009 501C1009 522.5 991.5 540 970 540H886')]
LENS = [(0, disc(655, 492, 228)), (1, disc(655, 492, 196)), (2, rays(655, 492, 202, 220, 64)), (1, disc(655, 492, 150)), (2, disc(655, 492, 136)), (1, disc(655, 492, 98)), (2, disc(655, 492, 62)), (2, 'M583 496C581 462 602 432 634 424M606 474C607 463 618 450 636 446'), (1, disc(441, 492, 5))]
MOUNT = [(0, disc(655, 492, 228)), (1, disc(655, 492, 218)), (1, disc(655, 492, 160)), (1, rr(548, 408, 214, 166, 6)), (2, rr(574, 430, 158, 120))] + [(1, disc(x, y, 10)) for x, y in [(507, 358), (805, 358), (507, 626), (805, 626), (855, 506)]] + [(1, disc(457, 467, 11))]
BODY_R = 'M48 244Q48 220 70 218H318L324 86Q330 40 372 34H640Q682 40 688 86L694 218H1112Q1132 220 1132 244V776Q1132 798 1108 800H74Q48 798 48 776Z'
REAR = [(0, BODY_R), (1, rr(334, 48, 342, 192, 46)), (1, rr(368, 82, 272, 130, 16)), (1, disc(478, 148, 56)), (2, disc(478, 148, 40)), (2, rr(600, 112, 36, 76, 14)), (1, 'M404 34V18H430V34M584 34V18H610V34'), (1, rr(270, 104, 22, 84, 6)), (2, 'M292 112H322M292 180H320'), (1, rr(716, 158, 176, 58, 8)),
        (2, comb(720, 888, 164, 214, 17)), (1, 'M896 218V206H958V218M972 218Q974 212 984 212H1012Q1022 212 1024 218'), (1, rr(126, 300, 780, 490, 20)), (1, rr(200, 338, 630, 424)), (1, 'M950 248H1110Q1130 250 1130 270V380Q1118 414 1090 416H958Q936 414 936 394V268Q936 250 950 248Z'), (1, disc(1084, 468, 26)),
        (2, 'M1076 458V478L1094 468Z'), (1, disc(1030, 598, 92)), (2, rays(1030, 598, 80, 92, 32)), (1, disc(1030, 598, 66)), (1, disc(1030, 598, 32)), (1, disc(978, 742, 26)), (1, disc(1081, 742, 26)), (1, rr(28, 444, 76, 208, 10)), (2, 'M34 444V386H112V710H34V652'), (1, 'M4 262H48V280H4ZM1132 262H1158V280H1132Z')]
# name: back?, what is lit, and where the line to the setting starts
PART = [('SENSOR', 0, [rr(548, 408, 214, 166, 6)], 762, 470), ('GLASS', 0, [disc(655, 492, 98)], 742, 450), ('MOUNT', 0, [disc(655, 492, 228), disc(655, 492, 196)], 868, 420), ('SHUTTER', 0, [rr(156, 142, 166, 74, 8)], 322, 172), ('REC', 0, [rr(92, 178, 60, 12, 5)], 152, 182),
        ('MODE', 0, [rr(268, 128, 176, 58, 8)], 444, 150), ('FINDER', 0, ['M472 168V118Q478 88 496 82H816Q836 90 842 118V168Z'], 842, 130), ('CARD', 0, ['M96 618H214L232 636V730H96Z'], 232, 690), ('WHOLE', 0, [BODY_F], 1114, 330),
        ('SCREEN', 1, [rr(200, 338, 630, 424)], 830, 470), ('EYE', 1, [rr(368, 82, 272, 130, 16)], 688, 140), ('DISP', 1, [disc(1081, 742, 26)], 1107, 742), ('MENU', 1, [disc(1030, 598, 32)], 1062, 598), ('DEL', 1, [disc(978, 742, 26)], 1004, 742), ('POWER', 1, [rr(896, 204, 62, 14, 4)], 958, 208),
        ('FN3', 1, [rr(270, 104, 22, 84, 6)], 292, 146), ('FN1', 0, [disc(935, 227, 19)], 954, 227), ('SEND', 1, ['M972 218Q974 212 984 212H1012Q1022 212 1024 218Z'], 1024, 214)]


def flat(path):
    """a path as corners: [(points, closed)]"""
    pen = DecomposingRecordingPen({}); parse_path(path, pen); out, cur = [], []
    for op, a in pen.value:
        if op == 'moveTo': cur = [a[0]]
        elif op == 'lineTo': cur.append(a[0])
        elif op in ('qCurveTo', 'curveTo'):
            p = [cur[-1], *a]; n = len(p) - 1
            bend = max(math.dist(p[i], ((p[0][0] * (n - i) + p[-1][0] * i) / n, (p[0][1] * (n - i) + p[-1][1] * i) / n)) for i in range(1, n)); k = max(1, math.ceil(math.sqrt(bend / FINE * .6)))
            for t in range(1, k + 1):
                u = t / k; q = p
                while len(q) > 1: q = [((1 - u) * x0 + u * x1, (1 - u) * y0 + u * y1) for (x0, y0), (x1, y1) in zip(q, q[1:])]
                cur.append(q[0])
        elif op == 'closePath':
            if math.dist(cur[0], cur[-1]) > .5: cur.append(cur[0])
            out.append(cur); cur = []
        elif op == 'endPath': out.append(cur); cur = []
    return out + ([cur] if cur else [])


def outside(line, cx=655, cy=492, r=228):
    """the pieces of a line that the lens does not hide"""
    out, cur = [], []
    for a, b in zip(line, line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; A = dx * dx + dy * dy; B = 2 * ((a[0] - cx) * dx + (a[1] - cy) * dy); C = (a[0] - cx) ** 2 + (a[1] - cy) ** 2 - r * r; D = B * B - 4 * A * C
        ts = [0, 1] + ([t for s in (-1, 1) if 0 < (t := (-B + s * math.sqrt(D)) / (2 * A)) < 1] if D > 0 and A else []); ts.sort()
        for t0, t1 in zip(ts, ts[1:]):
            m = (t0 + t1) / 2; inside = math.dist((a[0] + dx * m, a[1] + dy * m), (cx, cy)) < r
            p, q = (a[0] + dx * t0, a[1] + dy * t0), (a[0] + dx * t1, a[1] + dy * t1)
            if inside:
                if len(cur) > 1: out.append(cur)
                cur = []
            else:
                if not cur: cur = [p]
                cur.append(q)
    return out + ([cur] if len(cur) > 1 else [])


LINE, DISC, RAYS, COMB, END = 0, 1, 2, 3, 4


def ops(things, hide=False):
    out = []
    for kind, s in things:
        if isinstance(s, tuple):
            if s[0] == 'disc': out += [DISC << 8 | kind, *map(round, s[1:])]
            elif s[0] == 'rays': out += [RAYS << 8 | kind, *map(round, s[1:])]
            else: out += [COMB << 8 | kind, len(s[3]), round(s[1]), round(s[2]), *map(round, s[3])]
            continue
        for line in flat(s):
            for p in (outside(line) if hide else [line]):
                out += [LINE << 8 | kind, len(p)] + [round(v) for xy in p for v in xy]
    return out + [END << 8]


def write():
    out = ['/* generated by gate_camera.py: the camera as a drawing, 1160 units wide. kind: 0 outline, 1 line, 2 fine line */',
           'enum { CAM_LINE, CAM_DISC, CAM_RAYS, CAM_COMB, CAM_END };   /* kind | what << 8, then: points, x, y ... | x, y, r | x, y, from, to, rays | lines, y0, y1, x ... */']
    total = 0
    def table(name, v):
        nonlocal total
        total += 2 * len(v); out.append(f'static const short {name}[{len(v)}] = {{ ' + ','.join(map(str, v)) + ' };')
    table('CAM_FRONT', ops(FRONT, True)); table('CAM_LENS', ops(LENS)); table('CAM_MOUNT', ops(MOUNT)); table('CAM_REAR', ops(REAR)); table('CAM_BODY_F', ops([(0, BODY_F)])); table('CAM_BODY_R', ops([(0, BODY_R)]))
    table('CAM_COS', [round(1024 * math.cos(2 * math.pi * i / 64)) for i in range(65)])
    for name, back, what, x, y in PART: table('PART_' + name, ops([(0, w) for w in what]))
    out.append('static const struct { const short *what; short x, y, back; } PARTS[P_N] = { ' + ', '.join(f'[P_{n}] = {{ PART_{n}, {x}, {y}, {b} }}' for n, b, _, x, y in PART) + ' };')
    (HERE / 'sim/gate_cam.inc').write_text('\n'.join(out) + '\n', encoding='utf8', newline='\n'); print('camera', total, 'bytes')


if __name__ == '__main__': write()
