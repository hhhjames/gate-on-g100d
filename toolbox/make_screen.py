"""Draws web/screen.jpg and screen_en.jpg: the film page of the firmware that was built last, over a drawn landscape (no photograph)."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'port' / 'developer' / 'tests'))
from camera import DISP, PACK, Camera  # noqa: E402
from shots import look  # noqa: E402

W, H = 960, 640
rng = np.random.default_rng(7)
mix = lambda a, b, t: np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


def ridge(base, height, rough, seed):
    r, y, x = np.random.default_rng(seed), np.full(W, float(base)), np.arange(W)
    for k in range(1, 9):
        y -= height / k ** rough * np.sin(x / W * np.pi * (1.3 ** k) * 1.6 + r.uniform(0, 7)) * r.uniform(.6, 1)
    return y


yy, xx = np.mgrid[:H, :W]
t = np.clip(yy / 400, 0, 1)[..., None]
im = np.where(t < .6, mix((58, 92, 142), (190, 172, 176), t / .6), mix((190, 172, 176), (250, 196, 142), (t - .6) / .4))
sun = np.exp(-((xx - 690) ** 2 + (yy - 318) ** 2) / 2 / 120 ** 2)[..., None]
im = im + sun * np.array([60, 40, 8])
for i, (base, height, rough, far, near) in enumerate(((330, 46, .7, (150, 142, 164), (196, 166, 162)), (386, 44, .75, (98, 106, 134), (150, 138, 146)), (440, 40, .8, (58, 74, 92), (104, 106, 112)), (505, 34, .9, (28, 42, 46), (54, 66, 62)))):
    top = ridge(base, height, rough, i + 4)
    m = np.clip(yy - top[None], 0, 1)[..., None]
    im = im * (1 - m) + mix(far, near, np.clip((yy - top[None]) / 110, 0, 1)[..., None]) * m
im = Image.fromarray(np.clip(im + rng.normal(0, 1.6, im.shape), 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7))

for lang, name in ((0, 'screen.jpg'), (1, 'screen_en.jpg')):
    cam = Camera('standard', {'A:\\NOVALUTS.BIN': PACK.read_bytes()}).boot(1500)
    cam.cfg('lang', lang)
    cam.call('i18n_init')
    cam.hold(DISP, 700)
    cam.run(900)
    cam.dial(1, 2)
    cam.run(900)
    cam.screen(look(cam, im)).convert('RGB').save(HERE / 'web' / name, quality=90)
