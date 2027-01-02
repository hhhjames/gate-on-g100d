"""battery_figures.py: the figures under the battery of the live view -> port/developer/s9_bridge/sim/gate_batt_figures.h

0, 1, 2, 5, 7 in cells of 12 x 20 and the per cent sign in one of 20 x 20, two bits a pixel: 0 nothing, 1 the dark edge, 2 half,
3 white. Barlow Condensed SemiBold, like the labels of Gate (SIL OFL 1.1, from design/ui/assets.json).
"""
import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parents[1]
OUT = HERE / 'port/developer/s9_bridge/sim/gate_batt_figures.h'
H, CAP, BIG = 20, 17, 8                                # rows, height of a figure, drawn so many times larger


def font():
    data = base64.b64decode(json.loads((HERE / 'design/ui/assets.json').read_text())['BarlowCondensed-SemiBold'])
    for size in range(CAP * BIG, 3 * CAP * BIG):
        f = ImageFont.truetype(io.BytesIO(data), size)
        x0, y0, x1, y1 = f.getbbox('0')
        if y1 - y0 >= CAP * BIG:
            return f


def cell(f, c, w):
    x0, y0, x1, y1 = f.getbbox(c)
    im = Image.new('L', (w * BIG, H * BIG))
    ImageDraw.Draw(im).text(((w * BIG - (x1 - x0)) // 2 - x0, BIG - y0 + (CAP * BIG - (y1 - y0)) // 2), c, 255, f)
    a = np.asarray(im.resize((w, H), Image.BOX)).astype(int)
    edge = np.zeros_like(a)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            edge = np.maximum(edge, np.roll(np.pad(a, 1), (dy, dx), (0, 1))[1:-1, 1:-1])
    return np.where(a > 170, 3, np.where(a > 72, 2, np.where(edge > 72, 1, 0)))


def packed(a):
    a = np.pad(a, ((0, 0), (0, -a.shape[1] % 4))).reshape(-1, 4)
    return [int(p[0] | p[1] << 2 | p[2] << 4 | p[3] << 6) for p in a]


def main():
    f = font()
    data = [v for c in '01257' for v in packed(cell(f, c, 12))] + packed(cell(f, '%', 20))
    rows = [','.join(map(str, data[i:i + 30])) for i in range(0, len(data), 30)]
    text = '/* made by tools/battery_figures.py: 0 1 2 5 7 of 12 x 20, then %% of 20 x 20, two bits a pixel */\nstatic const unsigned char BATT_FIG[%d] = {\n%s };\n' % (len(data), ',\n'.join(rows))
    OUT.write_bytes(text.encode())
    if len(sys.argv) > 1:
        im = np.hstack([cell(f, c, 20 if c == '%' else 12) for c in '100%75%50%20%5%'])
        Image.fromarray(np.take(np.array([90, 0, 140, 255], np.uint8), im)).resize((im.shape[1] * 6, H * 6), Image.NEAREST).save(sys.argv[1])


if __name__ == '__main__':
    main()
