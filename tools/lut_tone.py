"""LUT 的「长相」：从 9x9x9 表里量出三条色带和一句特征，给相机里的胶卷罐子和说明用。

表的格点顺序是 Y、Cb、Cr（Cr 变化最快），每个值 6 位，32 是中性。量法：
  * 十一级灰走一遍表，得到反差、最黑处抬起多少、中间灰和明暗两头偏什么颜色；
  * 天蓝、叶绿、肤色三块颜色走一遍表，得到三条色带；
  * 三块颜色的平均彩度和原来比，得到浓淡。
"""
import struct

import numpy as np

SKY, LEAF, SKIN = (96, 150, 208), (92, 124, 62), (212, 164, 136)
MAGIC, REC = b'GTON', 8
FADED, VALID = 0x80, 0x8000
# 位 0..1 反差，位 2..4 偏色，位 5..6 浓淡，位 7 黑位抬起，位 15 有效；文字在 gate_g100d.inc 的 tone_text
CONTRAST = ('低反差', '', '高反差')
TINT = ('', '暖调', '冷调', '偏绿', '偏品红', '暗冷亮暖')
COLOUR = ('黑白', '淡彩', '自然色', '浓彩')


def ycc(rgb):
    r, g, b = np.moveaxis(np.asarray(rgb, float), -1, 0)
    y = .299 * r + .587 * g + .114 * b
    return np.stack([y, (b - y) * .564 + 128, (r - y) * .713 + 128], -1)


def rgb(c):
    y, u, v = np.moveaxis(np.asarray(c, float), -1, 0)
    u, v = u - 128, v - 128
    return np.clip(np.stack([y + 1.403 * v, y - .344 * u - .714 * v, y + 1.773 * u], -1), 0, 255)


def through(table, colours):
    """RGB 0..255 -> Y, Cb, Cr 0..255，三线性。"""
    t = np.frombuffer(bytes(table[:2187]), np.uint8).reshape(9, 9, 9, 3) * np.array([255 / 63, 4, 4])
    p = np.clip(ycc(colours) / 32, 0, 7.9999)
    i, f, out = p.astype(int), p % 1, 0
    for a in range(8):
        k = (a >> 2) & 1, (a >> 1) & 1, a & 1
        w = np.prod([np.where(k[n], f[:, n], 1 - f[:, n]) for n in range(3)], 0)
        out = out + w[:, None] * t[i[:, 0] + k[0], i[:, 1] + k[1], i[:, 2] + k[2]]
    return out


def tone(table):
    grey = through(table, [(v, v, v) for v in range(0, 256, 25)])
    lum, warmth = grey[:, 0], grey[:, 2] - grey[:, 1]
    bands, before = through(table, [SKY, LEAF, SKIN]), ycc([SKY, LEAF, SKIN])
    chroma = lambda c: np.hypot(c[:, 1] - 128, c[:, 2] - 128).mean()
    sat, slope = chroma(bands) / chroma(before), (lum[7] - lum[3]) / 100
    mid = grey[4:8, 1:].mean(0) - 128
    warm, green, split = mid[1] - mid[0], -mid.sum(), warmth[7:10].mean() - warmth[1:4].mean()
    if sat < .14:
        colour, tint = 0, 2 if warm < -2.5 else 1 if warm > 2.5 else 0
        bands = np.stack([lum[[8, 5, 3]], np.full(3, 128.), np.full(3, 128.)], 1)
    else:
        colour = 1 if sat < .84 else 2 if sat < 1.2 else 3
        tint = 5 if split > 5.5 else 1 if warm > 3 else 2 if warm < -3 else 3 if green > 3.5 else 4 if green < -3.5 else 0
    contrast = 0 if slope < .945 else 2 if slope > 1.2 else 1
    code = contrast | tint << 2 | colour << 5 | (FADED if lum[0] > 11 else 0) | VALID
    return dict(code=code, bands=rgb(bands), slope=slope, sat=sat, mid=mid, split=split, black=lum[0])


def pack565(c):
    r, g, b = (int(round(v)) for v in c)
    return (r >> 3) << 11 | (g >> 2) << 5 | b >> 3


def record(table):
    t = tone(table)
    return struct.pack('<4H', *(pack565(b) for b in t['bands']), t['code'])


def trailer(tables):
    """每个 LUT 8 字节，接在 MYLUTS.BIN 末尾；旧固件不看这一段。"""
    return b''.join(record(t) for t in tables) + MAGIC + struct.pack('<I', len(tables))


def words(code):
    parts = TINT[code >> 2 & 7], COLOUR[code >> 5 & 3], CONTRAST[code & 3], '灰黑位' if code & FADED else ''
    return ' · '.join(w for w in parts if w)
