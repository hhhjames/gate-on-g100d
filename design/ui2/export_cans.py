"""Film canisters drawn by the real firmware (can.c) in the emulator, one sprite sheet for the prototype.
python export_cans.py <films.json> <hand.ttf> <out.webp> <folder of the app project> [preview.png]
LUTs have no printed label in the firmware: they get a used black can with a strip of tape and their name in handwriting, as in the 片门 app.
That label is a ready-made texture put into can.c's own label slot, so on the camera it can come from the LUT pack (a proposal, see the plan).
The films of 片门 get the label the app prints for them (can_labels.py), the same way. Only the can is kept, its leader is cut off at the edge of the cell."""
import json, pathlib, struct, sys
root = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / 'port/developer/tests'), str(pathlib.Path(__file__).resolve().parent)]
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from camera import FB, PACK, Camera
import can_labels
CW, CH, CX, FLOOR, COLS = 112, 262, 56, 222, 20
films = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))['films']
cam = Camera('standard', {'A:\\NOVALUTS.BIN': PACK.read_bytes()}).boot(1500)
BUF, POSE, TXT = FB + 0x600000, FB + 0x5F0000, FB + 0x5F1000
db, SIZE = cam.sym['filmdb'], 60; cam.call('can_init'); RAMPS = cam.raw(cam.sym['ramp_tab'], 10240); ours = can_labels.shelf(sys.argv[4])
def ramps(own=None, dark=False):
    """The colours of one can, and gunmetal lids where the app has them; without arguments the firmware's own again"""
    cam.u.mem_write(cam.sym['ramp_tab'], bytes(RAMPS))
    for r, v in (own or {}).items(): cam.u.mem_write(cam.sym['ramp_tab'] + r * 1024, struct.pack('<256I', *v))
    if dark: m = struct.unpack('<256I', RAMPS[1024:2048]); cam.u.mem_write(cam.sym['ramp_tab'] + 1024, struct.pack('<256I', *(0xFF000000 | sum(int((k >> s & 255) * .5) << s for s in (0, 8, 16)) for k in m)))
def text(at, s): cam.u.mem_write(at, s.encode('ascii') + b'\0'); return at
def paper(word, style=2, inks=((0, 214), (0, 214), (0, 120), (0, 30), (0, 90)), top='LOADED BY HAND', num='LUT', sub=''):
    """Overwrite entry 1 with a label of our own: struct filmspec of filmdb.h"""
    p = list(struct.unpack('<6I', cam.raw(db, 24)))
    body = struct.pack('<H8B', int(num) if num.isdigit() else 400, 1, 3, 3, 3, 3, 0, style, 0) + bytes(v for k in inks for v in k)
    ptr = [text(TXT, top), text(TXT + 64, word), text(TXT + 128, num), text(TXT + 192, sub)]
    cam.u.mem_write(db, struct.pack('<6I', *p) + body + struct.pack('<4I', *ptr))
TW, TH = 320, 150
def tape(name, seed):
    """Label texture of can.c: 320x150 texels, 16 inks (ramp, level), column by column, two texels a byte"""
    rnd = np.random.default_rng(seed); inks = [(0, 22), (0, 44), (9, 248), (9, 234), (9, 186), (9, 128), (0, 56), (0, 30)]
    k = np.zeros((TH, TW), np.uint8); k[7:9] = k[TH - 9:TH - 7] = 1; mid = TW // 2 - 4
    x0, x1 = mid - 56, mid + 56; edge = x1 + np.cumsum(rnd.integers(-1, 2, TH)).clip(-3, 4); lean = lambda y: round((y - 75) * .035)
    for y in range(34, 116):
        a, b = x0 + lean(y), edge[y] + lean(y); k[y, a:b] = 2
    for x in range(x0 + 2, x1 - 4, 3):                                 # crepe
        for y in range(36, 114):
            if rnd.random() < .5 and k[y, x + lean(y)] == 2: k[y, x + lean(y)] = 3
    cut = min((max(FONT(40).getlength(name[:i].strip()), FONT(40).getlength(name[i:].strip())), i) for i in range(1, len(name)) if name[i] == ' ' or name[i - 1] == ' ' or ord(name[i]) > 127 or ord(name[i - 1]) > 127)[1] if FONT(40).getlength(name) > 112 else 0
    rows = [name[:cut].strip(), name[cut:].strip()] if cut else [name]
    im = Image.new('L', (TW * 4, TH * 4)); d = ImageDraw.Draw(im); size = min([40 if cut else 44] + [int(40 * 100 / FONT(40).getlength(r)) for r in rows])
    for n, r in enumerate(rows): d.text((mid * 4, (75 + (n - (len(rows) - 1) / 2) * size * .98) * 4), r, 255, FONT(size * 4), 'mm')
    m = np.asarray(im.rotate(2.2, Image.Resampling.BICUBIC, center=(mid * 4, 300)).resize((TW, TH), Image.Resampling.BOX))
    for lo, v in ((50, 4), (100, 5), (150, 6), (200, 7)): k[m > lo] = v
    flat = k.T.reshape(-1); return struct.pack('<16H', *([r << 12 | v * 4095 // 255 for r, v in inks] + [0] * 8)) + struct.pack('<4i', len(inks), 150, 9, 1900), bytes(flat[0::2] | flat[1::2] << 4)
FONT = lambda size, kept={}: kept.setdefault(size, ImageFont.truetype(sys.argv[2], size))
def draw(idx, fresh=False, label=None):
    """Once over black, once over white: the difference is the alpha channel."""
    if fresh: cam.call('can_init')
    cam.u.mem_write(POSE, struct.pack('<8i', CX * 256, FLOOR, 256, 0, 256, 256, 0, 0))
    out = []
    for back in (0xFF000000, 0xFFFFFFFF):
        cam.call('veneer'); cam.call('g_noclip'); cam.call('g_clear', back)
        cam.call('can_frame'); assert cam.call('can_want', idx)
        if label: cam.u.mem_write(cam.sym['slot0'] + 12, label[0] + label[1])
        cam.call('can_draw', idx, POSE)
        px = np.frombuffer(cam.raw(BUF, CW * CH * 4), np.uint32).reshape(CH, CW)
        out.append(np.stack([px >> 16 & 255, px >> 8 & 255, px & 255], -1).astype(float))
    alpha = 255 - (out[1] - out[0]).mean(-1).clip(0, 255)
    rgb = np.where(alpha[..., None] > 0, out[0] * 255 / np.maximum(alpha, 1)[..., None], 0).clip(0, 255)
    return Image.fromarray(np.dstack([rgb, alpha]).round().astype(np.uint8), 'RGBA')
# g_target takes six arguments: a small routine in emulator memory puts the last two on the stack
at = TXT + 0x400
cam.u.mem_write(at, struct.pack('<16H', 0xB510, 0xB082, 0x4C06, 0x6920, 0x9000, 0x6960, 0x9001, 0x68E3, 0x68A2, 0x6861, 0x6820, 0x69A4, 0x47A0, 0xB002, 0xBD10, 0xBF00)
                + struct.pack('<8I', at + 36, BUF, 0, 0, CW, CH, CW, cam.sym['g_target'] | 1))
cam.sym['veneer'] = at
sheet = Image.new('RGBA', (CW * COLS, CH * -(-(len(films) + 1) // COLS)))
for i, f in enumerate(films):
    if f['g'] == '片门': *lab, own, dark = can_labels.label(f['n'], ours[f['n']], pathlib.Path(sys.argv[2]).parent); paper('LUT'); ramps(own, dark); im = draw(1, True, lab); ramps()
    elif f.get('lut'):
        paper('LUT'); ramps(None, True); im = draw(1, True, tape(f['n'], i)); ramps()
    else: im = draw(int(f['id']), i == 0)
    sheet.paste(im, (i % COLS * CW, i // COLS * CH))
sheet.paste(draw(0), (len(films) % COLS * CW, len(films) // COLS * CH))      # no film
sheet.save(sys.argv[3], quality=78, method=6); print(sheet.size, pathlib.Path(sys.argv[3]).stat().st_size // 1024, 'KB')
if len(sys.argv) > 5: flat = Image.new('RGBA', sheet.size, (120, 130, 140, 255)); flat.alpha_composite(sheet); flat.crop((0, CH * 5, CW * COLS, CH * 7)).convert('RGB').save(sys.argv[5])
