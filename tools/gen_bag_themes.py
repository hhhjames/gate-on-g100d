"""Generate compact 16-color pixel-art material tiles, decorative trims, and signature 'here' charms
directly from the 「片门 GATE」 app bag assets (`Z:/lumix x/app/src/main/assets/bag/*.webp`)
into `port/developer/s9_bridge/sim/gate_bag_art.inc` (~4.5 KB ROM, zero static RAM).

    python -B tools/gen_bag_themes.py
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

TOP = Path(__file__).resolve().parents[1]
BAG = Path(r'Z:\lumix x\app\src\main\assets\bag')
OUT_INC = TOP / 'port' / 'developer' / 's9_bridge' / 'sim' / 'gate_bag_art.inc'
AUDIT = Path(r'C:\Users\hhh\.gemini\antigravity\brain\18610c38-04a0-41d7-8d5e-822842908a36\scratch\bag_themes_art_audit.png')

BAYER4 = (np.array([
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
], dtype=np.float32) / 16.0 - 0.5)


def rgb_to_565(rgb):
    r = (int(rgb[0]) >> 3) & 31
    g = (int(rgb[1]) >> 2) & 63
    b = (int(rgb[2]) >> 3) & 31
    return (r << 11) | (g << 5) | b


def rgb565_to_rgb8(v):
    r = (v >> 11) & 31
    g = (v >> 5) & 63
    b = v & 31
    return np.array([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)], dtype=np.uint8)


def quantize_4bit(rgba, transparent=False, dither=10.0):
    """Quantize (H, W, 4) RGBA uint8 image into (pal16_rgb565, packed_4bit_bytes, preview_rgba).
    If transparent=True, index 0 is reserved for alpha < 110 and indices 1..15 hold opaque colours."""
    h, w = rgba.shape[:2]
    rgb = rgba[..., :3].astype(np.float32)
    alpha = rgba[..., 3]
    mask = alpha >= 110 if transparent else np.ones((h, w), dtype=bool)
    k = 15 if transparent else 16

    # Median-cut palette via PIL on opaque pixels only
    pts = rgb[mask].astype(np.uint8)
    if len(pts) == 0:
        pal565 = [0] * 16
        return pal565, bytes((w * h + 1) // 2), np.zeros((h, w, 4), np.uint8)

    strip = Image.fromarray(pts.reshape(1, -1, 3), 'RGB').quantize(colors=k, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    raw_pal = np.array(strip.getpalette()[:k * 3], dtype=np.uint8).reshape(-1, 3)
    pal_list = [(0, 0, 0)] if transparent else []
    for c in raw_pal:
        pal_list.append(tuple(int(x) for x in c))
    while len(pal_list) < 16:
        pal_list.append(pal_list[-1])

    pal565 = [rgb_to_565(c) for c in pal_list]
    pal8 = np.array([rgb565_to_rgb8(v) for v in pal565], dtype=np.float32)

    # Ordered Bayer dither + nearest palette index (respecting transparency at index 0)
    by = np.arange(h)[:, None] & 3
    bx = np.arange(w)[None, :] & 3
    d_rgb = np.clip(rgb + BAYER4[by, bx, None] * dither, 0.0, 255.0)

    start_idx = 1 if transparent else 0
    cand = pal8[start_idx:]  # (k, 3)
    # Perceptual weighted squared distance
    diff = d_rgb[:, :, None, :] - cand[None, None, :, :]
    dist = diff[..., 0] ** 2 * 0.30 + diff[..., 1] ** 2 * 0.59 + diff[..., 2] ** 2 * 0.11
    idx = np.argmin(dist, axis=-1).astype(np.uint8) + start_idx
    if transparent:
        idx = np.where(mask, idx, 0).astype(np.uint8)

    # Pack 2 pixels per byte: low nibble = even pixel, high nibble = odd pixel
    flat = idx.reshape(-1)
    if len(flat) & 1:
        flat = np.append(flat, 0)
    packed = bytes((int(flat[i]) & 15) | ((int(flat[i + 1]) & 15) << 4) for i in range(0, len(flat), 2))

    # Reconstruct preview RGBA
    prev = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        for x in range(w):
            ci = int(idx[y, x])
            if transparent and ci == 0:
                continue
            prev[y, x, :3] = pal8[ci].astype(np.uint8)
            prev[y, x, 3] = 255
    return pal565, packed, prev


def make_seamless_tile(arr, out_w, out_h, blend_px=4):
    """Resize cropped swatch and softly cross-blend wrap border if needed for seamless tiling."""
    im = Image.fromarray(arr, 'RGBA').resize((out_w, out_h), Image.Resampling.LANCZOS)
    a = np.array(im, dtype=np.float32)
    if blend_px > 0:
        # Subtle toroidal wrap blend along edges so organic leather/nylon has zero grid seam
        b = a.copy()
        for k in range(blend_px):
            t = (k + 1) / (blend_px + 1) * 0.5
            a[:, k] = b[:, k] * (1 - t) + b[:, out_w - 1 - k] * t
            a[:, out_w - 1 - k] = b[:, out_w - 1 - k] * (1 - t) + b[:, k] * t
        b = a.copy()
        for k in range(blend_px):
            t = (k + 1) / (blend_px + 1) * 0.5
            a[k, :] = b[k, :] * (1 - t) + b[out_h - 1 - k, :] * t
            a[out_h - 1 - k, :] = b[out_h - 1 - k, :] * (1 - t) + b[k, :] * t
    a[..., 3] = 255
    return np.clip(a, 0, 255).astype(np.uint8)


def crop_tight_square(im, out_w, out_h, pad=2):
    arr = np.array(im.convert('RGBA'))
    ys, xs = np.nonzero(arr[..., 3] > 24)
    y0, y1 = max(0, ys.min() - pad), min(arr.shape[0], ys.max() + 1 + pad)
    x0, x1 = max(0, xs.min() - pad), min(arr.shape[1], xs.max() + 1 + pad)
    sub = Image.fromarray(arr[y0:y1, x0:x1], 'RGBA')
    # Fit centered preserving aspect ratio
    sw, sh = sub.size
    scale = min(out_w / sw, out_h / sh)
    nw, nh = max(1, round(sw * scale)), max(1, round(sh * scale))
    sub = sub.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new('RGBA', (out_w, out_h), (0, 0, 0, 0))
    canvas.paste(sub, ((out_w - nw) // 2, (out_h - nh) // 2))
    return np.array(canvas)


def main():
    mist = np.array(Image.open(BAG / 'mist_front_day.webp').convert('RGBA'))
    mist_key = Image.open(BAG / 'mist_key_day.webp').convert('RGBA')
    stone = np.array(Image.open(BAG / 'stone_front_day.webp').convert('RGBA'))
    blush = np.array(Image.open(BAG / 'blush_front_day.webp').convert('RGBA'))
    gingham = np.array(Image.open(BAG / 'gingham_front_day.webp').convert('RGBA'))
    pistachio = np.array(Image.open(BAG / 'pistachio_front_day.webp').convert('RGBA'))

    # ---- 1. Five 32x32 seamless material tiles ----
    # Leather: rich warm pebbled saddle leather (mist_front_day lower body)
    t_leather = make_seamless_tile(mist[440:640, 400:600], 32, 32, blend_px=3)
    # Nylon: crisp ballistic Cordura charcoal weave (stone_front_day clean lower body, contrast-boosted for crispness)
    t_nylon_raw = make_seamless_tile(stone[660:744, 400:497], 32, 32, blend_px=3).astype(np.float32)
    mean_ny = t_nylon_raw[..., :3].mean(axis=(0, 1), keepdims=True)
    t_nylon_raw[..., :3] = np.clip(mean_ny + (t_nylon_raw[..., :3] - mean_ny) * 1.55, 0, 255)
    t_nylon = t_nylon_raw.astype(np.uint8)
    # Satin: EXACT 139x139 diamond-quilted blush pink velvet with pearl tuft (zero seam!)
    t_satin = make_seamless_tile(blush[420:559, 412:551], 32, 32, blend_px=0)
    # Straw: EXACT 101x112 golden woven wicker rattan basketry (2 vertical rows, zero seam!)
    t_straw = make_seamless_tile(gingham[460:572, 420:521], 32, 32, blend_px=0)
    # Cake: EXACT 160x160 vertical fluted pistachio-matcha cream (4 flutes of 8 px each!)
    t_cake = make_seamless_tile(pistachio[520:680, 400:560], 32, 32, blend_px=0)

    tiles = [
        ('TILE_LEATHER', 'Leather', t_leather, 8.0),
        ('TILE_NYLON',   'Nylon',   t_nylon,   6.0),
        ('TILE_SATIN',   'Satin',   t_satin,   8.0),
        ('TILE_STRAW',   'Straw',   t_straw,   8.0),
        ('TILE_CAKE',    'Cake',    t_cake,    6.0),
    ]

    # ---- 2. Five signature horizontal repeating border trims (opaque or transparent top edge) ----
    # Leather hem: unbroken double cream saddle-stitching seam (clean span between vertical seams)
    tr_leather = np.array(Image.fromarray(mist[64:142, 610:770], 'RGBA').resize((32, 14), Image.Resampling.LANCZOS))
    # Nylon webbing: matte ribbed tactical strap with grey loop notch (y=198..300, x=230..500 -> 32x14)
    tr_nylon = np.array(Image.fromarray(stone[196:302, 232:502], 'RGBA').resize((32, 14), Image.Resampling.LANCZOS))
    # Satin pearl strand: gleaming white pearl border along top edge (y=64..116, x=400..470 -> 16x12)
    tr_satin = np.array(Image.fromarray(blush[64:116, 400:468], 'RGBA').resize((16, 12), Image.Resampling.LANCZOS))
    # Straw blue-and-white gingham scalloped lace border (y=292..378, x=400..540 -> 32x14)
    tr_straw = np.array(Image.fromarray(gingham[296:380, 400:540], 'RGBA').resize((32, 14), Image.Resampling.LANCZOS))
    # Cake whipped-cream rosettes (2 rosettes between cherries! x=112..252, y=60..158 -> 32x16)
    tr_cake = np.array(Image.fromarray(pistachio[60:158, 112:252], 'RGBA').resize((32, 16), Image.Resampling.LANCZOS))

    trims = [
        ('TRIM_LEATHER', 'Leather Stitch', tr_leather, True,  6.0),
        ('TRIM_NYLON',   'Nylon Webbing',  tr_nylon,   False, 5.0),
        ('TRIM_SATIN',   'Pearl Strand',   tr_satin,   True,  5.0),
        ('TRIM_STRAW',   'Blue Gingham',   tr_straw,   False, 5.0),
        ('TRIM_CAKE',    'Cream Rosettes', tr_cake,    True,  5.0),
    ]

    # ---- 3. Five signature "Here" charm sprites (transparent background!) ----
    # Brass snap stud: exact BenchBag.kt STUD rect (86, 86, 178, 178) inside mist_key_day.webp, circular mask!
    stud_crop = np.array(mist_key.crop((84, 84, 180, 180)).resize((16, 16), Image.Resampling.LANCZOS))
    yy, xx = np.mgrid[0:16, 0:16]
    stud_crop[((xx - 7.5) ** 2 + (yy - 7.5) ** 2) > 7.6 ** 2, 3] = 0

    # Burnt-orange ridged pull tab: exact BenchBag.kt PULL rect (1346, 158, 1378, 250) inside stone_front_day.webp!
    pull_im = Image.fromarray(stone[158:250, 1344:1380], 'RGBA').resize((12, 20), Image.Resampling.LANCZOS)
    pull_crop = np.array(pull_im)
    # Round corners slightly
    for cy, cx in ((0, 0), (0, 11), (19, 0), (19, 11)):
        pull_crop[cy, cx, 3] = 0

    def add_outline(rgba, outline_rgb, alpha_thresh=110):
        """Add a crisp 1px embroidered/bezel rim around transparent pixels adjacent to opaque pixels."""
        out = rgba.copy()
        h, w = out.shape[:2]
        m = out[..., 3] >= alpha_thresh
        dil = np.zeros_like(m)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ys = slice(max(0, dy), h + min(0, dy))
            xs = slice(max(0, dx), w + min(0, dx))
            y0 = slice(max(0, -dy), h + min(0, -dy))
            x0 = slice(max(0, -dx), w + min(0, -dx))
            dil[ys, xs] |= m[y0, x0]
        rim = dil & (~m)
        out[rim, :3] = outline_rgb
        out[rim, 3] = 255
        return out

    pearl_crop = add_outline(crop_tight_square(Image.open(BAG / 'satin_mark_day.webp'), 14, 14, pad=0), (186, 148, 92))
    pearl_pad = np.zeros((16, 16, 4), np.uint8); pearl_pad[1:15, 1:15] = pearl_crop
    pearl_crop = pearl_pad
    daisy_crop = add_outline(crop_tight_square(Image.open(BAG / 'straw_mark_day.webp'), 16, 16, pad=0), (74, 108, 144))
    daisy_pad = np.zeros((18, 18, 4), np.uint8); daisy_pad[1:17, 1:17] = daisy_crop
    daisy_crop = daisy_pad
    cherry_crop = crop_tight_square(Image.open(BAG / 'cake_mark_day.webp'), 18, 18, pad=1)

    charms = [
        ('CHARM_STUD',   'Brass Stud',  stud_crop,   4.0),
        ('CHARM_PULL',   'Orange Pull', pull_crop,   3.0),
        ('CHARM_PEARL',  'Gold Pearl',  pearl_crop,  4.0),
        ('CHARM_DAISY',  'White Daisy', daisy_crop,  4.0),
        ('CHARM_CHERRY', 'Red Cherry',  cherry_crop, 4.0),
    ]

    # Emit C header gate_bag_art.inc
    lines = [
        '/* Generated by tools/gen_bag_themes.py directly from 「片门 GATE」 bag assets (16-colour RGB565 pixel art).',
        ' * Zero static RAM; compact ROM tables for tactile leather, nylon, satin, straw & cake themes. */',
        'typedef struct { u8 w, h, transp, rsv; const u16 *pal; const u8 *pix; } bag_sprite;',
        '',
    ]
    total_bytes = 0
    previews_tile, previews_trim, previews_charm = [], [], []

    def emit(sym, arr, transp, dither):
        nonlocal total_bytes
        h, w = arr.shape[:2]
        pal565, packed, prev = quantize_4bit(arr, transparent=transp, dither=dither)
        total_bytes += 32 + len(packed) + 12
        lines.append(f'static const u16 {sym}_pal[16] = {{ ' + ','.join(f'0x{v:04X}' for v in pal565) + ' };')
        lines.append(f'static const u8 {sym}_pix[{len(packed)}] = {{')
        for i in range(0, len(packed), 24):
            lines.append('    ' + ','.join(str(b) for b in packed[i:i + 24]) + ',')
        lines.append('};')
        lines.append(f'static const bag_sprite {sym} = {{ {w}, {h}, {1 if transp else 0}, 0, {sym}_pal, {sym}_pix }};\n')
        return prev

    for sym, label, arr, dith in tiles:
        previews_tile.append((label, emit(sym, arr, False, dith)))
    for sym, label, arr, tr, dith in trims:
        previews_trim.append((label, emit(sym, arr, tr, dith)))
    for sym, label, arr, dith in charms:
        previews_charm.append((label, emit(sym, arr, True, dith)))

    OUT_INC.write_text('\n'.join(lines), encoding='utf8', newline='\n')
    print(f'BAG_ART_OK: {OUT_INC} ({total_bytes} B total ROM across 5 tiles + 5 trims + 5 charms)')

    # Build 4x visual audit sheet!
    W_SHEET, H_SHEET = 5 * 192 + 32, 460
    sheet = Image.new('RGB', (W_SHEET, H_SHEET), (24, 25, 28))
    d = ImageDraw.Draw(sheet)
    d.text((16, 10), f'Gate 0.8 Bag Theme Pixel Art Audit (from real 片门 GATE assets, {total_bytes} B total ROM)', fill=(240, 242, 234))

    for i, ((tl, tprev), (trl, trprev), (cl, cprev)) in enumerate(zip(previews_tile, previews_trim, previews_charm)):
        x0 = 16 + i * 192
        # 1. Tiled 4x3 seamless swatch (128x96 at 1.25x -> 160x120)
        tiled = np.tile(tprev[..., :3], (3, 4, 1))
        im_t = Image.fromarray(tiled, 'RGB').resize((160, 120), Image.Resampling.NEAREST)
        sheet.paste(im_t, (x0, 42))
        d.text((x0, 166), f'Tile: {tl}', fill=(220, 224, 216))

        # 2. Repeating trim (x4 horizontal, 2x zoom)
        rep = max(1, 160 // (trprev.shape[1] * 2))
        tr_tile = np.tile(trprev, (1, rep, 1))
        tr_im = Image.fromarray(tr_tile, 'RGBA').resize((tr_tile.shape[1] * 2, tr_tile.shape[0] * 2), Image.Resampling.NEAREST)
        bg_box = Image.new('RGB', (160, 44), (36, 38, 42))
        bg_box.paste(tr_im, (0, (44 - tr_im.height) // 2), tr_im)
        sheet.paste(bg_box, (x0, 194))
        d.text((x0, 244), f'Trim: {trl}', fill=(220, 224, 216))

        # 3. Charm sprite at 5x zoom on neutral mid-dark checkerboard
        ch_im = Image.fromarray(cprev, 'RGBA').resize((cprev.shape[1] * 5, cprev.shape[0] * 5), Image.Resampling.NEAREST)
        chk = Image.new('RGB', (160, 120), (48, 50, 56))
        chk.paste(ch_im, ((160 - ch_im.width) // 2, (120 - ch_im.height) // 2), ch_im)
        sheet.paste(chk, (x0, 276))
        d.text((x0, 404), f'Charm: {cl}', fill=(220, 224, 216))

    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(AUDIT)
    print('AUDIT_SAVED:', AUDIT)


if __name__ == '__main__':
    main()
