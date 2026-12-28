"""python shots.py <out folder> [target]: pictures of the quick bar and the menu over a drawn scene, coloured by the
real table. Needs a MYLUTS.BIN made with tools/make_luts.py as the third argument to show your own LUTs."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from camera import DISP, DOWN, HERE, PACK, SET, UP, Camera

sys.path.insert(0, str(HERE.parents[2] / 'tools'))
import lut_fit as fit


def scene():
    im = Image.new('RGB', (960, 640))
    d = ImageDraw.Draw(im)
    for y in range(640):
        t = y / 420
        d.line((0, y, 960, y), fill=tuple(int(a + (b - a) * min(t, 1)) for a, b in zip((66, 118, 178), (244, 214, 180))))
    d.ellipse((640, 150, 730, 240), fill=(255, 246, 220))
    im = im.filter(ImageFilter.GaussianBlur(6))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 420), (180, 300), (330, 390), (520, 270), (760, 400), (960, 330), (960, 640), (0, 640)], fill=(78, 98, 112))
    d.polygon([(0, 470), (260, 400), (600, 470), (960, 420), (960, 640), (0, 640)], fill=(66, 104, 54))
    d.polygon([(380, 640), (470, 440), (500, 440), (640, 640)], fill=(170, 150, 126))
    for x, c in ((120, (190, 44, 40)), (190, (224, 170, 46)), (260, (212, 160, 132))):
        d.rectangle((x, 430, x + 54, 500), fill=c)
        d.polygon([(x - 8, 432), (x + 27, 400), (x + 62, 432)], fill=(92, 56, 44))
    return im.filter(ImageFilter.GaussianBlur(1))


def look(cam, im):
    if not cam.call('p_ip_hook', 1):
        return im
    table = np.frombuffer(cam.raw('phase_b', 2187), np.uint8).reshape(729, 3).astype(float)
    px = np.asarray(im).reshape(-1, 3) / 255
    out = fit.ycc2rgb(fit.hardware(table, fit.rgb2ycc(px)))
    return Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8).reshape(640, 960, 3))


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    target = sys.argv[2] if len(sys.argv) > 2 else 'standard'
    files = {'A:\\NOVALUTS.BIN': PACK.read_bytes()}
    if len(sys.argv) > 3:
        files['A:\\MYLUTS.BIN'] = Path(sys.argv[3]).read_bytes()
    cam = Camera(target, files).boot(1500)
    base = scene()

    def shot(name):
        cam.run(300)
        cam.screen(look(cam, base)).save(out / f'{name}.png')

    cam.hold(DISP, 700)
    shot('1-打开')
    cam.dial(1, 1, front=True)
    cam.dial(1, 2)
    shot('2-胶片')
    cam.tap(DOWN)
    cam.dial(1, 1)
    shot('3-LUT')
    cam.tap(DOWN)
    cam.dial(-1, 3)
    shot('4-LUT强度')
    cam.tap(UP)
    cam.dial(-1, 1)
    cam.tap(DOWN)
    cam.tap(DOWN)
    shot('5-冷暖')
    cam.tap(UP)
    cam.tap(UP)
    cam.tap(UP)
    cam.tap(UP)
    shot('6-光晕')
    cam.tap(DISP)
    shot('7-完整菜单')
