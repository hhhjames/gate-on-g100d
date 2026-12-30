"""Draws icon.ico and web/icon.png using the official 片门 GATE Dark EVF identity mark (Panel 01)."""
from pathlib import Path

from PIL import Image, ImageDraw

HERE, N = Path(__file__).resolve().parent, 1024
im = Image.new('RGBA', (N, N), (0, 0, 0, 0))
d = ImageDraw.Draw(im)

# Rounded dark EVF background plate with crisp subtle bezel rim
d.rounded_rectangle((32, 32, N - 33, N - 33), 210, fill='#0F110E', outline='#2D312B', width=10)

INK = '#F3F4EF'
LIME = '#C8FF2E'

# Centered 580x580 optical gate mark
M = 580
X0 = (N - M) / 2.0
Y0 = (N - M) / 2.0
S = M / 100.0


def box(x, y, w, h, fill):
    d.rectangle((round(X0 + x * S), round(Y0 + y * S), round(X0 + (x + w) * S), round(Y0 + (y + h) * S)), fill=fill)


# 4 corner L-brackets
t, a = 8.8, 25.5
box(0, 0, a, t, INK)
box(0, 0, t, a, INK)
box(100 - a, 0, a, t, INK)
box(100 - t, 0, t, a, INK)
box(0, 100 - t, a, t, INK)
box(0, 100 - a, t, a, INK)
box(100 - a, 100 - t, a, t, INK)
box(100 - t, 100 - a, t, a, INK)

# Left hollow film-gate aperture
gx, gy, gw, gh, gt = 16.5, 19.0, 26.0, 62.0, 6.6
box(gx, gy, gw, gh, INK)
box(gx + gt, gy + gt, gw - 2 * gt, gh - 2 * gt, '#0F110E')

# Center optical '+' crosshair
box(45.8, 48.5, 9.2, 3.0, LIME)
box(48.9, 45.4, 3.0, 9.2, LIME)

# Right 3x5 tapering pixel / Bayer matrix
for cx, cw, ch in ((58.2, 8.6, 9.5), (69.8, 6.4, 8.0), (79.4, 4.6, 6.6)):
    for rc in (24.0, 37.0, 50.0, 63.0, 76.0):
        box(cx, rc - ch / 2.0, cw, ch, LIME)

im.resize((256, 256), Image.LANCZOS).save(HERE / 'web' / 'icon.png')
im.resize((256, 256), Image.LANCZOS).save(HERE / 'icon.ico', sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
print("Wrote web/icon.png and icon.ico")
