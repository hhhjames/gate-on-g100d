"""Pictures of the firmware that was built last: over a drawn landscape in the toolbox, over photographs of the author (design/photos) in the documentation.

    python make_screen.py           web/screen.jpg and screen_en.jpg, the two the toolbox shows: the Chinese and the English edition
    python make_screen.py --docs    docs/media/*.jpg as well, those of the README and the guide
"""
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'port' / 'developer' / 'tests'))
from camera import DISP, DOWN, MGR, PACK, RIGHT, SET, UP, Camera  # noqa: E402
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
DIST = [HERE.parent / 'dist' / d for d in ('gate-1.3', 'gate-1.3-en')]
END = ('', '-en')
MEDIA = HERE.parent / 'docs' / 'media'
CP200 = ('柯达 CP200', 'Kodak ColorPlus 200')


def save(im, name, lang):
    MEDIA.mkdir(parents=True, exist_ok=True)
    im.save(MEDIA / f'{name}{END[lang]}.jpg', quality=88, optimize=True)


def pack_names(d):
    n, g = struct.unpack_from('<2H', d, 6)
    return [d[a:a + 20].split(b'\0')[0].decode('utf8') for a in range(16 + 20 * g, 16 + 20 * g + 32 * n, 32)]


def number(cam, lang, name):
    """The number of a LUT of the pack, as the camera counts."""
    return cam.num('n_luts') - cam.num('n_my') + 1 + pack_names((DIST[lang] / 'MYLUTS.BIN').read_bytes()).index(name)


def camera(lang=0):
    cam = Camera(('standard', 'english')[lang], {'A:\\NOVALUTS.BIN': PACK.read_bytes(), **{f'A:\\{n}.BIN': (DIST[lang] / f'{n}.BIN').read_bytes() for n in ('MYLUTS', 'GATESKIN')}}).boot(1500)
    assert cam.cfg('lang') == lang
    for at, d in STATE.items():
        cam.u.mem_write(at, d)
    cam.call('i18n_init')
    return cam


def films(cam, lang):
    """Open, with CP200 chosen, in the middle of its series."""
    want = number(cam, lang, CP200[lang])
    cam.choose_lut(want)
    cam.hold(DISP, 700)
    cam.run(900)
    cam.tap(DOWN)
    cam.run(500)
    cam.tap(UP)
    cam.run(900)
    assert cam.cfg('lut') == want


def photo(name):
    return Image.open(HERE.parent / 'design' / 'photos' / f'{name}.jpg').convert('RGB')


def shot(cam, back='road'):
    return cam.screen(look(cam, photo(back) if back else im)).convert('RGB')


def sheet(pictures, cols, w, gap=12):
    h = w * H // W
    out = Image.new('RGB', (cols * w + (cols - 1) * gap, -(-len(pictures) // cols) * (h + gap) - gap), (20, 21, 19))
    for i, a in enumerate(pictures):
        out.paste(a.resize((w, h), Image.LANCZOS), (i % cols * (w + gap), i // cols * (h + gap)))
    return out


def window(lang):
    cam = camera(lang)
    films(cam, lang)
    shot(cam, None).save(HERE / 'web' / ('screen_en.jpg' if lang else 'screen.jpg'), quality=90)


def choosing(lang):
    """The films, a value, the one box that stays."""
    cam = camera(lang)
    films(cam, lang)
    save(shot(cam), 'films', lang)
    cam.dial(1, 2, front=True)
    cam.dial(1, 3)
    cam.run(700)
    save(shot(cam, 'wall'), 'values', lang)
    cam.tap(SET)
    cam.run(1200)
    save(shot(cam, 'chair'), 'box', lang)


def stand(lang):
    """The menu: the camera from the front and from behind, one open page."""
    cam = camera(lang)
    films(cam, lang)
    cam.tap(DISP)
    cam.run(1200)
    save(shot(cam), 'menu', lang)
    cam.dial(1, 1, front=True)
    cam.run(1500)
    save(shot(cam), 'menu-back', lang)
    cam.dial(1, 1, front=True)
    cam.tap(SET)
    cam.tap(DOWN, 7)
    cam.run(900)
    save(shot(cam), 'menu-picture', lang)


def finder(lang):
    """In the viewfinder: 4:3, larger, the picture between two dark bars."""
    cam = camera(lang)
    cam.u.mem_write(MGR + 8, struct.pack('<3H', 1024, 768, 4096))
    cam.put(0x084753F4, 1)
    cam.run(600)
    films(cam, lang)
    px = np.frombuffer(bytes(cam.u.mem_read(cam.buffer(), 1024 * 768 * 4)), np.uint32).reshape(768, 1024)
    back = Image.new('RGB', (1024, 768))
    back.paste(look(cam, photo('ridge')).convert('RGB').resize((1024, 683), Image.LANCZOS), (0, 42))
    a = (px & 255)[..., None] / 255
    out = np.stack([px >> 24, px >> 16 & 255, px >> 8 & 255], -1) * a + np.asarray(back) * (1 - a)
    save(Image.fromarray(out.round().astype(np.uint8)), 'finder', lang)


def themes(lang):
    cam = camera(lang)
    films(cam, lang)
    cam.tap(DISP)
    cam.run(1200)
    eight = []
    for t in range(8):
        cam.cfg('theme', t)
        cam.call('gate_skin_changed')
        cam.run(1800)
        eight.append(shot(cam))
    save(sheet(eight, 4, 480), 'themes', lang)


def creative(lang):
    """The recipes: the list, light trails, one stands still."""
    cam = camera(lang)
    films(cam, lang)
    cam.tap(DISP)
    cam.tap(RIGHT)
    cam.tap(SET)
    cam.tap(SET)
    cam.run(1200)
    save(shot(cam), 'shots', lang)
    for name, keys in (('shots-trails', [SET]), ('shots-still', [DOWN, DOWN])):
        for k in keys:
            cam.tap(k)
        cam.run(3000)
        save(shot(cam), name, lang)


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', size)


# the photograph and the looks that stand for a series in docs/luts; numbers: films that are built in
SERIES = {
    'lumix': ('wall', ['安大略湖', '落日蓝调', '雨伞微凉', '夏日糖果']),
    'kodak': ('road', [10, 4, '柯达克罗姆 64', '柯达 CP200']),
    'fujifilm': ('wall', ['富士 Velvia 50', 15, 20, '富士 C200']),
    'fuji-sim': ('apples', [26, 34, '怀旧负片 NN', '富士 Eterna']),
    'other': ('golf', ['CineStill 400D', '乐凯 C200', '哈曼 凤凰 200', 24]),
    'instant': ('chair', ['宝丽来 SX-70', '富士 Instax', 79]),
    'bw': ('ridge', [45, 48, '罗莱 IR 400', '乐凯 SHD 100']),
    'cinema': ('golf', ['CineStill 800T', 73, '花样年华', '韦斯安德森']),
    'leica': ('apples', ['徕卡 M9 CCD', '徕卡 经典', '徕卡 永恒', '徕卡 硒调黑白']),
    'hasselblad': ('lake', ['哈苏 自然色', '哈苏 鲜艳', '哈苏 XPan 彩', '哈苏 XPan 黑白']),
    'gr': ('golf', ['GR 正片', 'GR 负片', 'GR 漂白', 'GR 高对比黑白']),
    'camera': ('golf', ['佳能 人像', '尼康 RED 影调', '索尼 FL 胶片', '飞思 商业色']),
    'photographers': ('road', ['恩斯特 哈斯', '斯蒂芬 肖尔', '森山 挑衅黑白', '格雷格 霓虹']),
    'japan': ('wall', ['滨田英明 蓝', '川内伦子 微光', '镰仓 夏日', '京都 抹茶雾']),
}
LOOKS = [CP200, 4, ('富士 C200', 'Fujicolor C200'), ('富士 Velvia 50', 'Velvia 50'), ('柯达克罗姆 64', 'Kodachrome 64'), 26, ('哈苏 自然色', 'HNCS Natural'), ('徕卡 永恒', 'Leica Eternal'), ('GR 正片', 'GR Positive'), 'CineStill 800T', 45]        # 4 Portra 400, 26 Classic Neg, 45 Tri-X 400


def load(cam, lang, x):
    """A look by its number (built in) or by its name or names (on the card)."""
    if isinstance(x, int):
        cam.cfg('lut', 0)
        cam.cfg('look', x)
        cam.call('feat_apply_look')
    else:
        cam.cfg('look', 0)
        cam.choose_lut(number(cam, lang, x if isinstance(x, str) else x[lang]))
    cam.run(300)


def series(_):
    """docs/media/looks: some looks of every series over one photograph, and the photographs as they are. The names stand in docs/luts."""
    cam = camera(0)
    (MEDIA / 'looks').mkdir(parents=True, exist_ok=True)
    put = lambda a, name: a.convert('RGB').resize((540, 360), Image.LANCZOS).save(MEDIA / 'looks' / f'{name}.jpg', quality=84, optimize=True)
    for name in sorted({v[0] for v in SERIES.values()}):
        put(photo(name), f'0-{name}')
    for key, (back, some) in SERIES.items():
        for i, x in enumerate(some, 1):
            load(cam, 0, x)
            put(look(cam, photo(back)), f'{key}-{i}')


def looks(lang):
    """A photograph as it is, and in eleven looks, out of the tables of the firmware."""
    cam = camera(lang)
    street = photo('golf')
    text = lambda p: bytes(cam.u.mem_read(p, 64)).split(b'\0')[0].decode()
    cells = [(street, ('原图', 'As it is')[lang])]
    for x in LOOKS:
        load(cam, lang, x)
        cells.append((look(cam, street), text(cam.call('name_of', x)) if isinstance(x, int) else x if isinstance(x, str) else x[lang]))
    w, h, bar, gap = 432, 288, 42, 12
    out = Image.new('RGB', (4 * w + 3 * gap, -(-len(cells) // 4) * (h + bar + gap) - gap), (20, 21, 19))
    d = ImageDraw.Draw(out)
    for i, (a, name) in enumerate(cells):
        x, y = i % 4 * (w + gap), i // 4 * (h + bar + gap)
        out.paste(a.convert('RGB').resize((w, h), Image.LANCZOS), (x, y))
        d.text((x + 2, y + h + 8), name, (226, 226, 220), font(22))
    save(out, 'looks', lang)


def boxes(lang):
    """Every film and LUT of the camera by its box, series by series, painted by the firmware."""
    cam = camera(lang)
    cam.hold(DISP, 700)
    text = lambda p: bytes(cam.u.mem_read(p, 64)).split(b'\0')[0].decode()
    groups = []
    for g in range(1, cam.num('gal_ng')):
        n = int.from_bytes(cam.raw('gal_grp', 2, 6 * g + 4), 'little')
        ids, arts = [cam.call('gal_item', g, i) for i in range(n)], []
        for f in ids:
            cam.call('box_paint', f, 84, 112)        # as large as the picker shows it
            px = np.frombuffer(bytes(cam.u.mem_read(cam.num('band'), 84 * 112 * 4)), np.uint32).reshape(112, 84)
            arts.append(Image.fromarray(np.stack([px >> 24, px >> 16 & 255, px >> 8 & 255], -1).astype(np.uint8)))
        groups.append((text(cam.call('gal_title', g)), arts))
    step, line, wide, rows = 96, 178, 17, []          # two short series share a line
    for title, arts in groups:
        at = next((r for r in rows if r[0] + len(arts) + 1 <= wide), None)
        if at is None:
            rows.append(at := [-1, []])
        at[1].append((at[0] + 1, title, arts))
        at[0] += len(arts) + 1
    out = Image.new('RGB', (wide * step + 36, len(rows) * line + 20), (232, 231, 226))
    d = ImageDraw.Draw(out)
    for r, (_, parts) in enumerate(rows):
        for at, title, arts in parts:
            d.text((24 + at * step, 14 + r * line), title, (36, 37, 34), font(22))
            for i, a in enumerate(arts):
                out.paste(a, (24 + (at + i) * step, 50 + r * line))
    save(out, 'boxes', lang)
    print(sum(len(a) for _, a in groups), 'boxes', len(rows), 'lines')


if __name__ == '__main__':
    with ProcessPoolExecutor(6) as ex:
        jobs = [ex.submit(f, lang) for f in ((window, choosing, stand, finder, themes, creative, looks, boxes, series) if '--docs' in sys.argv else (window,)) for lang in (0, 1)]
    for j in jobs:
        j.result()
