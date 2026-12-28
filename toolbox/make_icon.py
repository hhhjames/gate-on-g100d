"""Draws icon.ico and web/icon.png: the opening of a film gate with a lime mark."""
from pathlib import Path

from PIL import Image, ImageDraw

HERE, N = Path(__file__).resolve().parent, 1024
im = Image.new('RGBA', (N, N))
d = ImageDraw.Draw(im)
d.rounded_rectangle((32, 32, N - 33, N - 33), 190, '#131412')
d.rounded_rectangle((168, 268, N - 169, N - 269), 60, None, '#f3f4ef', 70)
d.rectangle((650, 572, 752, 674), '#d7ff3e')
im.resize((256, 256), Image.LANCZOS).save(HERE / 'web' / 'icon.png')
im.resize((256, 256), Image.LANCZOS).save(HERE / 'icon.ico', sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
