"""复古低像素胶片盒面图编解码（GBOX）：把任意图片变成 48x64 的 16 色复古印刷盒面（每张仅 1,572 字节）。

核心编解码仅依赖 numpy + Python 标准库（不强制依赖 Pillow，便携版 Gate 工具箱开箱即用）。
格式（紧贴在 MYLUTS.BIN 末尾 GTON 之前，旧版固件完全忽略，向后兼容）：
  offsets  u32 off[n]  每条相对 GBOX 块起点的字节偏移，0 表示无自定义盒面图
  records  每条 1,572 字节（只给有盒面图的 LUT 存，没有的占 0 字节）：
             u8 w=48, u8 h=64, u8 fmt=1, u8 rsv=0
             u16 pal[16]  RGB565 小端（16 色复古油墨色板）
             u8  pix[1536] 4-bit 像素（低 4 位左像素，高 4 位右像素）
  footer   "GBOX"(4B) + u32 block_bytes + u16 n + u16 flags(0)
"""
import io
import struct
import zlib
from pathlib import Path

import numpy as np

W, H, FMT, REC = 48, 64, 1, 4 + 32 + (48 * 64 // 2)  # 1,572 B
MAGIC = b'GBOX'
FOOT = 12

# 4x4 Bayer 有序抖动矩阵，制造 90 年代胶片纸盒胶印网点的怀旧颗粒感
_BAYER4 = (np.array([
    [0,  8,  2, 10],
    [12, 4, 14,  6],
    [3, 11,  1,  9],
    [15, 7, 13,  5],
], dtype=np.float32) / 16.0 - 0.5)


def _pack565(r, g, b):
    return ((int(r) >> 3) << 11) | ((int(g) >> 2) << 5) | (int(b) >> 3)


def _unpack565(c):
    return (((c >> 11) & 31) * 255 // 31, ((c >> 5) & 63) * 255 // 63, (c & 31) * 255 // 31)


def _median_cut_16(pixels):
    """纯 numpy 中位切分算法：从 (N, 3) float32 RGB 中提取 16 个最具代表性的复古油墨色。"""
    boxes = [pixels]
    while len(boxes) < 16:
        # 挑选色域跨度最大且像素数 > 1 的盒子沿最大通道切分
        best_i, best_score, best_ch = -1, -1.0, 0
        for i, b in enumerate(boxes):
            if len(b) < 2:
                continue
            span = b.max(axis=0) - b.min(axis=0)
            # 感知权重（绿 > 蓝 ≈ 红）
            wspan = span * np.array([1.1, 1.35, 1.0], dtype=np.float32)
            ch = int(np.argmax(wspan))
            score = float(wspan[ch]) * (len(b) ** 0.35)
            if score > best_score:
                best_i, best_score, best_ch = i, score, ch
        if best_i < 0:
            break
        b = boxes.pop(best_i)
        order = np.argsort(b[:, best_ch], kind='mergesort')
        mid = len(b) // 2
        boxes.append(b[order[:mid]])
        boxes.append(b[order[mid:]])
    pal = [b.mean(axis=0) for b in boxes if len(b)]
    while len(pal) < 16:
        pal.append(np.array([0.0, 0.0, 0.0], dtype=np.float32))
    return np.clip(np.round(np.array(pal[:16], dtype=np.float32)), 0, 255).astype(np.uint8)


def encode_rgb(rgb, vintage=True):
    """(64, 48, 3) uint8 RGB 数组 -> 1,572 字节 GBOX 记录（纯 numpy）。"""
    arr = np.asarray(rgb, dtype=np.float32)
    if arr.shape != (H, W, 3):
        raise ValueError(f'expected {(H, W, 3)}, got {arr.shape}')
    if vintage:
        # 轻度复古纸面印刷质感：微提反差、微暖纸基、轻度四角胶印暗角
        mean = arr.mean(axis=(0, 1), keepdims=True)
        arr = (arr - mean) * 1.08 + mean
        lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])[..., None]
        arr = lum + (arr - lum) * 1.06
        yy, xx = np.mgrid[:H, :W]
        r2 = ((xx - (W - 1) / 2) / (W * 0.62)) ** 2 + ((yy - (H - 1) / 2) / (H * 0.62)) ** 2
        vig = np.clip(1.0 - 0.14 * r2, 0.80, 1.0)[..., None]
        arr = np.clip(arr * vig * np.array([1.01, 1.00, 0.96], dtype=np.float32) + np.array([3.0, 2.5, 1.0], dtype=np.float32), 0, 255)

    pal_rgb = _median_cut_16(arr.reshape(-1, 3))
    pal565 = [_pack565(r, g, b) for r, g, b in pal_rgb]
    pal_real = np.array([_unpack565(c) for c in pal565], dtype=np.float32)

    # Bayer 4x4 有序抖动映射到最近色板色（感知 RGB 权重 2:4:3）
    bayer = np.tile(_BAYER4, (H // 4, W // 4))[..., None] * 16.0
    dithered = np.clip(arr + bayer, 0, 255)
    diff = dithered[:, :, None, :] - pal_real[None, None, :, :]
    dist = 2.0 * diff[..., 0] ** 2 + 4.0 * diff[..., 1] ** 2 + 3.0 * diff[..., 2] ** 2
    idx = np.argmin(dist, axis=-1).astype(np.uint8)  # (H, W) in 0..15

    packed = (idx[:, 0::2] | (idx[:, 1::2] << 4)).tobytes()
    rec = struct.pack('<4B16H', W, H, FMT, 0, *pal565) + packed
    assert len(rec) == REC
    return rec


def encode_image(src, vintage=True):
    """图片路径、字节流或 PIL.Image -> 1,572 字节 GBOX 记录（CLI 辅助，需 Pillow）。"""
    from PIL import Image, ImageOps
    if isinstance(src, (str, Path)):
        im = Image.open(src)
    elif isinstance(src, (bytes, bytearray)):
        im = Image.open(io.BytesIO(src))
    else:
        im = src
    im = ImageOps.exif_transpose(im).convert('RGB')
    im = ImageOps.fit(im, (W, H), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    return encode_rgb(np.asarray(im, dtype=np.uint8), vintage=vintage)


def decode_rgb(rec):
    """1,572 字节 GBOX 记录 -> (64, 48, 3) uint8 RGB 数组。"""
    if len(rec) != REC:
        raise ValueError('box record size')
    w, h, fmt, _ = struct.unpack_from('<4B', rec, 0)
    if (w, h, fmt) != (W, H, FMT):
        raise ValueError('box record header')
    pal565 = struct.unpack_from('<16H', rec, 4)
    pal = np.array([_unpack565(c) for c in pal565], dtype=np.uint8)
    raw = np.frombuffer(rec[36:], dtype=np.uint8).reshape(H, W // 2)
    idx = np.empty((H, W), dtype=np.uint8)
    idx[:, 0::2] = raw & 15
    idx[:, 1::2] = raw >> 4
    return pal[idx]


def to_png(rec, scale=2):
    """1,572 字节 GBOX 记录 -> PNG 字节流（零 Pillow 依赖，供工具箱前端直接显示复古盒面预览）。"""
    arr = decode_rgb(rec)
    if scale > 1:
        arr = np.repeat(np.repeat(arr, scale, axis=0), scale, axis=1)
    h, w, _ = arr.shape
    raw = b''.join(b'\x00' + arr[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>2I5B', w, h, 8, 2, 0, 0, 0)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')


def pack_block(records):
    """records: 长度为 n 的列表，每项为 None 或 1,572 字节 -> GBOX 块（若全为 None 则返回 b''）。"""
    if not records or not any(records):
        return b''
    n = len(records)
    off_size = 4 * n
    body = bytearray()
    offs = []
    for rec in records:
        if rec is None:
            offs.append(0)
        else:
            if len(rec) != REC:
                raise ValueError('bad box record')
            offs.append(off_size + len(body))
            body += rec
    block = struct.pack(f'<{n}I', *offs) + bytes(body)
    return block + MAGIC + struct.pack('<I2H', len(block), n, 0)


def parse_block(data, end_pos, n):
    """从 MYLUTS.BIN 的 GTON 之前（end_pos）安全解析 GBOX 块 -> (block_start, [None | 1572B, ...])。
    若不存在 GBOX 则返回 (end_pos, [None] * n)；若格式损坏抛出 ValueError。"""
    if end_pos < FOOT:
        return end_pos, [None] * n
    if data[end_pos - FOOT:end_pos - FOOT + 4] != MAGIC:
        return end_pos, [None] * n
    blen, cnt, flags = struct.unpack_from('<I2H', data, end_pos - FOOT + 4)
    start = end_pos - FOOT - blen
    if cnt != n or flags != 0 or start < 16 or blen < 4 * n:
        raise ValueError('box footer')
    offs = struct.unpack_from(f'<{n}I', data, start)
    out = []
    for o in offs:
        if o == 0:
            out.append(None)
        else:
            if o < 4 * n or o + REC > blen:
                raise ValueError('box offset')
            rec = data[start + o:start + o + REC]
            w, h, fmt, _ = struct.unpack_from('<4B', rec, 0)
            if (w, h, fmt) != (W, H, FMT):
                raise ValueError('box record')
            out.append(rec)
    return start, out
