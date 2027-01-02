"""gate_camera.py: the drawing of the camera in the menu -> sim/gate_cam.inc

One list of coordinates, 1160 units wide; a theme is another pen, not another picture. Measured on straight photographs of the front and
the back (1072 units = the 115.6 mm of the body). Things are listed from the far ones to the near ones: a solid thing hides the lines of
everything before it, so that no line has to be cut by hand.
"""
import math
from pathlib import Path

from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.svgLib.path import parse_path

HERE = Path(__file__).resolve().parent
FINE = .4                                             # how far a curve may be from its corners, units (.14 pixel)
EDGE, LINE_, THIN, HAIR = 0, 1, 2, 3                  # the four strengths of a line


def rr(x, y, w, h, r=0):
    k = .5523 * r
    if not r: return f'M{x} {y}H{x + w}V{y + h}H{x}Z'
    return (f'M{x + r} {y}H{x + w - r}C{x + w - r + k} {y} {x + w} {y + r - k} {x + w} {y + r}V{y + h - r}C{x + w} {y + h - r + k} {x + w - r + k} {y + h} {x + w - r} {y + h}'
            f'H{x + r}C{x + r - k} {y + h} {x} {y + h - r + k} {x} {y + h - r}V{y + r}C{x} {y + r - k} {x + r - k} {y} {x + r} {y}Z')


def disc(x, y, r): return ('disc', x, y, r)
def rays(x, y, a, b, n): return ('rays', x, y, a, b, n)
def comb(x0, x1, y0, y1, n): return ('comb', y0, y1, [(x0 + x1) / 2 - (x1 - x0) / 2 * math.cos(math.pi * i / n) for i in range(1, n)])      # the ribs of a dial, seen from the side
def polar(x, y, r, deg): return x + r * math.cos(math.radians(deg)), y + r * math.sin(math.radians(deg))
def spoke(x, y, a, b, deg): return 'M{:.1f} {:.1f}L{:.1f} {:.1f}'.format(*polar(x, y, a, deg), *polar(x, y, b, deg))
def arc(x, y, r, a, b, step=6):
    n = max(2, math.ceil(abs(b - a) / step)); return 'M' + 'L'.join('{:.1f} {:.1f}'.format(*polar(x, y, r, a + (b - a) * i / n)) for i in range(n + 1))


CX, CY = 655, 492                                     # the middle of the mount
RING = 230
BODY_F = ('M42 750V206Q43 188 62 187H463L470 150L475 112Q477 92 493 84L487 78V66L519 22H782L815 66V78L809 84Q827 92 830 112L835 150L843 187H1094Q1112 188 1112 206V750'
          'Q1108 768 1072 773H410Q300 775 240 778Q110 780 74 771Q46 764 42 750Z')
HOUSING = 'M458 210L463 187L470 150L475 112Q477 92 493 84L487 78V66L519 22H782L815 66V78L809 84Q827 92 830 112L835 150L844 210H838L858 304H450L475 210Z'      # the viewfinder from the front
# (strength, what, solid?)
FRONT = [
    (LINE_, 'M42 228H19Q5 230 3 238Q5 247 19 249H42', 0), (HAIR, 'M14 231V247M35 228V249', 0), (LINE_, 'M1112 227H1118V251H1112', 0), (LINE_, 'M1118 230H1140Q1153 232 1155 239Q1153 247 1140 249H1118', 0), (HAIR, 'M1144 232V248', 0),      # lugs of the strap
    (LINE_, 'M42 401Q35 403 35 412V662Q36 672 42 674', 0), (LINE_, 'M1112 266Q1119 290 1118 328L1113 338', 0),                # the doors, seen from the side
    (LINE_, 'M832 115H844Q849 116 849 121V180Q848 185 843 186H832', 0), (HAIR, 'M834 124H849M834 132H849M834 141H849M834 150H849M834 159H849M834 168H849M834 177H849', 0),      # the dioptre dial
    (EDGE, BODY_F, 1),
    (LINE_, 'M90 187Q92 182 101 182H143Q151 182 153 187', 0), (LINE_, 'M962 187Q964 183 973 183H1009Q1018 183 1020 187', 0),   # the red button, the button for sending
    (LINE_, 'M330 187V222', 0), (LINE_, 'M43 227C100 219 220 216 330 222', 0),                                                  # the step in which the front dial lies
    (LINE_, 'M276 128H434L442 140V187H268V140Z', 1), (HAIR, 'M268 140H442', 0), (THIN, comb(268, 442, 140, 184, 30), 0),       # the mode dial
    (LINE_, 'M197 153Q199 146 210 146H266Q276 146 278 153', 1),                                                                 # the shutter button
    (LINE_, 'M166 153H312L321 164V217H156V164Z', 1), (HAIR, 'M156 164H321', 0), (THIN, comb(156, 321, 164, 214, 28), 0),       # the front dial
    (HAIR, 'M330 228H463M848 228H1112M338 266H458M850 266H1112', 0), (HAIR, 'M1080 266V755', 0),                                # the seams of the covers, the edge where the front turns to the side
    (THIN, 'M42 267C110 258 220 257 336 263', 0), (LINE_, 'M330 222Q337 246 336 300V756', 0), (HAIR, 'M284 262C290 330 286 420 284 470V758', 0),      # the grip
    (THIN, 'M42 751Q60 758 110 760Q210 764 300 757Q320 755 346 755H1072Q1100 754 1112 749', 0), (THIN, 'M402 773Q405 779 411 779Q417 779 419 773', 0),      # the base
    (LINE_, 'M552 22V3H573L576 16V22M744 22V3H723L718 16V22', 0), (THIN, 'M531 22V16H552M576 16H718M744 16H768V22', 0),        # the hot shoe
    (EDGE, HOUSING, 1), (THIN, 'M488 71H814', 0), (LINE_, 'M487 78H815', 0), (THIN, 'M524 84H778M493 84H524V78M809 84H778V78', 0),      # the lid of the flash and its gap
    (LINE_, 'M467 169H838', 0), (THIN, 'M458 210H844', 0), (THIN, 'M478 210L456 300M835 210L852 300', 0),
    (LINE_, disc(933, 228, 20), 1), (THIN, disc(933, 228, 14), 0), (HAIR, arc(933, 228, 9, 190, 280), 0),                       # the lamp
    (LINE_, 'M880 463H972C994 463 1009 480 1009 501C1009 522 994 540 972 540H880Z', 1), (HAIR, 'M890 470H970C989 471 1002 484 1002 501C1002 518 989 532 970 533H890', 0),      # the button that lets the lens go
    (THIN, arc(CX, CY, 246, 156, 232), 0),                                                                                     # the shoulder beside the mount
    (None, disc(CX, CY, RING), 1)]
TABS = ((-84, -32), (35, 90), (156, 209))             # the three claws of the bayonet
MOUNT = [(EDGE, disc(CX, CY, RING), 0), (THIN, disc(CX, CY, 222), 0), (LINE_, disc(CX, CY, 179), 0), (LINE_, disc(CX, CY, 160), 0)]
MOUNT += [(LINE_, spoke(CX, CY, 160, 179, d), 0) for d in (-84, -32, 35, 156, 209)] + [(HAIR, arc(CX, CY, 170, a + 2, b - 2), 0) for a, b in ((-84, -32), (156, 209))] + [(HAIR, arc(CX, CY, 170, 37, 54), 0)]
MOUNT += [(LINE_, spoke(CX, CY, 165, 175, 57 + 6.6 * i), 0) for i in range(11)]                                                 # the eleven contacts
MOUNT += [(THIN, disc(x, y, 10), 0) for x, y in ((507, 358), (805, 358), (507, 626), (805, 626))] + [(HAIR, f'M{x - 6} {y - 6}L{x + 6} {y + 6}', 0) for x, y in ((507, 358), (805, 358), (507, 626), (805, 626))]
MOUNT += [(THIN, disc(852, 506, 8), 0), (LINE_, disc(457, 468, 10), 0), (LINE_, disc(457, 468, 4), 0)]                          # the pin, the red dot
MOUNT += [(LINE_, rr(546, 404, 212, 172, 8), 0), (HAIR, rr(556, 414, 192, 152, 4), 0), (LINE_, rr(573, 430, 160, 120), 0), (HAIR, 'M596 518L664 450M610 532L700 442M640 530L700 470', 0)]      # the sensor
IRIS = [(HAIR, 'M{:.1f} {:.1f}L{:.1f} {:.1f}'.format(*polar(CX, CY, 34, d), *polar(CX, CY, 63, d + 82)), 0) for d in range(0, 357, 51)]      # the seven blades
LENS = [(EDGE, disc(CX, CY, RING), 0), (THIN, rays(CX, CY, 214, 226, 128), 0), (LINE_, disc(CX, CY, 210), 0), (HAIR, disc(CX, CY, 203), 0), (THIN, disc(CX, CY, 166), 0), (LINE_, disc(CX, CY, 158), 0), (HAIR, disc(CX, CY, 150), 0), (HAIR, disc(CX, CY, 142), 0),
        (THIN, disc(CX, CY, 126), 0), (LINE_, disc(CX, CY, 104), 0), (HAIR, disc(CX, CY, 97), 0), (THIN, disc(CX, CY, 66), 0)] + IRIS + [
        (THIN, arc(CX, CY, 84, 186, 250) + 'L' + arc(CX, CY, 73, 246, 190)[1:] + 'Z', 0), (HAIR, arc(CX, CY, 84, 20, 62), 0), (THIN, disc(470, 492, 6), 0)]

BODY_R = 'M48 784V232Q50 217 70 216H310L318 196L326 92Q329 60 362 44L371 22H644L652 44Q684 60 687 96L694 190L703 216H1116Q1132 218 1132 232V784Q1126 797 1090 800H100Q52 797 48 784Z'
WINDOW = 'M402 82H602C630 84 643 98 643 130V176C643 200 630 211 604 211H398C376 210 367 196 367 168V124C369 97 382 84 402 82Z'
WHEEL = 1030, 596
REAR = [
    (LINE_, 'M48 259H20Q5 261 3 269Q5 277 19 279L40 282H48', 0), (HAIR, 'M14 262V277M40 259V282', 0), (LINE_, 'M1132 261H1149Q1157 263 1157 269Q1156 276 1146 278L1132 280', 0), (HAIR, 'M1148 262V277', 0),
    (LINE_, 'M48 286Q38 296 39 330Q40 358 48 366', 0),
    (LINE_, 'M318 91H303Q293 92 293 103V184Q295 196 307 198H318', 0), (LINE_, rr(269, 100, 24, 87, 4), 0), (HAIR, 'M270 108H293M270 117H293M270 126H293M270 135H293M270 144H293M270 153H293M270 162H293M270 171H293M270 180H293', 0),      # the dioptre dial
    (LINE_, 'M868 216V208Q870 203 880 203H895V200H918V205L922 216', 0), (LINE_, 'M962 216Q964 212 972 212H1012Q1020 212 1022 216', 0), (LINE_, 'M231 216Q233 212 241 212H269Q277 212 279 216', 0),      # the switch, Fn1, the button for the viewfinder
    (LINE_, 'M724 157H884L892 167V216H716V167Z', 1), (HAIR, 'M716 167H892', 0), (THIN, comb(716, 892, 167, 214, 30), 0),
    (EDGE, BODY_R, 1),
    (LINE_, 'M404 22V2H425L433 22M606 22V2H585V22', 0), (THIN, 'M396 22V17H404M431 17H585M606 17H616V22', 0),
    (HAIR, 'M52 256H318M694 256H936M50 297H125M906 297H936', 0), (THIN, 'M326 196L308 236H336M688 196L704 236H680', 0),
    (EDGE, 'M382 36H622C658 38 682 62 686 98L694 190C696 232 668 256 628 256H378C338 256 314 232 318 190L326 92C330 58 350 38 382 36Z', 1),                            # the eyecup
    (HAIR, 'M392 62H612C642 64 660 82 662 112L666 186C667 214 650 230 622 231H386C358 230 343 214 344 186L348 108C351 80 366 64 392 62Z', 0), (LINE_, WINDOW, 0),
    (THIN, disc(476, 151, 58), 0), (LINE_, disc(476, 151, 45), 0), (HAIR, rr(450, 133, 53, 40), 0), (THIN, 'M427 146C429 126 441 110 461 102C455 114 448 128 444 146Z', 0), (THIN, rr(598, 118, 38, 68, 18), 0),
    (LINE_, rr(31, 384, 82, 326, 9), 1), (LINE_, rr(26, 443, 80, 208, 11), 1), (HAIR, 'M34 458V640M98 458V640', 0),             # the door of the sockets
    (THIN, 'M925 776V428Q926 414 938 411M1068 409H1106Q1125 411 1126 428V776', 0),
    (LINE_, 'M954 245H1104Q1124 246 1126 266V338Q1126 358 1114 377Q1096 399 1066 406Q1050 412 1036 416H958Q936 412 936 392V268Q938 248 954 245Z', 1), (HAIR, 'M962 253H1104Q1117 255 1118 268V336Q1117 354 1108 370', 0), (HAIR, 'M945 274V396', 0),      # where the thumb rests
    (THIN, 'M895 500H924V599H895', 0), (LINE_, rr(125, 298, 781, 501, 18), 1), (THIN, rr(137, 311, 758, 475, 12), 0), (LINE_, rr(200, 338, 630, 424, 4), 0),      # the screen: a window, the picture shows through it
    (THIN, 'M48 785Q56 788 80 788H125M906 786H1132', 0),
    (LINE_, disc(1084, 467, 27), 0), (THIN, rr(1070, 456, 28, 22), 0), (THIN, 'M1081 461V473L1090 467Z', 0),
    (LINE_, disc(*WHEEL, 93), 0), (THIN, rays(*WHEEL, 84, 91, 64), 0), (THIN, disc(*WHEEL, 80), 0), (LINE_, disc(*WHEEL, 64), 0), (LINE_, disc(*WHEEL, 33), 0), (HAIR, disc(*WHEEL, 28), 0),
    (THIN, spoke(*WHEEL, 44, 53, 0), 0), (THIN, spoke(*WHEEL, 44, 53, 90), 0), (THIN, spoke(*WHEEL, 44, 53, 180), 0), (THIN, spoke(*WHEEL, 44, 53, 270), 0),
    (LINE_, disc(978, 741, 27), 0), (THIN, 'M966 734L990 729M969 738L973 755H985L989 736', 0), (LINE_, disc(1081, 741, 27), 0), (THIN, 'M1071 741H1091', 0)]
# the word on the front: the shape of the maker's name as it stands on the camera, 531 to 768 units from the left, 103 to 149 from above
WORD = ('M294.86 99.79 325.7 53.1 325.59 62.31V99.68H344V24.09H325.7L285.22 84.9L245.61 24.09H227.3V99.68H245.72V62.31L245.61 53.1L276.45 99.79H294.86ZM0 0V94.97C0 98.29 2.25 99.89 5.14 99.89H91.76V86.51H23.98C22.16 86.51 21.41 85.33 21.41 83.08V0L0 0Z'
        'M192.08 99.89C197.11 99.89 198.39 97.97 200.96 94.75C203.53 91.54 207.28 82.66 207.28 72.48V24.3H188.87V69.16C188.87 75.37 188.87 81.58 186.51 83.94C184.15 86.3 180.73 86.83 175.05 86.83H136.94C131.16 86.83 127.84 86.4 125.48 83.94C123.13 81.58 123.13 75.37 123.13 69.16V24.3H104.71V72.48'
        'C104.71 82.66 108.57 91.54 111.03 94.75C113.6 97.97 114.78 99.89 119.91 99.89L192.08 99.89ZM387.26 99.89H368.84V24.3H387.26V99.89ZM513.92 99.68L468.63 60.6L510.81 24.3H487.47L456.85 50.54L426.45 24.2H403L445.4 60.71L400 100H423.34L457.07 70.77L490.69 99.89L513.92 99.68Z')
WORD_AT = 530.7, 101.5, .464                          # so that feet and heads of the letters stand on whole pixels
# name: back?, what is lit, and where the line to the setting starts
PART = [('SENSOR', 0, [rr(546, 404, 212, 172, 8)], 758, 470), ('GLASS', 0, [disc(CX, CY, 104)], 749, 448), ('MOUNT', 0, [disc(CX, CY, RING), disc(CX, CY, 203)], 871, 418), ('SHUTTER', 0, ['M197 153Q199 146 210 146H266Q276 146 278 153H312L321 164V217H156V164L166 153Z'], 321, 176),
        ('REC', 0, ['M90 187Q92 182 101 182H143Q151 182 153 187Z'], 153, 184), ('MODE', 0, ['M276 128H434L442 140V187H268V140Z'], 442, 152), ('FINDER', 0, ['M467 169L470 150L475 112Q477 92 493 84L487 78V66L519 22H782L815 66V78L809 84Q827 92 830 112L835 150L838 169Z'], 829, 110),
        ('CARD', 0, ['M96 618H214L232 636V730H96Z'], 232, 690), ('WHOLE', 0, [BODY_F], 1112, 330),
        ('SCREEN', 1, [rr(200, 338, 630, 424, 4)], 830, 470), ('EYE', 1, [WINDOW], 643, 140), ('DISP', 1, [disc(1081, 741, 27)], 1108, 741), ('MENU', 1, [disc(*WHEEL, 33)], 1063, 596), ('DEL', 1, [disc(978, 741, 27)], 1005, 741),
        ('POWER', 1, ['M868 216V208Q870 203 880 203H895V200H918V205L922 216Z'], 922, 208), ('FN3', 1, ['M231 216Q233 212 241 212H269Q277 212 279 216Z'], 279, 214), ('FN1', 1, ['M962 216Q964 212 972 212H1012Q1020 212 1022 216Z'], 1022, 214),
        ('SEND', 0, ['M962 187Q964 183 973 183H1009Q1018 183 1020 187Z'], 1020, 185), ('BACK', 1, [BODY_R, rr(200, 338, 630, 424, 4)], 1132, 330)]


def flat(path, fine=FINE):
    """a path as corners: [points]; closed ones end where they began"""
    pen = DecomposingRecordingPen({}); parse_path(path, pen); out, cur = [], []
    for op, a in pen.value:
        if op == 'moveTo': cur = [a[0]]
        elif op == 'lineTo': cur.append(a[0])
        elif op in ('qCurveTo', 'curveTo'):
            p = [cur[-1], *a]; n = len(p) - 1
            bend = max(math.dist(p[i], ((p[0][0] * (n - i) + p[-1][0] * i) / n, (p[0][1] * (n - i) + p[-1][1] * i) / n)) for i in range(1, n)); k = max(1, math.ceil(math.sqrt(bend / fine * .6)))
            for t in range(1, k + 1):
                u = t / k; q = p
                while len(q) > 1: q = [((1 - u) * x0 + u * x1, (1 - u) * y0 + u * y1) for (x0, y0), (x1, y1) in zip(q, q[1:])]
                cur.append(q[0])
        elif op == 'closePath':
            if math.dist(cur[0], cur[-1]) > .05: cur.append(cur[0])
            out.append(cur); cur = []
        elif op == 'endPath': out.append(cur); cur = []
    return out + ([cur] if cur else [])


def ring(x, y, r, n=72): return [polar(x, y, r, 360 * i / n) for i in range(n + 1)]
def corners(s):
    """anything as lines"""
    if not isinstance(s, tuple): return flat(s)
    if s[0] == 'disc': return [ring(*s[1:])]
    if s[0] == 'rays': return [[polar(s[1], s[2], r, 360 * i / s[5]) for r in s[3:5]] for i in range(s[5])]
    return [[(x, s[1]), (x, s[2])] for x in s[3]]


def inside(p, poly):
    x, y = p; hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:]):
        if (y0 <= y) != (y1 <= y) and x < x0 + (x1 - x0) * (y - y0) / (y1 - y0): hit = not hit
    return hit


def outside(line, poly):
    """the pieces of a line that a solid thing does not hide; what runs along its edge stays"""
    out, cur = [], []
    for a, b in zip(line, line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]; ts = [0, 1]
        for c, d in zip(poly, poly[1:]):
            ex, ey = d[0] - c[0], d[1] - c[1]; det = dx * ey - dy * ex
            if abs(det) < 1e-9: continue
            t = ((c[0] - a[0]) * ey - (c[1] - a[1]) * ex) / det; u = ((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / det
            if 0 < t < 1 and 0 <= u <= 1: ts.append(t)
        ts.sort()
        for t0, t1 in zip(ts, ts[1:]):
            if (t1 - t0) * math.hypot(dx, dy) < .02: continue
            m = (t0 + t1) / 2; p, q = (a[0] + dx * t0, a[1] + dy * t0), (a[0] + dx * t1, a[1] + dy * t1)
            if inside((a[0] + dx * m, a[1] + dy * m), poly):
                if len(cur) > 1: out.append(cur)
                cur = []
            else:
                if not cur or math.dist(cur[-1], p) > .05:
                    if len(cur) > 1: out.append(cur)
                    cur = [p]
                cur.append(q)
    return out + ([cur] if len(cur) > 1 else [])


def drawn(things):
    """[(strength, a whole disc / rays / comb, or None, its lines)], without what is hidden"""
    out = []
    for kind, s, solid in things:
        lines = corners(s)
        if solid:
            poly = lines[0] if lines[0][0] == lines[0][-1] else lines[0] + [lines[0][0]]; left = []
            for k, whole, old in out:
                new = [p for l in old for p in outside(l, poly)]
                same = whole is not None and abs(sum(math.dist(*q) for l in old for q in zip(l, l[1:])) - sum(math.dist(*q) for l in new for q in zip(l, l[1:]))) < 2
                if new: left.append((k, whole if same else None, old if same else new))
            out = left
        if kind is not None: out.append((kind, s if isinstance(s, tuple) else None, lines))
    return out


LINE, DISC, RAYS, COMB, END = 0, 1, 2, 3, 4


def tidy(line):
    """whole units, without corners that are none"""
    p = []
    for x, y in line:
        q = round(x), round(y)
        if not p or q != p[-1]: p.append(q)
    i = 1
    while i < len(p) - 1:
        (ax, ay), (bx, by), (cx, cy) = p[i - 1:i + 2]
        if (bx - ax) * (cy - by) == (by - ay) * (cx - bx) and (bx - ax) * (cx - bx) + (by - ay) * (cy - by) > 0: del p[i]
        else: i += 1
    return p


def ops(things):
    out = []
    for kind, s, lines in drawn(things):
        if s and s[0] == 'disc': out += [DISC << 8 | kind, *map(round, s[1:])]; continue
        if s and s[0] == 'rays': out += [RAYS << 8 | kind, *map(round, s[1:])]; continue
        if s: out += [COMB << 8 | kind, len(s[3]), round(s[1]), round(s[2]), *map(round, s[3])]; continue
        for l in lines:
            p = tidy(l)
            if len(p) > 1 and (len(p) > 2 or math.dist(*p) > 2): out += [LINE << 8 | kind, len(p)] + [v for xy in p for v in xy]
    return out + [END << 8]


def word():
    """the letters as closed corners in 1/16 unit: points, x, y ... 0"""
    x0, y0, k = WORD_AT; out = []
    for l in flat(WORD, 1.2):
        p = [(round((x0 + x * k) * 16), round((y0 + y * k) * 16)) for x, y in l]; assert p[0] == p[-1]; p = [a for i, a in enumerate(p) if i == 0 or a != p[i - 1]]
        out += [len(p)] + [v for xy in p for v in xy]
    return out + [0]


def write():
    out = ['/* generated by gate_camera.py: the camera as a drawing, 1160 units wide. kind: 0 outline, 1 line, 2 thin line, 3 hair */',
           'enum { CAM_LINE, CAM_DISC, CAM_RAYS, CAM_COMB, CAM_END };   /* kind | what << 8, then: points, x, y ... | x, y, r | x, y, from, to, rays | lines, y0, y1, x ... */']
    total = 0
    def table(name, v):
        nonlocal total
        assert all(-32768 <= x < 32768 for x in v); total += 2 * len(v); out.append(f'static const short {name}[{len(v)}] = {{ ' + ','.join(map(str, v)) + ' };')
    table('CAM_FRONT', ops(FRONT)); table('CAM_LENS', ops(LENS)); table('CAM_MOUNT', ops(MOUNT)); table('CAM_REAR', ops(REAR)); table('CAM_BODY_F', ops([(0, BODY_F, 0)])); table('CAM_BODY_R', ops([(0, BODY_R, 0)])); table('CAM_WORD', word())
    table('CAM_COS', [round(1024 * math.cos(2 * math.pi * i / 64)) for i in range(65)])
    for name, back, what, x, y in PART: table('PART_' + name, ops([(0, w, 0) for w in what]))
    out.append('static const struct { const short *what; short x, y, back; } PARTS[P_N] = { ' + ', '.join(f'[P_{n}] = {{ PART_{n}, {x}, {y}, {b} }}' for n, b, _, x, y in PART) + ' };')
    (HERE / 'sim/gate_cam.inc').write_text('\n'.join(out) + '\n', encoding='utf8', newline='\n'); print('camera', total, 'bytes')


if __name__ == '__main__': write()
