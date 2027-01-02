"""Pictures of the firmware that was built last, over a drawn landscape (no photograph).

    python make_screen.py           web/screen.jpg and screen_en.jpg, the two the toolbox shows: the Chinese and the English edition
    python make_screen.py --docs    docs/media/gate12-*.jpg and gate12-*-en.jpg as well
"""
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'port' / 'developer' / 'tests'))
from camera import DISP, DOWN, LEFT, PACK, RIGHT, SET, Camera  # noqa: E402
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

STATE = {0x04ABF004: struct.pack('<I', 4286), 0x04ABF000: struct.pack('<I', 731), 0x06A47798: b'\1'}      # an example: shutter count, power-ons, a lens
DIST = [HERE.parent / 'dist' / d for d in ('gate-1.2', 'gate-1.2-en')]


def camera(lang=0):
    cam = Camera(('standard', 'english')[lang], {'A:\\NOVALUTS.BIN': PACK.read_bytes(), **{f'A:\\{n}.BIN': (DIST[lang] / f'{n}.BIN').read_bytes() for n in ('MYLUTS', 'GATESKIN')}}).boot(1500)
    assert cam.cfg('lang') == lang
    for at, d in STATE.items():
        cam.u.mem_write(at, d)
    cam.call('i18n_init')
    return cam


def films(cam):
    """Open, with CP200 chosen: number 96 of the pack, the first of the series that came with 1.2."""
    cam.hold(DISP, 700)
    cam.run(900)
    for _ in range(cam.num('gal_ng')):
        if cam.cfg('lut') == cam.num('n_luts') - cam.num('n_my') + 96 + 1:
            break
        cam.tap(LEFT)
        cam.run(500)
    cam.run(900)


def shot(cam):
    return cam.screen(look(cam, im)).convert('RGB')


def sheet(pictures, name, cols, w, gap=12):
    h = w * H // W
    out = Image.new('RGB', (cols * w + (cols - 1) * gap, -(-len(pictures) // cols) * (h + gap) - gap), (20, 21, 19))
    for i, a in enumerate(pictures):
        out.paste(a.resize((w, h), Image.LANCZOS), (i % cols * (w + gap), i // cols * (h + gap)))
    out.save(HERE.parent / 'docs' / 'media' / name, quality=88)


END = ('', '-en')


def window(lang):
    cam = camera(lang)
    films(cam)
    shot(cam).save(HERE / 'web' / ('screen_en.jpg' if lang else 'screen.jpg'), quality=90)


def overview(lang):
    cam = camera(lang)
    films(cam)
    four = [shot(cam)]
    cam.dial(1, 2, front=True)
    cam.dial(1, 3)
    cam.run(700)
    four.append(shot(cam))
    cam.tap(SET)
    cam.run(1200)
    four.append(shot(cam))
    cam.hold(DISP, 700)
    cam.run(600)
    cam.tap(DISP)
    cam.run(1200)
    four.append(shot(cam))
    sheet(four, f'gate12-overview{END[lang]}.jpg', 2, 960)


def themes(lang):
    cam = camera(lang)
    films(cam)
    cam.tap(DISP)
    cam.run(1200)
    eight = []
    for t in range(8):
        cam.cfg('theme', t)
        cam.call('gate_skin_changed')
        cam.run(1800)
        eight.append(shot(cam))
    sheet(eight, f'gate12-themes{END[lang]}.jpg', 4, 560)
    cam.cfg('theme', 7)
    cam.call('gate_skin_changed')
    cam.tap(SET)
    cam.run(600)
    cam.tap(DOWN)
    cam.run(1200)
    sheet([eight[7], shot(cam)], f'gate12-leica-red{END[lang]}.jpg', 2, 960)


def creative(lang):
    """The camera from behind, and the recipes."""
    cam = camera(lang)
    films(cam)
    cam.tap(DISP)
    cam.dial(1, 1, front=True)
    cam.run(1500)
    new = [shot(cam)]
    cam.dial(1, 1, front=True)
    cam.tap(RIGHT)
    cam.tap(SET)
    cam.tap(SET)
    cam.run(1200)
    new.append(shot(cam))
    for keys in ([SET], [DOWN, DOWN]):
        for k in keys:
            cam.tap(k)
        cam.run(3000)
        new.append(shot(cam))
    sheet(new, f'gate12-creative{END[lang]}.jpg', 2, 960)


if __name__ == '__main__':
    with ProcessPoolExecutor(6) as ex:
        jobs = [ex.submit(f, lang) for f in ((window, overview, themes, creative) if '--docs' in sys.argv else (window,)) for lang in (0, 1)]
    for j in jobs:
        j.result()
