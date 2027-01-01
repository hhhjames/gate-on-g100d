"""Generate the curated 112-LUT global master & LUMIX Lab community collection (`toolbox/films/world-luts.zip`)
calibrated specifically for the Panasonic DC-G100D 9x9x9 6-bit hardware LUT pipeline,
with bespoke authentic retro film-box & creator-card covers (`.box`, 1,572 B each) and precomputed anti-banding `.tab` tables.

Gate 1.0 Color Science Upgrades (Anti-Cast & Anti-Banding for G100D Standard Photo Style):
  1. C^2-smooth perceptual OKLab hue/chroma/luminance shaping (eliminates 60-deg HSV sector kinks);
  2. Linear-light WB gain & film-dye 3x3 crosstalk + soft highlight gamut roll-off before sRGB clip;
  3. Bell-tapered film-paper highlight toning (peaks softly around L=0.72 and returns smoothly to paper
     white at L=1.0, eliminating the Y=224->255 pink-to-cyan cloud/skin highlight reversal);
  4. Optional G100D Standard Venus-Engine skin-tone guard (cleans subtle yellow-green indoor skin cast);
  5. Fitted through the upgraded 3D curvature-regularized anti-banding solver in `tools/lut_fit.py`.

Every LUT is an original color-science recipe released under MIT + Commons Clause alongside Gate on G100D.

    python -B tools/gen_world_luts.py
"""
import json
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
TOP = HERE.parent
sys.path[:0] = [str(HERE)]

import lut_box  # noqa: E402
import lut_fit as fit  # noqa: E402
import lut_tone  # noqa: E402
import make_luts  # noqa: E402

N = 17  # 17^3 .cube (~145 KB each, ~42 KB compressed; fast & exact for both camera & phone)


# ---- Perceptual Linear-Light + OKLab Color Science Engine (Rec.709 -> Rec.709) ----

def _srgb_to_linear(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.04045, x / 12.92, np.power((x + 0.055) / 1.055, 2.4))


def _linear_to_srgb(x):
    x = np.clip(x, 0.0, 1.0)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-8), 1.0 / 2.4) - 0.055)


def _soft_clip_linear(x, knee=0.88):
    """Smooth C^1 shoulder compression near 1.0 so bright skies/skin never invert hue on hard clip."""
    hi = x > knee
    span = 1.0 - knee
    excess = np.maximum(x - knee, 0.0) / span
    compressed = knee + span * (excess / (1.0 + excess * 0.45)) * 1.45 / 1.45
    # Asymptotic roll-off that reaches <= 1.0 smoothly
    compressed = knee + span * np.tanh(excess)
    return np.where(hi, compressed, np.maximum(x, 0.0))


def _linear_to_oklab(rgb):
    """Exact Björn Ottosson linear sRGB -> OKLab (L, a, b)."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    l = np.cbrt(np.maximum(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.0))
    m = np.cbrt(np.maximum(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0))
    s = np.cbrt(np.maximum(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b, 0.0))
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    a = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    b_ = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    return L, a, b_


def _oklab_to_linear(L, a, b_):
    l = L + 0.3963377774 * a + 0.2158037573 * b_
    m = L - 0.1055613458 * a - 0.0638541728 * b_
    s = L - 0.0894841775 * a - 1.2914855480 * b_
    l3, m3, s3 = l * l * l, m * m * m, s * s * s
    r = +4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3
    g = -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3
    b = -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3
    return np.stack([r, g, b], axis=-1)


def _smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _ok_hue_weight(h_deg, center_deg, width_deg=48.0):
    """C^2-continuous raised-cosine angular bell in OKLab hue (zero HSV 60-degree kinks!)."""
    d = np.abs(((h_deg - center_deg + 180.0) % 360.0) - 180.0)
    x = np.clip(d / width_deg, 0.0, 1.0)
    return 0.5 * (1.0 + np.cos(np.pi * x))


def _s_curve(x, contrast=1.0, pivot=0.46, toe=0.0, shoulder=0.0, gamma=1.0):
    """Smooth C^2 filmic tone curve calibrated to sit cleanly atop G100D Standard Photo Style."""
    y = np.clip(x, 0.0, 1.0)
    if gamma != 1.0:
        y = np.power(np.maximum(y, 1e-6), gamma)
    if contrast != 1.0:
        lo = y <= pivot
        y_lo = pivot * np.power(np.maximum(y / max(pivot, 1e-4), 1e-6), contrast)
        y_hi = 1.0 - (1.0 - pivot) * np.power(np.maximum((1.0 - y) / max(1.0 - pivot, 1e-4), 1e-6), contrast)
        y = np.where(lo, y_lo, y_hi)
    if shoulder > 0:
        # Smooth filmic shoulder compression that still approaches 1.0 gracefully
        hi_t = np.maximum(y - 0.52, 0.0)
        y = y / (1.0 + shoulder * (hi_t ** 1.65)) * (1.0 + shoulder * (0.48 ** 1.65))
        y = np.clip(y, 0.0, 1.0)
    if toe != 0.0:
        if toe > 0:
            y = toe + (1.0 - toe) * y
        else:
            # Soft shadow crush (smooth knee instead of hard linear clip at 0 -> prevents dark banding!)
            k = -toe
            y = np.where(y < k * 2.5, (y * y) / (4.0 * k * 2.5 / 2.5) * 0.5 + np.maximum(y - k, 0.0) * 0.5, (y - k) / (1.0 - k))
            # Monotonic exact soft-toe curve: y' = y - k * (1 - y)^3 (anchored at 0 and 1, C^2 smooth!)
            y = np.clip(x_in := np.clip(x if gamma == 1.0 and contrast == 1.0 else y, 0.0, 1.0), 0.0, 1.0)
            y = np.clip(y - k * ((1.0 - y) ** 2.6) * (y / (y + 0.04)), 0.0, 1.0)
    return np.clip(y, 0.0, 1.0)


def _s_curve_clean(x, contrast=1.0, pivot=0.46, toe=0.0, shoulder=0.0, gamma=1.0):
    """Exact C^2 monotonic filmic tone curve with smooth soft-toe & soft-shoulder (zero shadow/highlight cliff)."""
    y = np.clip(x, 0.0, 1.0)
    if gamma != 1.0:
        y = np.power(np.maximum(y, 1e-6), gamma)
    if contrast != 1.0:
        lo = y <= pivot
        y_lo = pivot * np.power(np.maximum(y / max(pivot, 1e-4), 1e-6), contrast)
        y_hi = 1.0 - (1.0 - pivot) * np.power(np.maximum((1.0 - y) / max(1.0 - pivot, 1e-4), 1e-6), contrast)
        y = np.where(lo, y_lo, y_hi)
    if shoulder > 0:
        hi_t = np.maximum(y - 0.52, 0.0)
        y = y / (1.0 + shoulder * (hi_t ** 1.65)) * (1.0 + shoulder * (0.48 ** 1.65))
        y = np.clip(y, 0.0, 1.0)
    if toe > 0.0:
        y = toe + (1.0 - toe) * y
    elif toe < 0.0:
        # Smooth shadow deepening anchored cleanly at 0 and 1 (no harsh black clipping cliff!)
        k = -toe
        y = np.clip(y * (1.0 - k * 2.2 * np.power(1.0 - y, 2.2)), 0.0, 1.0)
    return np.clip(y, 0.0, 1.0)


# Map familiar sRGB-style hue degrees (0=R, 30=Orange/Skin, 60=Yellow, 120=Green, 180=Cyan, 210=Sky, 240=Blue, 300=Magenta)
# to exact OKLab perceptual hue angles (so recipes stay intuitive & calibrated!)
_SRGB_TO_OK_ANCHORS_IN = np.array([0., 30., 60., 120., 180., 210., 240., 270., 300., 330., 360.])
_SRGB_TO_OK_ANCHORS_OK = np.array([29., 53., 110., 142., 195., 232., 264., 296., 328., 356., 389.])


def _to_ok_deg(deg):
    return float(np.interp(deg % 360.0, _SRGB_TO_OK_ANCHORS_IN, _SRGB_TO_OK_ANCHORS_OK) % 360.0)


def apply_recipe(grid, **p):
    """Apply a G100D-calibrated perceptual OKLab + linear-light recipe to an (N, N, N, 3) float32 grid."""
    x = grid.astype(np.float32).copy()

    # 1. Physical linear-light white-balance gain & optional 3x3 film-dye matrix
    if 'gain' in p or 'matrix' in p:
        lin = _srgb_to_linear(x)
        if 'gain' in p:
            g_lin = np.power(np.array(p['gain'], dtype=np.float32), 2.2)
            lin = lin * g_lin
        if 'matrix' in p:
            m = np.array(p['matrix'], dtype=np.float32)
            lin = lin @ m.T
        lin = _soft_clip_linear(lin, knee=0.90)
        x = _linear_to_srgb(lin)

    # 2. Smooth C^2 luminance-preserving or RGB filmic tone curve
    contrast = p.get('contrast', 1.0)
    pivot = p.get('pivot', 0.46)
    toe = p.get('toe', 0.0)
    shoulder = p.get('shoulder', 0.0)
    gamma = p.get('gamma', 1.0)
    ch_gamma = p.get('ch_gamma', (1.0, 1.0, 1.0))
    for c in range(3):
        x[..., c] = _s_curve_clean(x[..., c], contrast=contrast, pivot=pivot, toe=toe, shoulder=shoulder, gamma=gamma * ch_gamma[c])

    # 3. Monochrome path (exact neutral grey unless explicitly selenium/sepia toned!)
    if 'bw' in p:
        w = np.array(p['bw'], dtype=np.float32)
        w = w / w.sum()
        lin = _srgb_to_linear(x)
        y_lin = np.clip(lin[..., 0] * w[0] + lin[..., 1] * w[1] + lin[..., 2] * w[2], 0.0, 1.0)
        y = _linear_to_srgb(y_lin)
        if 'bw_contrast' in p:
            y = _s_curve_clean(y, contrast=p['bw_contrast'], pivot=p.get('bw_pivot', 0.47),
                               toe=p.get('bw_toe', 0.0), shoulder=p.get('bw_shoulder', 0.0))
        x = np.stack([y, y, y], axis=-1)
    else:
        # 4. C^2-smooth Perceptual OKLab Chroma / Hue / Luminance Shaping (zero HSV sector kinks!)
        lin = _srgb_to_linear(x)
        L, a, b_ = _linear_to_oklab(lin)
        C = np.hypot(a, b_)
        H = np.degrees(np.arctan2(b_, a)) % 360.0

        sat = p.get('sat', 1.0)
        vib = p.get('vib', 0.0)
        # Smooth vibrance: boosts muted chroma while protecting already-saturated colors from clipping
        c_scale = sat + vib * (1.0 - _smoothstep(0.06, 0.24, C))
        C_new = C * np.maximum(c_scale, 0.0)
        H_new = H.copy()
        L_new = L.copy()

        # Optional G100D Standard Venus-Engine subtle skin-tone cleanliness (gently pulls yellow-green cast out of skin)
        if p.get('skin_guard', True):
            sk_h = _ok_hue_weight(H, _to_ok_deg(30.0), 34.0)
            sk_c = _smoothstep(0.02, 0.065, C) * (1.0 - _smoothstep(0.14, 0.22, C))
            sk_l = _smoothstep(0.32, 0.52, L) * (1.0 - _smoothstep(0.84, 0.96, L))
            sk_w = sk_h * sk_c * sk_l
            H_new = (H_new - 2.2 * sk_w) % 360.0      # gently shifts G100D yellowish skin toward rosy-neutral

        # Selective hue bands (C^2 raised-cosine in OKLab — ultra-smooth for 9x9x9 trilinear interpolation!)
        for center, dh, ds, dv, width in p.get('hsl', ()):
            # Minimum smooth angular width 44° so a 9x9x9 lattice represents every hue shift without tearing
            w_eff = max(float(width), 44.0)
            ok_c = _to_ok_deg(center)
            wt = _ok_hue_weight(H, ok_c, w_eff) * _smoothstep(0.015, 0.085, C)
            H_new = (H_new + dh * wt) % 360.0
            C_new = C_new * np.clip(1.0 + ds * wt, 0.0, 2.2)
            L_new = np.clip(L_new + dv * 0.42 * wt * (1.0 - np.abs(2.0 * L - 1.0) ** 2), 0.0, 1.0)

        # Filmic highlight desaturation toward creamy paper white (prevents colorful sky/skin clipping!)
        hi_desat = p.get('hi_desat', 0.10)
        if hi_desat > 0:
            hi_w = _smoothstep(0.74, 0.98, L_new)
            C_new = C_new * (1.0 - hi_desat * hi_w)

        # Soft chroma gamut ceiling (prevents harsh sRGB cube-edge clipping -> kills banding in saturated blues/reds!)
        C_new = C_new / (1.0 + 0.35 * np.maximum(C_new - 0.22, 0.0))

        rad = np.radians(H_new)
        lin_out = _oklab_to_linear(L_new, C_new * np.cos(rad), C_new * np.sin(rad))
        # Smooth gamut-preserving desaturation toward luminance if any linear RGB channel goes < 0 or > 1
        y_luma = np.clip(0.2126 * lin_out[..., 0] + 0.7152 * lin_out[..., 1] + 0.0722 * lin_out[..., 2], 0.0, 1.0)[..., None]
        lo_ex = np.maximum(-lin_out.min(axis=-1, keepdims=True), 0.0)
        hi_ex = np.maximum(lin_out.max(axis=-1, keepdims=True) - 1.0, 0.0)
        pull_lo = lo_ex / np.maximum(y_luma + lo_ex, 1e-5)
        pull_hi = hi_ex / np.maximum((1.0 - y_luma) + hi_ex, 1e-5)
        pull = np.clip(np.maximum(pull_lo, pull_hi), 0.0, 1.0)
        lin_out = lin_out * (1.0 - pull) + y_luma * pull
        x = _linear_to_srgb(_soft_clip_linear(lin_out, knee=0.95))

    # 5. Bell-Tapered Shadow / Midtone / Highlight Split Toning
    # CRITICAL ANTI-BANDING FIX: Highlight tint peaks softly around lum=0.72 and smoothly tapers toward
    # paper-white at lum=1.0, completely eliminating the Y=224->255 pink-to-cyan highlight hue reversal!
    lum = (0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2])[..., None]
    if 'sh_tint' in p:
        # Smooth shadow bell: tapers gently at deep 0 (unless toe > 0 lifts blacks) so blacks stay grounded
        sh_t = np.clip(1.0 - lum / 0.46, 0.0, 1.0)
        sh_w = (sh_t * sh_t * (3.0 - 2.0 * sh_t)) * (1.0 if toe > 0.015 else _smoothstep(0.0, 0.07, lum))
        x = x + sh_w * np.array(p['sh_tint'], dtype=np.float32)
    if 'mid_tint' in p:
        mid_w = np.exp(-((lum - 0.48) / 0.25) ** 2)
        x = x + mid_w * np.array(p['mid_tint'], dtype=np.float32)
    if 'hi_tint' in p:
        hi_in = _smoothstep(0.42, 0.74, lum)
        # Keep mild warmth into 0.92, taper smoothly by 1.0 so bright clouds never snap back abruptly
        hi_out = 1.0 - 0.65 * _smoothstep(0.84, 1.0, lum)
        x = x + (hi_in * hi_out) * np.array(p['hi_tint'], dtype=np.float32)

    # 6. Creamy white ceiling (optional print paper white)
    if p.get('white_cap', 1.0) < 1.0:
        x = x * p['white_cap']
    return np.clip(x, 0.0, 1.0)


# ---- 112 Curated Global Master, LUMIX Lab & Community LUTs across 14 Clean Categories ----
# The card takes 128 since Gate 1.2 (96 before). New series go to the end: a camera remembers its LUT by number. Every series <= 19 UTF-8 bytes, every name <= 19 UTF-8 bytes, zero duplicates!
# box_style: (style_kind, bg_hex, band_hex, accent_hex, text_hex, badge_top, badge_big, badge_sub)

NEW_SERIES = ('国民胶卷', '传奇胶卷')                      # since Gate 1.2
RECIPES = [
    # ==== 1. LUMIX 精选 (10: LUMIX Lab / Reddit r/Lumix / 小红书口碑榜首) ====
    ('LUMIX 精选', '安大略湖', 'LUMIX Lab 全球高赞榜首（Ross Ontario 风格）：柯达感青蓝通透晴空、暖琥珀高光与明快街头反差', 'LUMIX Lab Ontario Style',
     ('lumix_lab', '#132430', '#1F6C8A', '#F29C38', '#F6FAFC', 'LUMIX', 'ONT', 'ONTARIO'),
     dict(contrast=1.16, pivot=0.45, toe=0.008, shoulder=0.22, sat=1.12, vib=0.14, gain=(1.018, 1.00, 0.962), hi_desat=0.12,
          hsl=[(204, -10, 0.24, -0.08, 50), (42, -8, 0.22, 0.04, 46), (122, 12, -0.14, -0.08, 52), (4, -4, 0.14, -0.02, 44)],
          sh_tint=(-0.018, 0.008, 0.020), hi_tint=(0.030, 0.016, -0.018))),

    ('LUMIX 精选', '大地青绿', 'LUMIX Lab 全球榜单人气王（Earth 风格）：深邃高级青绿林木、冷冽电影暗部与雕塑般对比度', 'LUMIX Lab Earth Style',
     ('lumix_lab', '#12221E', '#24584C', '#D7FF3E', '#EEF8F4', 'LUMIX', 'ERT', 'EARTH'),
     dict(contrast=1.22, pivot=0.44, toe=-0.008, shoulder=0.20, sat=0.94, vib=0.08, hi_desat=0.14,
          hsl=[(142, 16, 0.18, -0.12, 54), (200, -10, 0.16, -0.10, 50), (42, -6, 0.10, 0.02, 46), (22, -2, -0.06, 0.02, 44)],
          sh_tint=(-0.020, 0.014, 0.018), hi_tint=(0.012, 0.012, -0.004))),

    ('LUMIX 精选', '落日蓝调', 'LUMIX Lab 官方精选（Sunset Hour 风格）：冷调蓝调时刻暗部与细腻橘金落日余晖平滑交织', 'LUMIX Lab Sunset Hour',
     ('lumix_lab', '#182038', '#385284', '#F08C42', '#FFF6EC', 'LUMIX', 'DUSK', 'SUNSET'),
     dict(contrast=1.10, pivot=0.46, toe=0.016, shoulder=0.26, sat=1.02, vib=0.10, hi_desat=0.12,
          hsl=[(220, -6, 0.20, -0.08, 52), (28, -8, 0.24, 0.05, 46), (344, 6, 0.16, 0.02, 46), (118, 16, -0.24, -0.08, 50)],
          sh_tint=(-0.016, 0.002, 0.026), mid_tint=(0.008, 0.002, 0.004), hi_tint=(0.036, 0.016, -0.016))),

    ('LUMIX 精选', '芙蓉暖彩', 'LUMIX 社区口碑日常（Ross Hibiscus 风格）：轻盈柔和的暖珊瑚胶片色、柔滑通透肤色与舒展高光', 'LUMIX Lab Hibiscus Style',
     ('lumix_lab', '#2B1F22', '#B8565A', '#F4C6A0', '#FFF6F2', 'LUMIX', 'HIB', 'HIBIS'),
     dict(contrast=1.02, pivot=0.48, toe=0.022, shoulder=0.28, gamma=0.95, sat=1.02, vib=0.08, gain=(1.02, 1.00, 0.965), hi_desat=0.14,
          hsl=[(354, 4, 0.18, 0.04, 46), (26, -4, 0.04, 0.06, 44), (128, 10, -0.14, 0.00, 50), (206, -8, 0.04, 0.04, 48)],
          sh_tint=(0.004, 0.002, 0.006), hi_tint=(0.026, 0.014, -0.006), white_cap=0.988)),

    ('LUMIX 精选', '灰烬纪实', 'LUMIX 社区低调耐看纪实（Ross Ash 风格）：克制灰褐与冷橄榄中间调，阴天街头极具胶片高级感', 'LUMIX Lab Ash Style',
     ('lumix_lab', '#202224', '#5A6064', '#B8AE9A', '#F2F2EE', 'LUMIX', 'ASH', 'MUTE DOC'),
     dict(contrast=1.08, pivot=0.47, toe=0.026, shoulder=0.24, sat=0.72, hi_desat=0.16,
          hsl=[(112, 10, -0.28, -0.08, 52), (206, -12, -0.22, -0.06, 50), (30, -2, -0.06, 0.03, 44)],
          sh_tint=(-0.008, 0.004, 0.008), hi_tint=(0.010, 0.010, 0.002), white_cap=0.978)),

    ('LUMIX 精选', '雨伞微凉', 'Reddit 拍照好评款（Selishots Umbrella 风格）：阴雨天专属冷青蓝情绪调，保留皮肤纯净不发灰', 'LUMIX Selishots Umbrella',
     ('lumix_lab', '#162430', '#38607A', '#A8C8DC', '#F2F8FC', 'LUMIX', 'RAIN', 'UMBRELA'),
     dict(contrast=1.10, pivot=0.46, toe=0.020, shoulder=0.24, sat=0.86, hi_desat=0.16,
          hsl=[(212, -6, 0.16, -0.06, 52), (178, 8, 0.10, -0.04, 48), (112, 16, -0.26, -0.06, 52), (24, -2, -0.02, 0.05, 44)],
          sh_tint=(-0.018, 0.006, 0.024), hi_tint=(0.002, 0.008, 0.012), white_cap=0.985)),

    ('LUMIX 精选', '街头集市', 'Reddit 扫街高频直出（Selishots Street Fair 风格）：明快暖阳高光配清爽冷影，人文烟火气十足', 'LUMIX Selishots Street Fair',
     ('lumix_lab', '#26221C', '#8C6238', '#4290A4', '#FFF8EC', 'LUMIX', 'FAIR', 'STREET'),
     dict(contrast=1.12, pivot=0.46, toe=0.012, shoulder=0.24, sat=1.04, vib=0.10, gain=(1.018, 1.00, 0.968), hi_desat=0.12,
          hsl=[(34, -4, 0.14, 0.04, 46), (206, -8, 0.10, -0.06, 50), (118, 10, -0.16, -0.06, 50), (0, -2, 0.12, -0.02, 44)],
          sh_tint=(-0.012, 0.004, 0.014), hi_tint=(0.024, 0.016, -0.014))),

    ('LUMIX 精选', '青绿苔痕', '小红书 S9 爆款森林绿调：重塑植物光谱，让公园林木呈现温润高级的墨翠青绿，绝不发荧光', 'LUMIX Lab Moss Forest',
     ('lumix_lab', '#142B1E', '#3A7452', '#C6D8A4', '#F4FAF2', 'LUMIX', 'MOSS', 'FOREST'),
     dict(contrast=1.08, pivot=0.46, toe=0.018, shoulder=0.26, sat=0.94, hi_desat=0.14,
          hsl=[(126, 12, 0.20, -0.10, 56), (86, 18, -0.14, -0.06, 48), (204, -10, -0.08, -0.04, 50), (24, -2, -0.04, 0.04, 44)],
          sh_tint=(-0.014, 0.018, 0.006), hi_tint=(0.012, 0.014, -0.004), white_cap=0.985)),

    ('LUMIX 精选', '晴天薄荷', '小红书 S9 新手百搭人像日常（蓝漾/薄荷系）：轻日系微冷清透感，阴天晴天直出都干净清爽', 'LUMIX Lab Sunny Mint',
     ('lumix_lab', '#22484E', '#64B2AC', '#F4E6C8', '#F6FFFC', 'LUMIX', 'MINT', 'AIRY DAY'),
     dict(contrast=0.96, pivot=0.49, toe=0.022, shoulder=0.26, gamma=0.93, sat=0.96, vib=0.08, hi_desat=0.16,
          hsl=[(178, -6, 0.16, 0.06, 50), (206, -10, 0.10, 0.06, 50), (116, 14, -0.12, 0.04, 50), (24, -2, -0.06, 0.06, 44)],
          sh_tint=(-0.010, 0.014, 0.016), hi_tint=(0.008, 0.012, 0.010), white_cap=0.99)),

    ('LUMIX 精选', '夏日糖果', '小红书旅行打卡高赞（Candy 风格）：明亮高明度青蓝晴空配暖橙建筑撞色，度假感拉满', 'LUMIX Lab Candy Travel',
     ('lumix_lab', '#1C6E8C', '#52B6D6', '#F49266', '#FFFDF8', 'LUMIX', 'CNDY', 'CANDY'),
     dict(contrast=1.02, pivot=0.48, toe=0.020, shoulder=0.24, gamma=0.92, sat=1.06, vib=0.14, hi_desat=0.14,
          hsl=[(196, -10, 0.22, 0.06, 52), (26, -6, 0.20, 0.06, 46), (348, 6, 0.14, 0.05, 46), (116, 12, -0.14, 0.04, 48)],
          sh_tint=(-0.010, 0.010, 0.018), hi_tint=(0.024, 0.014, -0.008))),

    # ==== 2. 哈苏影调 (6) ====
    ('哈苏影调', '哈苏 自然色', '中画幅 HNCS 自然色彩：瓷润干净肤色、深邃翡翠绿与丝绸级高光过渡', 'Hasselblad HNCS Natural',
     ('hasselblad', '#1C1F24', '#313740', '#F06A22', '#F5F6F2', 'HASSEL', 'HNCS', 'NATURAL'),
     dict(contrast=1.06, pivot=0.46, toe=0.004, shoulder=0.28, sat=1.04, vib=0.10, hi_desat=0.12,
          matrix=[[1.015, -0.015, 0.000], [-0.005, 1.020, -0.015], [-0.008, -0.004, 1.012]],
          hsl=[(130, 5, 0.14, -0.06, 52), (24, -2, -0.04, 0.04, 44), (212, -3, 0.08, -0.04, 48), (355, 2, 0.08, -0.02, 44)])),

    ('哈苏影调', '哈苏 人像', 'X2D 棚拍与户外人像色：柔滑蜜桃瓷肌、舒展中间调与通透奶油高光', 'Hasselblad HNCS Portrait',
     ('hasselblad', '#282422', '#6E5A52', '#F06A22', '#FAF6F0', 'HASSEL', 'PRT', 'PORTRAIT'),
     dict(contrast=0.98, pivot=0.48, toe=0.012, shoulder=0.30, gamma=0.96, sat=0.96, vib=0.08, hi_desat=0.16,
          hsl=[(24, -3, -0.04, 0.07, 46), (0, -2, 0.06, 0.02, 44), (125, 8, -0.14, -0.02, 52), (208, -4, -0.06, 0.04, 48)],
          hi_tint=(0.014, 0.008, 0.002))),

    ('哈苏影调', '哈苏 XPan 彩', '65:24 宽幅色彩：北欧冷冽钢青天空配焦糖暖石建筑，搭 65:24 构图框极佳', 'Hasselblad XPan Color',
     ('hasselblad', '#19222A', '#3B5668', '#E8882C', '#F4F6F8', 'XPAN', '65:24', 'NORDIC'),
     dict(contrast=1.18, pivot=0.44, toe=-0.006, shoulder=0.22, sat=0.92, vib=0.10, hi_desat=0.14,
          hsl=[(212, -10, 0.20, -0.12, 52), (34, -6, 0.20, 0.04, 46), (118, 16, -0.28, -0.10, 52), (0, -4, 0.14, -0.04, 44)],
          sh_tint=(-0.018, 0.004, 0.024), hi_tint=(0.020, 0.012, -0.010))),

    ('哈苏影调', '哈苏 XPan 黑白', '橙滤镜宽景建筑银盐黑白：压暗蓝天突出云层与建筑雕琢感，搭 65:24 框', 'Hasselblad XPan Orange-Filter B&W',
     ('hasselblad', '#141517', '#565A60', '#F06A22', '#FFFFFF', 'XPAN', 'BW', '65:24'),
     dict(bw=(0.56, 0.36, 0.08), bw_contrast=1.28, bw_pivot=0.46, bw_toe=-0.008, bw_shoulder=0.24)),

    ('哈苏影调', '哈苏 鲜艳', '中画幅风光直出：通透阿尔卑斯钴蓝天与浓郁松柏绿，艳而不溢', 'Hasselblad HNCS Vivid',
     ('hasselblad', '#142634', '#1F6A8C', '#F06A22', '#F4FAFC', 'HASSEL', 'VVD', 'LANDSCAPE'),
     dict(contrast=1.12, pivot=0.45, toe=0.002, shoulder=0.24, sat=1.12, vib=0.18, hi_desat=0.12,
          hsl=[(212, -4, 0.22, -0.08, 48), (135, 6, 0.20, -0.06, 52), (36, -3, 0.14, 0.04, 44), (0, -2, 0.12, -0.02, 44)])),

    ('哈苏影调', '飞思 商业色', '对标 Phase One IQ4 商业棚拍：纯净白平衡、丰富暗部层级与克制质感', 'Phase One IQ4 Editorial',
     ('hasselblad', '#181A1E', '#484D56', '#C8CED6', '#F8F9FA', 'PHASE1', 'IQ4', 'STUDIO'),
     dict(contrast=1.08, pivot=0.46, toe=0.006, shoulder=0.30, sat=0.98, vib=0.12, hi_desat=0.10,
          matrix=[[1.02, -0.015, -0.005], [-0.005, 1.01, -0.005], [-0.01, 0.00, 1.01]],
          hsl=[(24, -1, -0.06, 0.03, 44), (210, 2, 0.04, -0.04, 48), (120, 4, -0.08, -0.04, 50)])),

    # ==== 3. 徕卡色彩 (6) ====
    ('徕卡色彩', '徕卡 M9 CCD', '柯达 CCD 经典质感：醇厚赤陶深红、沉郁翠绿暗部与奶油暖白立体微反差', 'Leica M9 CCD Color',
     ('leica', '#1A1A1C', '#B8232A', '#D6B87A', '#F6F4EF', 'LEICA', 'M9', 'CCD COLOR'),
     dict(contrast=1.12, pivot=0.46, toe=0.008, shoulder=0.24, sat=1.06, vib=0.10, gain=(1.015, 1.00, 0.975), hi_desat=0.12,
          matrix=[[1.04, -0.025, -0.015], [-0.01, 1.015, -0.005], [-0.01, -0.005, 1.015]],
          hsl=[(0, -5, 0.24, -0.06, 46), (218, -6, 0.12, -0.10, 48), (30, -3, 0.08, 0.04, 44), (112, 12, -0.16, -0.08, 52)],
          sh_tint=(-0.008, 0.004, 0.004), hi_tint=(0.022, 0.014, -0.010))),

    ('徕卡色彩', '徕卡 经典', '沉稳旁轴纪实直出：扎实暗部、自然微暖肤色与克制油润光泽', 'Leica Classic',
     ('leica', '#201F1E', '#9C2B2B', '#C8BEB0', '#F4F3EE', 'LEICA', 'CLS', 'CLASSIC'),
     dict(contrast=1.12, pivot=0.46, toe=0.006, shoulder=0.22, sat=0.94, hi_desat=0.12,
          hsl=[(212, -6, -0.08, -0.08, 48), (115, 10, -0.18, -0.08, 50), (24, -2, 0.02, 0.03, 44)],
          hi_tint=(0.010, 0.006, -0.004))),

    ('徕卡色彩', '徕卡 永恒', 'Q3/SL3 热门 Leica Eternal：浓烈厚重油画感与深邃电影级对比度', 'Leica Eternal (ETN)',
     ('leica', '#181416', '#8C1E2E', '#E09A3E', '#FFF4E6', 'LEICA', 'ETN', 'ETERNAL'),
     dict(contrast=1.22, pivot=0.44, toe=-0.012, shoulder=0.18, sat=1.16, vib=0.14, hi_desat=0.10,
          hsl=[(0, -5, 0.22, -0.08, 44), (36, -5, 0.18, 0.02, 46), (214, -6, 0.18, -0.12, 50), (120, 8, -0.10, -0.10, 50)],
          sh_tint=(-0.008, -0.004, 0.010), hi_tint=(0.016, 0.008, -0.008))),

    ('徕卡色彩', '徕卡 当代', 'Leica Contemporary：明快通透的开放阴影、清脆自然色彩与微红润肤色', 'Leica Contemporary (CNT)',
     ('leica', '#282C32', '#64768A', '#DF8E7A', '#F8F6F2', 'LEICA', 'CNT', 'MODERN'),
     dict(contrast=1.02, pivot=0.48, toe=0.018, shoulder=0.26, gamma=0.96, sat=0.98, vib=0.10, hi_desat=0.14,
          hsl=[(16, -4, 0.08, 0.05, 44), (205, -6, 0.06, 0.04, 48), (118, 8, -0.14, 0.02, 50)],
          sh_tint=(-0.004, 0.004, 0.010), hi_tint=(0.012, 0.008, 0.002))),

    ('徕卡色彩', '徕卡 黄铜', 'Leica Brass：露铜旁轴的暖金黄铜光泽，深褐暗调与柔和暖阳人文质感', 'Leica Brass (BRS)',
     ('leica', '#2A2218', '#B8893E', '#E6D2A8', '#FFF8EC', 'LEICA', 'BRS', 'BRASS'),
     dict(contrast=1.10, pivot=0.46, toe=0.016, shoulder=0.24, sat=0.86, gain=(1.02, 1.00, 0.95), hi_desat=0.12,
          hsl=[(42, -5, 0.16, 0.02, 46), (112, -8, -0.22, -0.08, 50), (210, -12, -0.22, -0.06, 48)],
          sh_tint=(0.006, 0.003, -0.012), hi_tint=(0.028, 0.018, -0.020), white_cap=0.985)),

    ('徕卡色彩', '徕卡 硒调黑白', 'M11 Monochrom 典藏暗房：宽容丝滑银盐灰阶带经典冷紫硒调光泽', 'Leica Selenium Monochrom',
     ('leica', '#18191D', '#767985', '#D6D8E2', '#FFFFFF', 'LEICA', 'SEL', 'SELENIUM'),
     dict(bw=(0.24, 0.60, 0.16), bw_contrast=1.14, bw_pivot=0.47, bw_toe=0.018, bw_shoulder=0.26,
          sh_tint=(0.010, -0.004, 0.022), mid_tint=(0.004, -0.002, 0.008), hi_tint=(0.010, 0.006, -0.002))),

    # ==== 4. 富士胶片 (15: 全明星富士胶片模拟 + 反转片传奇 Velvia 50 / Provia 100F + 社区口碑配方) ====
    ('富士胶片', '富士 Velvia 50', '风光反转片之王（Fujichrome Velvia 50）：宝石般浓郁翠绿、深邃钴蓝晴空、炽烈日落红紫与清脆正片微反差', 'Fujichrome Velvia 50',
     ('velvia', '#149448', '#1870C8', '#C4A66E', '#1E2220', 'FUJI', 'V50', 'VELVIA'),
     dict(contrast=1.22, pivot=0.45, toe=-0.010, shoulder=0.20, sat=1.18, vib=0.18, hi_desat=0.12,
          matrix=[[1.03, -0.02, -0.01], [-0.01, 1.035, -0.025], [-0.01, -0.01, 1.02]],
          hsl=[(132, 8, 0.24, -0.08, 54), (218, -5, 0.24, -0.10, 50), (350, 4, 0.22, -0.02, 46), (26, -2, 0.04, 0.04, 44)],
          sh_tint=(-0.010, 0.002, 0.014), hi_tint=(0.014, 0.006, 0.008))),

    ('富士胶片', '富士 Provia 100F', '专业日光标准反转片（Fujichrome Provia 100F）：纯净通透白平衡、精准清亮青蓝与细腻耐看的专业直出反差', 'Fujichrome Provia 100F',
     ('velvia', '#149448', '#246CA8', '#D8DCE0', '#1B2228', 'FUJI', '100F', 'PROVIA'),
     dict(contrast=1.12, pivot=0.46, toe=0.002, shoulder=0.24, sat=1.08, vib=0.14, hi_desat=0.10,
          hsl=[(212, -4, 0.16, -0.06, 48), (128, 4, 0.12, -0.04, 50), (24, -2, 0.02, 0.04, 44), (356, 2, 0.10, -0.02, 44)],
          sh_tint=(-0.006, 0.002, 0.010), hi_tint=(0.006, 0.006, 0.004))),

    ('富士胶片', '经典负片 NC', '富士扫街标志负片：高反差暗青绿阴影 + 清透微洋红肤色，阴晴通用', 'Fujifilm Classic Neg',
     ('fuji', '#175940', '#C63E38', '#E9DFCE', '#FFFFFF', 'FUJIFILM', 'NC', 'CLASSIC NEG'),
     dict(contrast=1.18, pivot=0.45, toe=0.008, shoulder=0.22, sat=0.98, hi_desat=0.12,
          hsl=[(125, 16, -0.22, -0.10, 54), (0, -5, 0.14, -0.04, 44), (24, -4, -0.06, 0.04, 44), (208, -10, -0.06, -0.06, 48)],
          sh_tint=(-0.016, 0.012, 0.008), hi_tint=(0.016, 0.006, -0.010))),

    ('富士胶片', '怀旧负片 NN', '琥珀暖金高光配深沉青蓝阴影，70 年代美国新彩色摄影韵味', 'Fujifilm Nostalgic Neg',
     ('fuji', '#7B3E26', '#C87D3A', '#265363', '#FFF5E6', 'FUJIFILM', 'NN', 'NOSTALGIC'),
     dict(contrast=1.10, pivot=0.46, toe=0.014, shoulder=0.24, sat=1.02, hi_desat=0.12,
          hsl=[(34, -5, 0.14, 0.04, 46), (56, -8, 0.12, 0.02, 46), (112, 12, -0.18, -0.08, 50), (205, -12, 0.04, -0.06, 50)],
          sh_tint=(-0.014, 0.006, 0.016), mid_tint=(0.010, 0.004, -0.008), hi_tint=(0.032, 0.016, -0.020))),

    ('富士胶片', '经典正片 CC', '克制内敛的杂志纪实风：压低绿与蓝彩度、沉稳暗部与柔和肤色', 'Fujifilm Classic Chrome',
     ('fuji', '#2A4359', '#648394', '#D9B675', '#F4F4EF', 'FUJIFILM', 'CC', 'CHROME'),
     dict(contrast=1.12, pivot=0.46, toe=0.010, shoulder=0.24, sat=0.84, hi_desat=0.14,
          hsl=[(118, 12, -0.30, -0.10, 54), (206, -10, -0.14, -0.08, 50), (28, -3, -0.04, 0.03, 44), (0, 3, -0.08, -0.02, 44)],
          sh_tint=(-0.008, 0.002, 0.008), hi_tint=(0.010, 0.008, -0.004))),

    ('富士胶片', '富士 Reala Ace', '新一代忠实日常负片：准确自然的色彩还原配干净立体的柔和反差', 'Fujifilm Reala Ace',
     ('fuji', '#14844C', '#205EA8', '#147A46', '#FFFFFF', 'FUJIFILM', 'ACE', 'REALA'),
     dict(contrast=1.14, pivot=0.45, toe=0.005, shoulder=0.24, sat=1.02, vib=0.08, hi_desat=0.10,
          hsl=[(122, 5, -0.06, -0.04, 50), (208, -4, 0.10, -0.06, 48), (24, -2, -0.02, 0.04, 44), (0, -2, 0.08, -0.02, 44)])),

    ('富士胶片', '富士 苏格兰', 'Fujistyle 2025/2026 爆款 Reala Ace 配方（Scotland）：高地阴云暖石、深沉泥炭暗部与克制青苔', 'Fujifilm Reala Ace Scotland',
     ('fuji', '#263834', '#6E5A4C', '#2A6A52', '#F4F1E8', 'RECIPE', 'SCOT', 'HIGHLND'),
     dict(contrast=1.14, pivot=0.46, toe=0.014, shoulder=0.26, sat=0.88, gain=(1.015, 1.00, 0.968), hi_desat=0.14,
          hsl=[(126, 8, -0.22, -0.08, 54), (210, -8, -0.14, -0.08, 50), (34, -4, 0.12, 0.02, 46), (0, 2, -0.06, -0.02, 44)],
          sh_tint=(-0.010, 0.008, 0.006), hi_tint=(0.018, 0.012, -0.010), white_cap=0.985)),

    ('富士胶片', '富士 Eterna', '富士院线电影模拟：柔和低反差、丝绒暗部与温柔奶油高光，视频与阴天极佳', 'Fujifilm Eterna Cinema',
     ('fuji_cinema', '#1D2C30', '#4A6468', '#C6B898', '#F2F4F0', 'FUJIFILM', 'ETR', 'ETERNA'),
     dict(contrast=0.90, pivot=0.48, toe=0.036, shoulder=0.34, gamma=0.98, sat=0.76, vib=0.06, hi_desat=0.20,
          hsl=[(122, 10, -0.26, -0.04, 52), (204, -8, -0.14, -0.02, 50), (28, -2, -0.06, 0.03, 44)],
          sh_tint=(-0.010, 0.008, 0.010), hi_tint=(0.010, 0.008, 0.002), white_cap=0.975)),

    ('富士胶片', '富士 漂白电影', 'Eterna Bleach Bypass 留银漂白：极低彩度、凌厉深黑与冷冽银盐电影张力，建筑与雨天绝配', 'Fujifilm Eterna Bleach Bypass',
     ('fuji_cinema', '#181C20', '#4C545C', '#B8A88A', '#F4F4F0', 'FUJIFILM', 'EBB', 'BLEACH'),
     dict(contrast=1.34, pivot=0.46, toe=-0.018, shoulder=0.18, sat=0.44, hi_desat=0.20,
          hsl=[(206, -6, 0.10, -0.10, 50), (36, -4, 0.12, 0.02, 46), (120, 8, -0.20, -0.08, 50)],
          sh_tint=(-0.008, 0.002, 0.008), hi_tint=(0.008, 0.006, 0.000))),

    ('富士胶片', '富士 Acros 红', 'Acros 100 叠红滤镜：细腻银盐微反差，大幅压暗晴空云层并提亮人像肤色', 'Fujifilm Acros + Red Filter',
     ('fuji', '#181A1C', '#7C8288', '#D63830', '#FFFFFF', 'FUJIFILM', 'ACR', 'ACROS+R'),
     dict(bw=(0.66, 0.28, 0.06), bw_contrast=1.22, bw_pivot=0.48, bw_toe=0.006, bw_shoulder=0.26)),

    ('富士胶片', '富士 银盐黄滤', 'Acros + 黄滤镜（Grain Noir 街拍黑白）：经典明快街头微反差，自然分离蓝天与柔和人像灰阶', 'Fujifilm Acros + Yellow Filter',
     ('fuji', '#1A1C1E', '#6C7276', '#E8C030', '#FFFFFF', 'FUJIFILM', 'AC+Y', 'NOIR'),
     dict(bw=(0.48, 0.44, 0.08), bw_contrast=1.30, bw_pivot=0.47, bw_toe=-0.014, bw_shoulder=0.22)),

    ('富士胶片', '富士 雷吉人像', 'Fuji X Weekly 全球总榜第一（Reggie Portra）：干净暖金肤色、自然青蓝与全天候舒适日常感', 'Reggie Portra (Fuji Recipe)',
     ('fuji', '#9A6C44', '#E2C498', '#3F7280', '#FFF9F0', 'RECIPE', 'REG', 'PORTRA'),
     dict(contrast=1.02, pivot=0.48, toe=0.016, shoulder=0.28, gamma=0.96, sat=0.96, vib=0.08, gain=(1.02, 1.005, 0.965), hi_desat=0.14,
          hsl=[(26, -3, 0.02, 0.05, 46), (118, 10, -0.20, -0.04, 52), (206, -8, -0.06, 0.02, 48), (0, 2, -0.04, 0.02, 44)],
          sh_tint=(-0.004, 0.004, 0.002), hi_tint=(0.022, 0.014, -0.014), white_cap=0.988)),

    ('富士胶片', '富士 古巴负片', '全球社区年度口碑配方（Classic Cuban Negative）：暖金怀旧古巴阳光、醇厚复古彩负', 'Classic Cuban Negative',
     ('fuji', '#8C522B', '#D99E46', '#2B6E68', '#FFF8EC', 'RECIPE', 'CUBAN', 'WARM NEG'),
     dict(contrast=1.13, pivot=0.46, toe=0.018, shoulder=0.24, sat=0.96, gain=(1.025, 1.00, 0.945), hi_desat=0.12,
          hsl=[(38, -6, 0.16, 0.04, 46), (118, 12, -0.24, -0.08, 52), (202, -14, -0.08, -0.04, 48), (0, 3, 0.10, -0.02, 44)],
          sh_tint=(-0.006, 0.008, -0.008), hi_tint=(0.034, 0.020, -0.024), white_cap=0.985)),

    ('富士胶片', '富士 太平洋蓝', '清冽海风青蓝天空配暖沙大地，海滨与公路旅行首选', 'Pacific Blues',
     ('fuji', '#1B5E7A', '#3B9AB2', '#E3B46C', '#F7FAFC', 'RECIPE', 'BLUE', 'PACIFIC'),
     dict(contrast=1.12, pivot=0.46, toe=0.012, shoulder=0.20, sat=1.06, hi_desat=0.12,
          hsl=[(200, -8, 0.22, -0.06, 50), (168, 8, 0.14, -0.02, 46), (34, -4, 0.12, 0.05, 44), (108, 14, -0.18, -0.06, 48)],
          sh_tint=(-0.016, 0.008, 0.020), hi_tint=(0.020, 0.012, -0.012))),

    ('富士胶片', '富士 盛夏暖阳', '日光晴天配方（Bright Summer）：微过曝蜂蜜金阳与淡彩薄雾，盛夏午后氛围', 'Fuji Bright Summer',
     ('fuji', '#C98A2E', '#F2C96B', '#48A2A8', '#FFFBF0', 'RECIPE', 'SUN', 'SUMMER'),
     dict(contrast=0.92, pivot=0.50, toe=0.032, shoulder=0.28, gamma=0.92, sat=0.96, gain=(1.03, 1.005, 0.94), hi_desat=0.16,
          hsl=[(45, -5, 0.16, 0.06, 46), (196, -10, 0.06, 0.07, 50), (112, 12, -0.18, 0.04, 50), (22, 0, -0.05, 0.05, 44)],
          sh_tint=(0.004, 0.012, 0.006), hi_tint=(0.034, 0.022, -0.020), white_cap=0.985)),

    # ==== 5. 柯达胶卷 (7: 全球人气最高柯达 & CineStill G100D 防断层校对版) ====
    ('柯达胶卷', '柯达 Portra 400', '全球下载量第一人像负片（G100D 校对版）：柔滑蜜桃肤色、淡雅粉彩过渡与极大高光宽容度', 'Kodak Portra 400 Master',
     ('portra', '#F2C22E', '#E8D7B8', '#B86A3C', '#241C16', 'KODAK', 'P400', 'PORTRA'),
     dict(contrast=0.96, pivot=0.49, toe=0.020, shoulder=0.30, gamma=0.95, sat=0.94, vib=0.06, gain=(1.015, 1.00, 0.972), hi_desat=0.16,
          hsl=[(24, -3, -0.04, 0.07, 46), (124, 10, -0.18, 0.02, 52), (206, -6, -0.08, 0.04, 50), (0, -2, 0.04, 0.02, 44)],
          sh_tint=(-0.004, 0.004, 0.004), hi_tint=(0.018, 0.012, -0.006), white_cap=0.99)),

    ('柯达胶卷', '柯达 金 200', '全球人气日常怀旧负片（G100D 校对版）：蜂蜜暖阳、明快红黄与顺滑云层高光', 'Kodak Gold 200 Master',
     ('kodak', '#F0B822', '#C62820', '#201D1A', '#1B1814', 'KODAK', 'GOLD', '200'),
     dict(contrast=1.08, pivot=0.47, toe=0.016, shoulder=0.26, sat=1.06, vib=0.10, gain=(1.03, 1.005, 0.945), hi_desat=0.14,
          hsl=[(46, -6, 0.18, 0.05, 48), (10, -4, 0.16, 0.00, 44), (118, 8, -0.12, -0.04, 50), (208, -8, 0.06, -0.04, 48)],
          sh_tint=(-0.004, 0.004, -0.006), hi_tint=(0.032, 0.020, -0.022), white_cap=0.988)),

    ('柯达胶卷', '柯达 400 街拍', 'Ultramax 400 经典街头负片：清爽明快钴蓝天空、活力暖黄街头与利落日常反差', 'Kodak Ultramax 400',
     ('kodak', '#F0B822', '#1C56A8', '#D63022', '#1B1814', 'KODAK', 'U400', 'UMAX400'),
     dict(contrast=1.14, pivot=0.46, toe=0.010, shoulder=0.22, sat=1.10, vib=0.12, gain=(1.015, 1.00, 0.975), hi_desat=0.12,
          hsl=[(214, -4, 0.22, -0.06, 48), (48, -4, 0.18, 0.04, 46), (120, 6, -0.06, -0.04, 50), (4, -3, 0.14, -0.02, 44)],
          sh_tint=(-0.010, 0.002, 0.014), hi_tint=(0.022, 0.014, -0.012))),

    ('柯达胶卷', '柯达克罗姆 64', 'Fuji X Weekly 历史殿堂级传奇正片（KR 64）：醇厚赤红、奶油暖阳与沉稳厚实复古立体感', 'Kodachrome 64 Master',
     ('kodachrome', '#F2B81E', '#C42420', '#181818', '#FFF8E8', 'KODAK', 'KR64', 'CHROME'),
     dict(contrast=1.18, pivot=0.45, toe=0.006, shoulder=0.22, sat=1.06, vib=0.08, gain=(1.02, 1.00, 0.96), hi_desat=0.12,
          hsl=[(0, -6, 0.26, -0.06, 46), (42, -5, 0.16, 0.03, 46), (118, 12, -0.22, -0.10, 52), (210, -8, -0.06, -0.08, 48)],
          sh_tint=(-0.008, 0.002, 0.004), hi_tint=(0.026, 0.016, -0.018))),

    ('柯达胶卷', 'CineStill 400D', '电影日光卷 400D：微红暖调暗部与皮肤、清新青蓝晴空与独特日光电影胶片感', 'CineStill 400D Daylight',
     ('cinestill', '#1B2A38', '#D85828', '#3896B2', '#FFF6EC', 'CINE', '400D', 'DAYLGT'),
     dict(contrast=1.10, pivot=0.46, toe=0.016, shoulder=0.26, sat=1.06, vib=0.10, hi_desat=0.12,
          hsl=[(6, -6, 0.24, 0.02, 46), (36, -5, 0.14, 0.04, 46), (196, -10, 0.18, -0.02, 50), (116, 12, -0.14, -0.04, 50)],
          sh_tint=(0.008, -0.002, 0.006), hi_tint=(0.024, 0.012, -0.008), white_cap=0.988)),

    ('柯达胶卷', 'CineStill 800T', '全球夜拍封神卷 800T（G100D 校对版）：深邃青蓝钨丝冷夜配炽热红橙霓虹，扫夜街必备', 'CineStill 800T Tungsten',
     ('cinestill', '#0E1C2A', '#186E8C', '#E6382C', '#F2FAFC', 'CINE', '800T', 'TUNGSTN'),
     dict(contrast=1.18, pivot=0.44, toe=0.014, shoulder=0.24, sat=1.10, hi_desat=0.10, skin_guard=False,
          hsl=[(198, -8, 0.24, -0.08, 52), (4, -6, 0.28, 0.04, 46), (36, -8, 0.22, 0.05, 46), (122, 18, -0.20, -0.08, 50)],
          sh_tint=(-0.024, 0.010, 0.030), hi_tint=(0.032, 0.010, -0.016))),

    ('柯达胶卷', '圣诞彩负 100', '柯达 Aerocolor IV 航空卷分装：通透暖桃阳光，鲜亮朱红与平滑高光', 'SantaColor 100 (Aerocolor IV)',
     ('santa', '#C82226', '#F4F1E8', '#E8A824', '#1E1A18', 'SANTA', '100', 'AERO100'),
     dict(contrast=1.13, pivot=0.46, toe=0.008, shoulder=0.22, sat=1.12, vib=0.12, gain=(1.02, 1.00, 0.965), hi_desat=0.12,
          hsl=[(8, -5, 0.22, 0.02, 46), (34, -4, 0.14, 0.05, 46), (118, 10, -0.10, -0.02, 50), (205, -6, 0.12, -0.04, 48)],
          sh_tint=(-0.005, 0.003, 0.004), hi_tint=(0.026, 0.012, -0.014))),

    # ==== 6. 理光 GR (6) ====
    ('理光 GR', 'GR 正片', '理光标志性街拍正片：浓郁深蓝与红黄、扎实的微反差与明快暗部', 'Ricoh GR Positive Film',
     ('gr', '#1E2126', '#2857A4', '#E8A828', '#F6F5F0', 'RICOH GR', 'POS', 'POSITIVE'),
     dict(contrast=1.18, pivot=0.45, toe=-0.010, shoulder=0.18, sat=1.12, vib=0.12, hi_desat=0.12,
          hsl=[(212, -5, 0.18, -0.10, 48), (0, -3, 0.14, -0.03, 44), (102, 10, -0.10, -0.06, 48), (34, -3, 0.08, 0.03, 44)],
          sh_tint=(-0.008, -0.003, 0.010), hi_tint=(0.012, 0.008, -0.006))),

    ('理光 GR', 'GR 负片', 'GR IIIx 人气负片：青灰通透暗部、柔和微暖高光与自然松弛的街头肤色', 'Ricoh GR Negative Film',
     ('gr', '#2C3135', '#76928C', '#D8B48E', '#F4F2EC', 'RICOH GR', 'NEG', 'NEGATIVE'),
     dict(contrast=1.04, pivot=0.48, toe=0.022, shoulder=0.22, sat=0.88, vib=0.06, hi_desat=0.14,
          hsl=[(198, -8, -0.10, 0.02, 50), (108, 14, -0.22, -0.04, 52), (26, 2, -0.06, 0.04, 44), (0, 4, -0.08, 0.02, 44)],
          sh_tint=(-0.006, 0.010, 0.012), hi_tint=(0.016, 0.010, -0.006), white_cap=0.985)),

    ('理光 GR', 'GR 高对比黑白', '扫街硬核高对比黑白：利落明暗切分，保留光影几何线条', 'Ricoh GR Hi-Contrast B&W',
     ('gr', '#141517', '#35383E', '#F0F1EC', '#FFFFFF', 'RICOH GR', 'HC', 'HI-BW'),
     dict(bw=(0.34, 0.48, 0.18), bw_contrast=1.48, bw_pivot=0.48, bw_toe=-0.032, bw_shoulder=0.16)),

    ('理光 GR', 'GR 复古', '低饱和暖橄榄复古调，微抬黑位，自带老相册回忆感', 'Ricoh GR Retro',
     ('gr', '#3A342B', '#A68859', '#6B7D5C', '#F7F0E2', 'RICOH GR', 'RETRO', 'VINTAGE'),
     dict(contrast=0.96, pivot=0.50, toe=0.030, shoulder=0.22, sat=0.78, hi_desat=0.14,
          hsl=[(98, -12, -0.18, -0.04, 52), (205, -14, -0.24, 0.04, 50), (38, -4, 0.10, 0.04, 44)],
          sh_tint=(0.008, 0.010, -0.014), hi_tint=(0.026, 0.016, -0.020), white_cap=0.975)),

    ('理光 GR', 'GR 漂白', '留银漂白工艺：冷峻金属质感、低彩高反差，建筑与阴天利器', 'Ricoh GR Bleach Bypass',
     ('gr', '#22262A', '#6D767E', '#B89D6A', '#F2F3F0', 'RICOH GR', 'BLC', 'BLEACH'),
     dict(contrast=1.28, pivot=0.46, toe=-0.012, shoulder=0.16, sat=0.56, hi_desat=0.16,
          hsl=[(205, -8, 0.10, -0.08, 50), (35, -5, 0.12, 0.02, 44)],
          sh_tint=(-0.010, 0.002, 0.010), hi_tint=(0.008, 0.006, 0.002))),

    ('理光 GR', 'GR 跨冲', '理光标志性 Cross Process 跨冲：清冷翡翠青绿高光配深蓝复古阴影，街头氛围极强', 'Ricoh GR Cross Process',
     ('gr', '#132824', '#2A7C6E', '#E6C24A', '#F2FFF8', 'RICOH GR', 'XPRO', 'CROSS'),
     dict(contrast=1.18, pivot=0.46, toe=0.010, shoulder=0.20, sat=1.08, hi_desat=0.12, skin_guard=False,
          hsl=[(155, -8, 0.24, 0.02, 52), (218, -14, 0.18, -0.08, 50), (48, -6, 0.16, 0.04, 46), (350, 8, 0.10, -0.02, 44)],
          sh_tint=(-0.018, 0.010, 0.028), mid_tint=(-0.008, 0.014, 0.002), hi_tint=(-0.004, 0.024, -0.012))),

    # ==== 7. 森山大道 (4) ====
    ('森山大道', '森山 挑衅黑白', '极硬反差、压实深黑与高光爆裂，粗糙摇晃的挑衅美学', 'Daido Moriyama Provoke B&W',
     ('moriyama', '#111214', '#EAEAE6', '#D92B2B', '#FFFFFF', 'PROVOKE', 'BW', 'TOKYO 400'),
     dict(bw=(0.38, 0.44, 0.18), bw_contrast=1.60, bw_pivot=0.47, bw_toe=-0.048, bw_shoulder=0.14)),

    ('森山大道', '森山 新宿彩色', '紧凑机直闪彩色：深黑暗部、冲眼洋红与霓虹铬黄，野生街头张力', 'Daido Moriyama Tokyo Color',
     ('moriyama', '#161418', '#D92344', '#F4C430', '#FFF8E8', 'RECORD', 'CLR', 'SHINJUKU'),
     dict(contrast=1.26, pivot=0.44, toe=-0.026, shoulder=0.18, sat=1.22, vib=0.14, hi_desat=0.10, skin_guard=False,
          hsl=[(0, -4, 0.24, -0.04, 46), (330, 6, 0.22, 0.02, 46), (52, -4, 0.18, 0.04, 44), (210, -8, 0.12, -0.08, 48)],
          sh_tint=(-0.014, 0.006, 0.016), hi_tint=(0.020, 0.008, -0.012))),

    ('森山大道', '森山 暗夜霓虹', '新宿雨夜青绿暗部与灼热洋红/钠灯高光，紧凑夜拍冲撞感', 'Daido Moriyama Shinjuku Night',
     ('moriyama', '#0E1719', '#00B894', '#FF2E63', '#F2F4F0', 'NIGHT', '800', 'KABUKICHO'),
     dict(contrast=1.24, pivot=0.43, toe=-0.020, shoulder=0.20, sat=1.16, hi_desat=0.10, skin_guard=False,
          hsl=[(345, -6, 0.26, 0.04, 46), (38, -8, 0.18, 0.06, 44), (175, 10, 0.20, -0.02, 50), (225, -12, 0.10, -0.10, 48)],
          sh_tint=(-0.020, 0.016, 0.022), hi_tint=(0.026, -0.004, 0.010))),

    ('森山大道', '森山 闪光街拍', '机顶硬闪光质感：前景清脆亮肤、背景深沉收黑，直率纪实感', 'Daido Moriyama Flash Snap',
     ('moriyama', '#1C1B1A', '#F2EFE9', '#E65100', '#141414', 'FLASH', 'SNAP', 'GR 28MM'),
     dict(contrast=1.24, pivot=0.46, toe=-0.018, gamma=0.96, sat=1.08, hi_desat=0.22,
          hsl=[(24, -2, -0.06, 0.07, 44), (0, -4, 0.16, -0.04, 44), (120, 8, -0.18, -0.06, 50)],
          sh_tint=(-0.006, -0.004, 0.006), hi_tint=(0.014, 0.012, 0.008))),

    # ==== 8. 机型色彩 (7: 索尼 / 尼康 RED / 佳能 / 松下 S9 / 适马) ====
    ('机型色彩', '索尼 电影感', 'FX6/A7S3 招牌 S-Cinetone：清透冷灰阴影、微粉奶油肤色与顺滑高光滚降', 'Sony S-Cinetone',
     ('camera', '#1A1C20', '#4A5462', '#E86A24', '#F4F5F6', 'SONY', 'CINE', 'S-CINETONE'),
     dict(contrast=1.08, pivot=0.46, toe=0.016, shoulder=0.30, gamma=0.97, sat=0.90, vib=0.06, hi_desat=0.20,
          hsl=[(20, -4, -0.04, 0.05, 44), (124, 10, -0.18, -0.06, 52), (212, -6, 0.06, -0.06, 48)],
          sh_tint=(-0.012, 0.002, 0.016), hi_tint=(0.016, 0.010, 0.004))),

    ('机型色彩', '索尼 FL 胶片', '索尼创意外观 FL：沉稳胶片感青灰阴影、压低草绿与高级哑光反差', 'Sony Creative Look FL',
     ('camera', '#1F2526', '#4D645E', '#D8964A', '#F4F3EE', 'SONY', 'FL', 'FILM LOOK'),
     dict(contrast=1.16, pivot=0.45, toe=0.014, shoulder=0.22, sat=0.86, hi_desat=0.14,
          hsl=[(122, 14, -0.26, -0.10, 52), (206, -12, -0.12, -0.08, 50), (32, -4, 0.06, 0.03, 44)],
          sh_tint=(-0.012, 0.008, 0.010), hi_tint=(0.014, 0.010, -0.006))),

    ('机型色彩', '索尼 IN 日系', '索尼创意外观 IN（Instant）：低反差哑光空气感、温和淡雅肤色与生活日常松弛度', 'Sony Creative Look IN',
     ('camera', '#32363A', '#8E9CA0', '#E8D4B8', '#F6F7F5', 'SONY', 'IN', 'INSTANT'),
     dict(contrast=0.92, pivot=0.50, toe=0.034, shoulder=0.28, gamma=0.95, sat=0.80, hi_desat=0.18,
          hsl=[(198, -6, -0.12, 0.06, 52), (116, 10, -0.22, 0.04, 52), (26, -2, -0.06, 0.05, 44)],
          sh_tint=(-0.004, 0.006, 0.014), hi_tint=(0.014, 0.012, 0.002), white_cap=0.98)),

    ('机型色彩', '尼康 RED 影调', '尼康联名 RED CineBias 电影配方：清冷深邃的大气青灰暗调与电影质感肤色', 'Nikon x RED CineBias',
     ('camera', '#181A18', '#304448', '#E6B81A', '#F5F6F2', 'NIKON', 'RED', 'CINEBIAS'),
     dict(contrast=1.14, pivot=0.45, toe=0.010, shoulder=0.26, sat=0.90, hi_desat=0.16,
          hsl=[(196, -8, 0.08, -0.08, 52), (118, 12, -0.22, -0.08, 50), (26, -2, 0.04, 0.04, 44), (0, 2, 0.06, -0.04, 44)],
          sh_tint=(-0.016, 0.010, 0.016), hi_tint=(0.012, 0.010, -0.004))),

    ('机型色彩', '佳能 人像', '经典佳能人像直出精髓：白里透红的柔润肤色、清亮通透高光与讨喜鲜活色彩', 'Canon EOS Portrait',
     ('camera', '#281E1E', '#B8282C', '#F4D8CE', '#FFFFFF', 'CANON', 'EOS', 'PORTRAIT'),
     dict(contrast=1.02, pivot=0.48, toe=0.010, shoulder=0.26, gamma=0.95, sat=1.02, vib=0.08, hi_desat=0.14,
          hsl=[(20, -6, 0.04, 0.07, 46), (0, -4, 0.08, 0.03, 44), (125, 6, -0.06, 0.02, 48), (210, -4, 0.06, 0.03, 48)],
          hi_tint=(0.014, 0.006, 0.008))),

    ('机型色彩', '松下 S9 日常', 'LUMIX Lab 社区人气生活街拍：柔和暖蜂蜜日光、微抬哑光黑位与松弛橄榄绿', 'Lumix S9 Street Film',
     ('camera', '#1E2226', '#465864', '#D7FF3E', '#F4F6F0', 'LUMIX', 'S9', 'REALTIME'),
     dict(contrast=1.04, pivot=0.48, toe=0.026, shoulder=0.26, sat=0.92, vib=0.06, gain=(1.025, 1.005, 0.96), hi_desat=0.14,
          hsl=[(202, -12, -0.06, 0.02, 50), (40, -5, 0.16, 0.05, 46), (110, 8, -0.18, -0.04, 50)],
          sh_tint=(0.004, 0.008, -0.004), hi_tint=(0.026, 0.018, -0.014), white_cap=0.985)),

    ('机型色彩', '适马 粉蓝', 'Sigma fp 标志性 Powder Blue：极简建筑与晴空必备的清冷粉蓝与通透洁白', 'Sigma fp Powder Blue',
     ('camera', '#283642', '#82A8BE', '#E8EEF2', '#1C2630', 'SIGMA', 'FP', 'POWDER'),
     dict(contrast=1.04, pivot=0.47, toe=0.018, shoulder=0.24, gamma=0.96, sat=0.88, hi_desat=0.18,
          hsl=[(200, -12, 0.14, 0.06, 52), (165, 10, 0.06, 0.04, 48), (42, -6, -0.10, 0.04, 46), (112, 16, -0.22, 0.02, 50)],
          sh_tint=(-0.012, 0.010, 0.024), hi_tint=(0.004, 0.008, 0.014))),

    # ==== 9. 电影色调 (11) ====
    ('电影色调', '柯达 2383 暖', '好莱坞经典胶片印片色 D55：温暖奶油肤色、深青阴影与丝滑电影高光滚降', 'Kodak 2383 D55',
     ('cinema', '#1C2930', '#C98A3C', '#D63E2A', '#FFF6E6', 'KODAK', '2383', 'PRINT D55'),
     dict(contrast=1.18, pivot=0.45, toe=0.008, shoulder=0.26, sat=1.04, hi_desat=0.14,
          hsl=[(198, -8, 0.14, -0.08, 50), (28, -3, 0.10, 0.04, 44), (108, 14, -0.18, -0.10, 50), (0, 3, 0.10, -0.04, 44)],
          sh_tint=(-0.018, 0.008, 0.018), hi_tint=(0.028, 0.016, -0.016))),

    ('电影色调', '柯达 2383 冷', '好莱坞院线印片色 D65：干净中性白平衡、青蓝暗部与通透肤色，百搭电影底色', 'Kodak 2383 D65',
     ('cinema', '#14232E', '#2D728F', '#E2A44D', '#F3F7FA', 'KODAK', '2383', 'PRINT D65'),
     dict(contrast=1.18, pivot=0.45, toe=0.008, shoulder=0.26, sat=1.02, hi_desat=0.16,
          hsl=[(204, -6, 0.16, -0.08, 50), (26, -2, 0.06, 0.04, 44), (110, 16, -0.20, -0.10, 50)],
          sh_tint=(-0.020, 0.006, 0.022), hi_tint=(0.012, 0.010, -0.004))),

    ('电影色调', '柯达 5219 电影', '好莱坞主力胶片底片 Vision3 500T：极宽容丝滑高光滚降、柔和冷钨暗部与电影人像肤质', 'Kodak Vision3 500T 5219',
     ('vision3', '#1E1D1B', '#E2A822', '#C62822', '#1B1814', 'VISION3', '5219', '500T'),
     dict(contrast=1.04, pivot=0.46, toe=0.018, shoulder=0.32, sat=0.96, vib=0.06, hi_desat=0.18,
          hsl=[(202, -8, 0.12, -0.06, 52), (24, -2, 0.04, 0.05, 46), (116, 12, -0.18, -0.06, 52), (4, -3, 0.12, -0.02, 44)],
          sh_tint=(-0.014, 0.006, 0.018), hi_tint=(0.018, 0.012, -0.008), white_cap=0.988)),

    ('电影色调', '富士 3513 印片', 'GitHub 高星电影印片色（Fuji 3513DI）：冷翠青绿阴影、通透洁白高光与润泽红调', 'Fujifilm 3513DI Print',
     ('fuji_cinema', '#122624', '#226C5C', '#D84048', '#F2FAF6', 'FUJI', '3513', '3513DI'),
     dict(contrast=1.18, pivot=0.45, toe=0.010, shoulder=0.26, sat=1.02, hi_desat=0.14,
          hsl=[(154, 8, 0.14, -0.08, 52), (206, -12, 0.08, -0.08, 50), (356, 4, 0.18, -0.02, 46), (26, -3, 0.02, 0.04, 44)],
          sh_tint=(-0.018, 0.014, 0.012), hi_tint=(0.014, 0.008, -0.004))),

    ('电影色调', 'ARRI 自然影调', '电影机 Reveal 影调：厚实宽容度、中性微暖胶片底色与电影级高光过渡', 'ARRI Alexa Reveal',
     ('cinema', '#1D2228', '#4F6478', '#D4A874', '#F4F5F2', 'ARRI', 'LOG', 'REVEAL'),
     dict(contrast=1.00, pivot=0.46, toe=0.008, shoulder=0.34, gamma=1.03, sat=1.00, vib=0.06, hi_desat=0.20,
          hsl=[(24, -1, -0.02, 0.03, 46), (116, 6, -0.08, -0.06, 52), (212, -2, -0.08, -0.06, 48), (4, -3, 0.10, -0.04, 44)],
          sh_tint=(-0.002, 0.004, 0.002), hi_tint=(0.006, 0.006, 0.000))),

    ('电影色调', '幽灵 电影白', 'Reddit 电影机用户金标准（Phantom Neutral 风格）：极净自然还原、深邃翠绿与高级奶油高光', 'Phantom Neutral Cinema',
     ('cinema', '#16181C', '#38464A', '#DCE2E0', '#F8FAFA', 'PHANTOM', 'NEU', 'NEUTRAL'),
     dict(contrast=1.06, pivot=0.46, toe=0.008, shoulder=0.32, sat=0.98, vib=0.08, hi_desat=0.18,
          matrix=[[1.01, -0.01, 0.00], [-0.005, 1.015, -0.01], [-0.005, 0.00, 1.005]],
          hsl=[(134, 6, 0.10, -0.08, 52), (208, -4, 0.06, -0.06, 50), (24, -2, -0.02, 0.04, 44)],
          sh_tint=(-0.006, 0.004, 0.006), hi_tint=(0.008, 0.008, 0.002))),

    ('电影色调', '16mm 胶片感', 'CinePrint16 独立电影风格：暖橘红高光微晕、有机青褐暗部与 16mm 叙事质感', 'CinePrint 16mm',
     ('cinema', '#281E1A', '#B85432', '#E8B85C', '#FFF6E8', 'CINE', '16MM', 'CELLULOID'),
     dict(contrast=1.14, pivot=0.45, toe=0.022, shoulder=0.26, sat=0.98, gain=(1.02, 1.00, 0.96), hi_desat=0.12,
          hsl=[(14, -6, 0.18, 0.02, 46), (112, 14, -0.20, -0.08, 52), (200, -14, -0.06, -0.06, 50)],
          sh_tint=(-0.010, 0.008, 0.004), mid_tint=(0.010, 0.004, -0.008), hi_tint=(0.032, 0.014, -0.018), white_cap=0.98)),

    ('电影色调', '德州 巴黎', '文德斯与罗比·穆勒经典公路色：荧光翡翠绿调配炽热朱红与西部荒漠暖阳', 'Paris, Texas (Robby Muller)',
     ('cinema', '#122E26', '#2C8C64', '#E03C2C', '#FFF4E0', 'TEXAS', '1984', 'MULLER'),
     dict(contrast=1.16, pivot=0.45, toe=0.014, shoulder=0.24, sat=1.12, vib=0.10, hi_desat=0.12, skin_guard=False,
          hsl=[(148, 4, 0.24, 0.00, 52), (0, -6, 0.28, -0.02, 46), (40, -6, 0.20, 0.05, 46), (212, -16, -0.08, -0.08, 50)],
          sh_tint=(-0.014, 0.020, 0.008), hi_tint=(0.026, 0.018, -0.016))),

    ('电影色调', '花样年华', '王家卫/杜可风标志色调：浓烈绯红琥珀高光 + 潮湿翡翠绿暗部，港风叙事感', 'In the Mood for Love',
     ('cinema', '#123329', '#A82628', '#E6AD47', '#FFF4DC', 'WKW', '2000', 'HK CINEMA'),
     dict(contrast=1.20, pivot=0.45, toe=0.012, shoulder=0.24, sat=1.08, hi_desat=0.12, skin_guard=False,
          hsl=[(0, -4, 0.22, -0.04, 46), (38, -7, 0.16, 0.04, 46), (138, 10, 0.12, -0.08, 54), (212, -20, -0.14, -0.10, 50)],
          sh_tint=(-0.022, 0.022, 0.006), mid_tint=(0.012, 0.008, -0.016), hi_tint=(0.036, 0.014, -0.026))),

    ('电影色调', '堕落天使', '90 年代香港午夜荧光灯：冷翡翠青绿主调配迷幻品红霓虹，夜拍情绪氛围', 'Fallen Angels 1995',
     ('cinema', '#0B2B2B', '#1FA386', '#E04877', '#E8FFF6', 'WKW', '1995', 'NEON HK'),
     dict(contrast=1.22, pivot=0.44, toe=0.014, shoulder=0.22, sat=1.06, hi_desat=0.12, skin_guard=False,
          hsl=[(160, 8, 0.22, 0.02, 54), (210, -24, 0.08, -0.08, 50), (338, 6, 0.22, 0.02, 46), (48, 12, -0.10, 0.02, 44)],
          sh_tint=(-0.024, 0.024, 0.014), hi_tint=(0.008, 0.020, -0.010))),

    ('电影色调', '韦斯安德森', '布达佩斯童话配色：奶油黄高光、珊瑚粉红与薄荷青蓝，对称建筑与晴天极佳', 'Wes Anderson Pastel',
     ('cinema', '#D68989', '#F0D483', '#6AB5AE', '#2A2220', 'PASTEL', 'WES', 'STORYBOOK'),
     dict(contrast=1.04, pivot=0.48, toe=0.024, shoulder=0.24, sat=1.08, gain=(1.025, 1.01, 0.965), hi_desat=0.12,
          hsl=[(188, -12, 0.14, 0.06, 50), (355, 6, 0.14, 0.06, 46), (46, -4, 0.18, 0.06, 46), (112, 12, -0.16, 0.02, 48)],
          sh_tint=(-0.008, 0.012, 0.012), hi_tint=(0.032, 0.022, -0.016), white_cap=0.985)),

    # ==== 10. 摄影大师 (8: 全球摄影史经典色彩与光影风格) ====
    ('摄影大师', '莱特 纽约', '50 年代彩色街头先驱索尔·莱特：雾气雨窗深青暗调，点缀油画绯红与赭黄', 'Saul Leiter NYC',
     ('leiter', '#1A2D33', '#9E2A26', '#E4A832', '#F7F1E2', 'LEITER', 'NYC', '50S COLOR'),
     dict(contrast=1.10, pivot=0.47, toe=0.026, shoulder=0.24, sat=0.88, hi_desat=0.14,
          hsl=[(0, -4, 0.30, -0.04, 44), (42, -5, 0.24, 0.02, 44), (195, -10, -0.14, -0.10, 50), (112, 12, -0.26, -0.10, 50)],
          sh_tint=(-0.016, 0.010, 0.014), mid_tint=(0.006, 0.002, -0.008), hi_tint=(0.024, 0.016, -0.014), white_cap=0.975)),

    ('摄影大师', '艾格尔斯顿', '彩色摄影染印法美学：浓烈饱满的朱红、松石蓝与芥末黄，日常景物瞬间出彩', 'William Eggleston Dye',
     ('master', '#261D18', '#C82824', '#26949C', '#FFF6E8', 'EGGLEST', 'DYE', 'MEMPHIS'),
     dict(contrast=1.16, pivot=0.45, toe=0.006, shoulder=0.20, sat=1.16, vib=0.16, hi_desat=0.10,
          hsl=[(0, -4, 0.28, -0.04, 46), (186, -8, 0.22, -0.02, 50), (48, -6, 0.20, 0.02, 46), (115, 8, -0.10, -0.08, 48)],
          sh_tint=(-0.006, 0.004, 0.008), hi_tint=(0.022, 0.014, -0.014))),

    ('摄影大师', '斯蒂芬 肖尔', '新地形学大画幅公路色：克制日晒粉彩、沙褐大地、灰蓝晴空与平静客观叙事', 'Stephen Shore Uncommon',
     ('master', '#58788C', '#D8C4A0', '#96765C', '#242220', 'SHORE', '8X10', 'HIGHWAY'),
     dict(contrast=0.98, pivot=0.48, toe=0.022, shoulder=0.26, sat=0.86, hi_desat=0.16,
          hsl=[(206, -8, -0.12, 0.06, 50), (112, 10, -0.24, 0.02, 52), (34, -3, 0.06, 0.04, 46), (0, 4, -0.10, 0.02, 44)],
          sh_tint=(-0.004, 0.006, 0.010), hi_tint=(0.018, 0.014, -0.006), white_cap=0.985)),

    ('摄影大师', '恩斯特 哈斯', '油画般流动的柯达克罗姆色彩：深沉红黄蓝三原色与温润柔光，富有诗意张力', 'Ernst Haas Kodachrome',
     ('master', '#1E2434', '#C44224', '#F0B628', '#FFF4DC', 'HAAS', 'KR', 'PAINTERLY'),
     dict(contrast=1.14, pivot=0.45, toe=0.010, shoulder=0.24, sat=1.14, vib=0.14, hi_desat=0.12,
          hsl=[(8, -5, 0.24, -0.04, 46), (48, -6, 0.20, 0.04, 46), (220, -6, 0.18, -0.10, 50), (120, 6, -0.14, -0.06, 50)],
          sh_tint=(-0.010, 0.000, 0.014), hi_tint=(0.028, 0.016, -0.018))),

    ('摄影大师', '托德 希多', '孤独暮色与雨夜车窗诗学：忧郁深钴蓝暮色冷调，衬托室内暖钨丝孤灯微光', 'Todd Hido Twilight',
     ('master', '#101C2C', '#244A6E', '#E88A34', '#F2F4F8', 'HIDO', 'DUSK', 'TWILIGHT'),
     dict(contrast=1.18, pivot=0.44, toe=0.018, shoulder=0.22, sat=0.96, hi_desat=0.14, skin_guard=False,
          hsl=[(216, -6, 0.22, -0.12, 54), (186, -12, 0.14, -0.08, 48), (34, -8, 0.24, 0.06, 46), (112, 18, -0.30, -0.12, 50)],
          sh_tint=(-0.022, 0.006, 0.028), hi_tint=(0.032, 0.012, -0.018))),

    ('摄影大师', '格雷格 霓虹', '80–90 年代亚洲不夜城纪实：潮湿街头青绿钠灯底色 + 鲜活洋红招牌霓虹', 'Greg Girard Asia Night',
     ('master', '#102424', '#1E7A74', '#E63868', '#F2FAF8', 'GIRARD', 'ASIA', 'NEON 80S'),
     dict(contrast=1.18, pivot=0.44, toe=0.016, shoulder=0.22, sat=1.08, hi_desat=0.12, skin_guard=False,
          hsl=[(165, 10, 0.22, -0.02, 52), (336, 4, 0.26, 0.04, 46), (40, -6, 0.20, 0.04, 46), (222, -16, 0.10, -0.10, 48)],
          sh_tint=(-0.020, 0.020, 0.018), hi_tint=(0.020, 0.010, -0.008))),

    ('摄影大师', '何藩 夕照', '香港光影夕照美学：琥珀暖金斜阳光束 + 雕刻般深沉冷褐暗影，逆光街拍利器', 'Fan Ho Golden Shadow',
     ('master', '#1A1410', '#8C5E28', '#F4C86A', '#FFF4DC', 'FAN HO', 'GOLD', 'CHIAROSCURO'),
     dict(contrast=1.28, pivot=0.46, toe=-0.018, shoulder=0.22, sat=0.72, gain=(1.03, 1.00, 0.92), hi_desat=0.10,
          hsl=[(40, -6, 0.26, 0.06, 50), (208, -14, -0.32, -0.14, 52), (115, -10, -0.34, -0.12, 50)],
          sh_tint=(-0.004, -0.004, -0.008), hi_tint=(0.036, 0.022, -0.026))),

    ('摄影大师', '亚历克斯 韦伯', '玛格南热带光影层次：深邃利落阴影里迸发的炙热珊瑚红、钴蓝与正午暖金阳光', 'Alex Webb Tropical Light',
     ('master', '#181A24', '#D45628', '#1C8EA8', '#FFF8EC', 'WEBB', 'SUN', 'TROPICS'),
     dict(contrast=1.24, pivot=0.44, toe=-0.016, shoulder=0.18, sat=1.18, vib=0.16, gain=(1.02, 1.00, 0.955), hi_desat=0.10,
          hsl=[(18, -5, 0.24, 0.04, 46), (194, -8, 0.22, -0.06, 50), (48, -6, 0.22, 0.04, 46), (122, 6, -0.08, -0.10, 50)],
          sh_tint=(-0.014, 0.002, 0.018), hi_tint=(0.030, 0.016, -0.016))),

    # ==== 11. 日系清透 (7) ====
    ('日系清透', '滨田英明 蓝', '日系清透空气感：轻抬暗部、清透青蓝高光与柔和通透肤色，日常治愈', 'Hideaki Hamada Airy',
     ('jp', '#89B7CC', '#E8F0F2', '#E8C5A0', '#1E313E', 'AIRY', 'BLUE', 'HAMADA'),
     dict(contrast=0.92, pivot=0.50, toe=0.030, shoulder=0.26, gamma=0.92, sat=0.90, hi_desat=0.14,
          hsl=[(200, -8, 0.10, 0.08, 52), (114, 14, -0.16, 0.04, 50), (24, 0, -0.06, 0.06, 44)],
          sh_tint=(-0.008, 0.010, 0.020), hi_tint=(0.006, 0.010, 0.012), white_cap=0.99)),

    ('日系清透', '川内伦子 微光', '微过曝温柔粉彩光晕：极低反差、透明暖青微光，像夏日午后柔光', 'Rinko Kawauchi Shimmer',
     ('jp', '#D6DCE0', '#F5E6D3', '#9EC4C5', '#2E3438', 'SHIMMER', 'LIGHT', 'KAWAUCHI'),
     dict(contrast=0.88, pivot=0.52, toe=0.040, shoulder=0.28, gamma=0.89, sat=0.82, hi_desat=0.20,
          hsl=[(192, -8, -0.06, 0.08, 52), (42, -4, 0.06, 0.06, 46), (115, 12, -0.20, 0.06, 52)],
          sh_tint=(0.002, 0.012, 0.016), hi_tint=(0.020, 0.016, 0.006), white_cap=0.988)),

    ('日系清透', '樱花 柔粉', '柔和粉彩人像与花季色调：白皙透粉肤色、微暖柔光与清新薄荷绿', 'Sakura Soft Pastel',
     ('jp', '#D9889B', '#F4C6CF', '#6AB2A4', '#382228', 'SAKURA', 'PINK', 'SOFT PRT'),
     dict(contrast=0.93, pivot=0.50, toe=0.026, shoulder=0.28, gamma=0.93, sat=0.94, vib=0.06, hi_desat=0.16,
          hsl=[(350, 4, 0.14, 0.06, 46), (22, -5, -0.06, 0.07, 44), (138, 12, -0.14, 0.04, 50), (204, -8, -0.04, 0.06, 48)],
          sh_tint=(0.006, 0.002, 0.012), hi_tint=(0.024, 0.012, 0.014), white_cap=0.99)),

    ('日系清透', '镰仓 夏日', '湘南海岸晴空蓝与清脆电车绿，清爽明快的海边日系直出', 'Kamakura Summer',
     ('jp', '#1C77B8', '#52B788', '#F6D365', '#FFFFFF', 'SUMMER', 'SEA', 'KAMAKURA'),
     dict(contrast=1.08, pivot=0.47, toe=0.012, shoulder=0.20, gamma=0.96, sat=1.08, vib=0.12, hi_desat=0.12,
          hsl=[(205, -6, 0.22, 0.02, 48), (138, 10, 0.14, 0.02, 48), (32, -2, 0.04, 0.05, 44)],
          sh_tint=(-0.010, 0.008, 0.018), hi_tint=(0.016, 0.012, -0.004))),

    ('日系清透', '东京 胶片夜', '青蓝冷夜暗部配橘暖街灯与自动贩卖机微光，城市夜游胶片感', 'Tokyo Film Night',
     ('jp', '#112233', '#2E6F88', '#F28F3B', '#F4EFE6', 'TOKYO', 'NIGHT', '800T'),
     dict(contrast=1.16, pivot=0.44, toe=0.016, shoulder=0.24, sat=1.06, hi_desat=0.12,
          hsl=[(196, -8, 0.18, -0.04, 50), (34, -6, 0.20, 0.06, 46), (0, -4, 0.14, 0.02, 44)],
          sh_tint=(-0.020, 0.010, 0.026), hi_tint=(0.032, 0.014, -0.016))),

    ('日系清透', '奥山由之', '东京青春杂志胶片感：温柔微青阴影、轻褪色暖黄阳光与松弛抓拍肤色', 'Yoshiyuki Okuyama Soft',
     ('jp', '#5C8A82', '#EEDDC2', '#D97B66', '#242A28', 'OKUYAMA', 'SOFT', 'TOKYO'),
     dict(contrast=0.95, pivot=0.49, toe=0.028, shoulder=0.26, gamma=0.95, sat=0.92, hi_desat=0.16,
          hsl=[(162, -10, 0.08, 0.04, 52), (44, -6, 0.14, 0.05, 46), (12, -4, 0.10, 0.04, 44), (210, -10, -0.10, 0.04, 48)],
          sh_tint=(-0.010, 0.014, 0.012), hi_tint=(0.024, 0.018, -0.010), white_cap=0.985)),

    ('日系清透', '京都 抹茶雾', '阴雨竹林与古寺苔藓：温润深沉的抹茶翠绿、微雾灰白高光与沉静侘寂感', 'Kyoto Matcha Mist',
     ('jp', '#2C4634', '#729472', '#DCD6C4', '#F4F3EC', 'KYOTO', 'MIST', 'MATCHA'),
     dict(contrast=1.02, pivot=0.47, toe=0.024, shoulder=0.26, sat=0.84, hi_desat=0.16,
          hsl=[(128, -4, 0.16, -0.06, 54), (92, 12, 0.08, -0.04, 48), (206, -14, -0.18, 0.02, 50), (26, -2, -0.08, 0.03, 44)],
          sh_tint=(-0.008, 0.014, 0.004), hi_tint=(0.010, 0.014, 0.004), white_cap=0.98)),

    # ==== 12. 经典胶卷 (9) ====
    ('经典胶卷', '富士 400H', '绝版婚礼人像负片：标志性薄荷青绿阴影与牛奶般白皙透亮肤色', 'Fujifilm Pro 400H',
     ('pro400h', '#F3F2EC', '#1A8A68', '#9CA4A0', '#165E46', 'FUJICOLOR', '400H', 'PRO 400H'),
     dict(contrast=0.96, pivot=0.49, toe=0.024, shoulder=0.26, gamma=0.95, sat=0.92, hi_desat=0.14,
          hsl=[(148, 10, 0.06, 0.04, 50), (200, -8, -0.06, 0.04, 48), (22, 2, -0.06, 0.06, 44)],
          sh_tint=(-0.012, 0.016, 0.012), hi_tint=(0.014, 0.010, 0.002), white_cap=0.99)),

    ('经典胶卷', '富士 Natura', '夜拍高感胶卷 Natura 1600：室内暖光下温柔松弛，低反差奶油质感', 'Fujifilm Natura 1600',
     ('vintage', '#4A2B5E', '#D8B274', '#E8DEC6', '#FFF6EA', 'NATURA', '1600', 'SUPERIA'),
     dict(contrast=0.94, pivot=0.49, toe=0.032, shoulder=0.26, gamma=0.94, sat=0.94, gain=(1.02, 1.00, 0.965), hi_desat=0.14,
          hsl=[(36, -5, 0.10, 0.04, 46), (130, 12, -0.14, 0.02, 50), (218, -10, -0.10, 0.02, 48)],
          sh_tint=(0.008, 0.008, -0.006), hi_tint=(0.024, 0.014, -0.012), white_cap=0.98)),

    ('经典胶卷', '宝丽来 SX-70', '经典方形拍立得：褪色青绿暗部、暖奶油泛黄高光与柔和反差', 'Polaroid SX-70',
     ('polaroid', '#F4F1E8', '#1C1D1F', '#E04B3A', '#1E1D1B', 'POLAROID', 'SX70', 'INSTANT'),
     dict(contrast=0.95, pivot=0.49, toe=0.038, shoulder=0.26, sat=0.84, hi_desat=0.14,
          hsl=[(172, -8, -0.10, 0.02, 52), (42, -7, 0.12, 0.04, 46), (0, 5, -0.06, 0.02, 44)],
          sh_tint=(-0.010, 0.016, 0.010), mid_tint=(0.012, 0.008, -0.012), hi_tint=(0.030, 0.020, -0.020), white_cap=0.97)),

    ('经典胶卷', '爱克发 一次性', '小红书热门一次性胶片机（AgfaPhoto LeBox）：清冷青蓝暗部与褪色复古城市街头韵味', 'AgfaPhoto LeBox 400',
     ('agfa', '#D62828', '#F4F2EC', '#2C82A0', '#1E1C1A', 'AGFA', 'BOX', 'LEBOX'),
     dict(contrast=1.02, pivot=0.48, toe=0.034, shoulder=0.24, sat=0.86, hi_desat=0.16,
          hsl=[(196, -8, 0.12, 0.02, 52), (120, 16, -0.20, -0.02, 50), (0, -4, 0.14, 0.00, 44), (44, -6, 0.08, 0.02, 44)],
          sh_tint=(-0.014, 0.014, 0.024), hi_tint=(-0.004, 0.010, 0.016), white_cap=0.978)),

    ('经典胶卷', '伊尔福 HP5', '全球街头纪实黑白标杆（Ilford HP5 Plus 400）：丰富银盐中间调、宽容暗部与自然纪实反差', 'Ilford HP5 Plus 400',
     ('ilford', '#18191B', '#F0F0EC', '#84888E', '#141517', 'ILFORD', 'HP5+', 'ISO 400'),
     dict(bw=(0.28, 0.56, 0.16), bw_contrast=1.18, bw_pivot=0.47, bw_toe=0.014, bw_shoulder=0.24)),

    ('经典胶卷', 'Lomo 紫调', '创意移色胶片：翠绿树叶变为薰衣草紫红，同时保护肤色过渡顺滑', 'LomoChrome Purple',
     ('vintage', '#5B2C6F', '#B366CC', '#F4D03F', '#FFF8FF', 'LOMO', 'PRP', 'CHROME 400'),
     dict(contrast=1.10, pivot=0.46, toe=0.014, shoulder=0.22, sat=1.06, hi_desat=0.16,
          hsl=[(122, 145, 0.14, -0.06, 62), (76, 110, 0.08, -0.04, 50), (205, -14, 0.06, -0.04, 48), (24, -2, -0.06, 0.04, 44)],
          sh_tint=(0.010, -0.008, 0.016), hi_tint=(0.012, 0.006, -0.008))),

    ('经典胶卷', '哈曼 凤凰 200', '伊尔福母厂自研彩负：野性高反差、炽烈赤红与极具辨识度的冷青阴影', 'Harman Phoenix 200',
     ('phoenix', '#18181A', '#D6321C', '#18888E', '#FFF4E8', 'HARMAN', 'PHX', '200'),
     dict(contrast=1.26, pivot=0.45, toe=-0.014, shoulder=0.18, sat=1.16, hi_desat=0.12, skin_guard=False,
          hsl=[(6, -7, 0.26, -0.04, 46), (38, -8, 0.20, 0.02, 46), (178, 10, 0.18, -0.06, 52), (112, 16, -0.24, -0.10, 50)],
          sh_tint=(-0.022, 0.016, 0.018), hi_tint=(0.030, 0.008, -0.022))),

    ('经典胶卷', 'Lomo 都市灰绿', '赛博废土街头负片：低饱和冷橄榄灰绿主调、苍白电影肤色与暖琥珀街灯', 'LomoChrome Metropolis',
     ('metropolis', '#222620', '#5C694D', '#D99B38', '#F2F0E4', 'LOMO', 'METRO', '100-400'),
     dict(contrast=1.20, pivot=0.45, toe=0.012, shoulder=0.20, sat=0.66, hi_desat=0.14, skin_guard=False,
          hsl=[(86, -10, 0.20, -0.04, 50), (38, -7, 0.22, 0.04, 46), (210, -20, -0.24, -0.10, 50), (22, 5, -0.20, 0.02, 44)],
          sh_tint=(-0.012, 0.014, -0.008), hi_tint=(0.020, 0.016, -0.012))),

    ('经典胶卷', '意大利 P30', '费里尼与帕索里尼 60 年代黑白电影卷：丝绒漆黑暗部与清脆银白层次', 'FILM Ferrania P30',
     ('ferrania', '#121316', '#C8CACD', '#CC2428', '#FFFFFF', 'FERRANIA', 'P30', 'ALPHA 80'),
     dict(bw=(0.24, 0.52, 0.24), bw_contrast=1.38, bw_pivot=0.45, bw_toe=-0.026, bw_shoulder=0.18)),

    # ==== 13. 国民胶卷 (8: Gate 1.2 新增，街边冲印店里的那些名字) ====
    ('国民胶卷', '柯达 CP200', '易拍 200（ColorPlus 200）：暖黄底色、略微褪色的低饱和与老照片味道，晴天街头最耐看', 'Kodak ColorPlus 200',
     ('kodak', '#F4BE1E', '#D8432B', '#F7F1E2', '#1B1814', 'KODAK', 'CP200', 'COLOR+'),
     dict(contrast=1.04, pivot=0.47, toe=0.030, shoulder=0.24, sat=0.96, vib=0.06, gain=(1.034, 0.998, 0.944), hi_desat=0.12,
          hsl=[(48, -6, 0.14, 0.03, 48), (8, -3, 0.18, 0.00, 44), (118, -4, -0.16, -0.05, 52), (208, -14, -0.06, 0.00, 50)],
          sh_tint=(0.006, 0.000, 0.000), hi_tint=(0.030, 0.014, -0.018), white_cap=0.98)),

    ('国民胶卷', '富士 C200', '富士入门卷：偏青的绿、清淡的天空和微绿的暗部，阴天也干净', 'Fujicolor C200',
     ('fuji', '#12824A', '#2F9E5C', '#E4E8E2', '#1B1814', 'FUJI', 'C200', 'COLOR'),
     dict(contrast=1.02, pivot=0.48, toe=0.022, shoulder=0.24, sat=0.92, vib=0.06, gain=(0.985, 1.010, 1.000), hi_desat=0.14,
          hsl=[(128, 14, 0.12, -0.02, 54), (355, 6, 0.08, 0.02, 44), (204, -8, 0.08, 0.03, 50), (26, 2, -0.08, 0.04, 44)],
          sh_tint=(-0.012, 0.016, 0.006), hi_tint=(0.010, 0.012, -0.002), white_cap=0.985)),

    ('国民胶卷', '柯达 Pro 100', '东南亚与南美街头的常备卷（Pro Image 100）：鲜亮的红、温暖的肤色、扎实的蓝天', 'Kodak Pro Image 100',
     ('kodak', '#F4BE1E', '#1E1E20', '#C62820', '#1B1814', 'KODAK', 'PRO100', 'IMAGE'),
     dict(contrast=1.13, pivot=0.46, toe=0.008, shoulder=0.24, sat=1.08, vib=0.08, gain=(1.022, 1.000, 0.972), hi_desat=0.12,
          hsl=[(4, -5, 0.22, 0.00, 44), (26, -5, 0.10, 0.06, 44), (214, -2, 0.12, -0.10, 50), (116, -4, -0.06, -0.06, 50)],
          sh_tint=(0.000, 0.000, 0.006), hi_tint=(0.022, 0.012, -0.010))),

    ('国民胶卷', '富士 Premium400', '只在日本卖的 Superia Premium 400：水润的绿、蜜桃肤色和轻快的中间调', 'Fujicolor Superia Premium 400',
     ('fuji', '#0F6B3E', '#C9A24A', '#EADFB8', '#1B1814', 'FUJI', 'P400', 'PREMIUM'),
     dict(contrast=1.00, pivot=0.48, toe=0.018, shoulder=0.28, gamma=0.95, sat=1.00, vib=0.06, hi_desat=0.14,
          hsl=[(125, 18, 0.18, 0.03, 54), (22, -7, 0.08, 0.06, 46), (204, -6, 0.06, 0.05, 50), (350, 4, 0.08, 0.02, 44)],
          sh_tint=(-0.010, 0.012, 0.010), hi_tint=(0.016, 0.010, 0.002), white_cap=0.99)),

    ('国民胶卷', '乐凯 C200', '国产彩色负片：微黄绿的底子、收着的红和淡淡的天空，九十年代家庭相册的颜色', 'Lucky C200',
     ('ilford', '#C8202A', '#F4EFE4', '#E8B23A', '#1C1A18', 'LUCKY', 'C200', 'COLOR'),
     dict(contrast=1.06, pivot=0.47, toe=0.034, shoulder=0.22, sat=0.82, gain=(1.008, 1.016, 0.950), hi_desat=0.12,
          hsl=[(6, 7, -0.04, 0.00, 46), (112, -12, -0.04, -0.03, 52), (200, -14, -0.22, 0.04, 50), (30, 3, -0.04, 0.03, 44)],
          sh_tint=(-0.002, 0.010, -0.006), hi_tint=(0.018, 0.022, -0.018), white_cap=0.97)),

    ('国民胶卷', '柯尼卡 Centuria', '已经停产的日本卷：粉一点的红、偏蓝的影子和清凉的绿，晚春的味道', 'Konica Centuria 100',
     ('santa', '#1F4FA0', '#F2F4F6', '#E23A6A', '#1C1A18', 'KONICA', 'CENT', 'COLOR'),
     dict(contrast=1.05, pivot=0.48, toe=0.016, shoulder=0.24, gamma=0.97, sat=1.00, vib=0.06, gain=(1.002, 0.990, 1.022), hi_desat=0.12,
          hsl=[(352, 9, 0.16, 0.03, 48), (212, 3, 0.18, 0.02, 50), (126, 20, -0.04, 0.00, 52), (28, -6, -0.06, 0.04, 44)],
          sh_tint=(-0.006, 0.002, 0.018), hi_tint=(0.012, 0.002, 0.010), white_cap=0.99)),

    ('国民胶卷', '爱克发 Ultra100', '色彩最浓的负片：厚重的红黄、深蓝的天，市集、海报和涂鸦专用', 'Agfa Ultra 100',
     ('agfa', '#D5281E', '#F5D21E', '#1D4E9E', '#1C1A18', 'AGFA', 'U100', 'ULTRA'),
     dict(contrast=1.20, pivot=0.45, toe=-0.006, shoulder=0.20, sat=1.28, vib=0.14, hi_desat=0.10,
          hsl=[(2, -6, 0.20, -0.04, 46), (50, -4, 0.20, 0.03, 46), (122, 4, 0.10, -0.06, 50), (222, 4, 0.20, -0.10, 50)],
          hi_tint=(0.014, 0.008, -0.006))),

    ('国民胶卷', 'Lomo 800', '高感彩负：暖亮部、青绿暗部，傍晚和室内的派对感', 'Lomography Color Negative 800',
     ('phoenix', '#2A1C50', '#E2447A', '#1C7C86', '#FFF8EC', 'LOMO', '800', 'COLOR'),
     dict(contrast=1.15, pivot=0.46, toe=0.024, shoulder=0.22, sat=1.12, vib=0.06, gain=(1.022, 1.000, 0.968), hi_desat=0.10,
          hsl=[(0, 3, 0.16, 0.02, 46), (40, -8, 0.12, 0.04, 46), (130, 20, 0.06, -0.08, 54), (212, -14, 0.06, -0.06, 50)],
          sh_tint=(-0.014, 0.014, 0.020), hi_tint=(0.036, 0.014, -0.022), white_cap=0.985)),

    # ==== 14. 传奇胶卷 (8: Gate 1.2 新增，停产或少见的名卷) ====
    ('传奇胶卷', '富士 Fortia SP', '只在樱花季限量的反转片：比 Velvia 更艳，花的粉、叶的绿、天的蓝一起拉满', 'Fujichrome Fortia SP',
     ('velvia', '#D8508C', '#2E8A50', '#E8D8E0', '#1E2220', 'FUJI', 'SP', 'FORTIA'),
     dict(contrast=1.24, pivot=0.45, toe=-0.010, shoulder=0.20, sat=1.30, vib=0.20, hi_desat=0.10,
          hsl=[(335, 8, 0.32, 0.03, 50), (130, 6, 0.18, -0.06, 52), (224, 4, 0.24, -0.12, 50), (26, -3, 0.00, 0.04, 44)],
          sh_tint=(-0.004, -0.002, 0.016), hi_tint=(0.014, 0.000, 0.012))),

    ('传奇胶卷', '柯达 E100VS', '杂志摄影师的浓彩反转片：炽热的红橙、沉下去的蓝天与干净的白', 'Kodak Ektachrome E100VS',
     ('kodachrome', '#F2B81E', '#2458A8', '#C42420', '#FFF8E8', 'KODAK', 'E100VS', 'CHROME'),
     dict(contrast=1.21, pivot=0.45, toe=-0.006, shoulder=0.22, sat=1.18, vib=0.14, gain=(1.024, 1.000, 0.988), hi_desat=0.12,
          hsl=[(10, -4, 0.24, 0.02, 48), (44, -6, 0.16, 0.03, 46), (218, 2, 0.20, -0.14, 52), (118, -2, 0.00, -0.08, 50)],
          sh_tint=(-0.002, -0.002, 0.012), hi_tint=(0.016, 0.006, 0.000))),

    ('传奇胶卷', '富士 160NS', '影楼和婚礼的老伙计（Pro 160NS）：低反差、不抢戏的颜色，白纱有层次', 'Fujicolor Pro 160NS',
     ('fuji', '#12824A', '#8FB7C8', '#E8ECEE', '#1B1814', 'FUJI', '160NS', 'PRO'),
     dict(contrast=0.91, pivot=0.49, toe=0.024, shoulder=0.32, gamma=0.95, sat=0.84, hi_desat=0.18,
          hsl=[(24, -2, -0.06, 0.06, 46), (122, 12, -0.14, 0.02, 52), (206, -4, -0.10, 0.05, 50)],
          sh_tint=(-0.004, 0.004, 0.008), hi_tint=(0.006, 0.006, 0.004), white_cap=0.992)),

    ('传奇胶卷', '富士 Instax', '拍立得相纸：发白的高光、抬起的蓝黑、淡淡的肤色，随手一张都像派对照片', 'Fujifilm Instax',
     ('polaroid', '#EFF1F2', '#1E6CA8', '#F2A7BC', '#20262C', 'FUJI', 'INSTAX', 'MINI'),
     dict(contrast=1.12, pivot=0.48, toe=0.046, shoulder=0.18, gamma=0.94, sat=0.94, gain=(0.985, 1.000, 1.028), hi_desat=0.22,
          hsl=[(200, -14, 0.18, 0.04, 52), (26, 0, -0.16, 0.08, 46), (356, 4, 0.12, 0.02, 44), (124, 14, -0.12, 0.00, 52)],
          sh_tint=(0.004, 0.004, 0.026), hi_tint=(0.002, 0.012, 0.014), white_cap=0.965)),

    ('传奇胶卷', '柯达 Plus-X 125', '好莱坞人像用的黑白：灰阶又长又顺，脸上的光很柔', 'Kodak Plus-X 125',
     ('kodak', '#F4BE1E', '#3A3D42', '#EDEBE2', '#1B1814', 'KODAK', 'PX125', 'PLUS-X'),
     dict(bw=(0.36, 0.52, 0.12), bw_contrast=1.04, bw_pivot=0.48, bw_toe=0.010, bw_shoulder=0.32)),

    ('传奇胶卷', '乐凯 SHD 100', '国产黑白老卷：不黑的黑、微暖的灰，像压在玻璃板下的照片', 'Lucky SHD 100',
     ('ilford', '#1D1E20', '#E9E7E0', '#C8202A', '#1C1A18', 'LUCKY', 'SHD', '100'),
     dict(bw=(0.30, 0.50, 0.20), bw_contrast=0.96, bw_pivot=0.48, bw_toe=0.040, bw_shoulder=0.18,
          mid_tint=(0.008, 0.003, -0.006), hi_tint=(0.010, 0.005, -0.006), white_cap=0.975)),

    ('传奇胶卷', '伊尔福 Delta3200', '夜里的黑白：推高的反差、发灰的暗部，配上相机的颗粒更像', 'Ilford Delta 3200',
     ('ilford', '#141516', '#F0F0EC', '#5A9E3C', '#1C1A18', 'ILFORD', '3200', 'DELTA'),
     dict(bw=(0.44, 0.38, 0.18), bw_contrast=1.36, bw_pivot=0.43, bw_toe=0.030, bw_shoulder=0.16)),

    ('传奇胶卷', '罗莱 IR 400', '红外黑白的味道：发亮的树叶、近乎全黑的天，拍晴天的树和云', 'Rollei Infrared 400',
     ('orwo', '#20242A', '#8C1E2A', '#E8E4DA', '#FFF8EC', 'ROLLEI', 'IR400', 'INFRA'),
     dict(bw=(0.62, 0.78, -0.40), bw_contrast=1.20, bw_pivot=0.44, bw_toe=0.000, bw_shoulder=0.24)),
]


def _hex(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _narrow(font, text, room, px=13):
    """The same font, as small as it takes for text to fit."""
    path = getattr(font, 'path', None)
    while path and px > 9 and ImageFont.truetype(path, px).getlength(text) > room:
        px -= 1
    return ImageFont.truetype(path, px) if path else font


def draw_retro_box_art(box_style, bands_rgb):
    """A 96x128 picture of a 35 mm film box. The two records of it (lut_box.SMALL and BIG) are made by its callers."""
    kind, bg_h, band_h, acc_h, txt_h, top_txt, big_txt, sub_txt = box_style
    bg, band, acc, txt = _hex(bg_h), _hex(band_h), _hex(acc_h), _hex(txt_h)
    W, H = 96, 128
    im = Image.new('RGB', (W, H), bg)
    d = ImageDraw.Draw(im)

    if kind == 'velvia':
        # Authentic Fujichrome Velvia 50 / Provia 100F slide box: Fuji emerald green header + red 36 corner + cobalt diagonal + crisp white & gold-tan ISO label card!
        d.rectangle([0, 0, W, 30], fill=bg)
        d.rectangle([68, 4, 91, 16], fill=(208, 36, 36))
        d.polygon([(0, 30), (W, 20), (W, 92), (0, 102)], fill=band)
        d.rectangle([0, 92, W, H], fill=(26, 30, 36))
        # Iconic white ribbed label card + right gold/silver ISO panel
        d.polygon([(4, 46), (66, 40), (66, 76), (4, 82)], fill=(246, 245, 240))
        d.polygon([(66, 40), (W - 4, 37), (W - 4, 73), (66, 76)], fill=acc)
    elif kind == 'fuji':
        d.rectangle([0, 0, W, 34], fill=bg)
        d.polygon([(0, 34), (W, 24), (W, 88), (0, 98)], fill=band)
        d.polygon([(0, 50), (W, 42), (W, 74), (0, 82)], fill=(242, 239, 230))
        d.rectangle([0, 98, W, H], fill=acc)
        d.rectangle([66, 4, 92, 18], fill=(208, 38, 38))
    elif kind == 'moriyama':
        d.rectangle([0, 0, W, H], fill=bg)
        d.polygon([(0, 22), (W, 8), (W, 82), (0, 96)], fill=band)
        d.rectangle([0, 96, W, 104], fill=acc)
        for k in range(0, W, 12):
            d.line([(k, 106), (k + 8, H)], fill=acc, width=2)
    elif kind == 'gr':
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 24, W, 86], fill=band)
        d.rectangle([0, 86, W, 94], fill=acc)
        d.ellipse([68, 6, 86, 20], outline=acc, width=2)
    elif kind == 'leica':
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([6, 6, W - 7, H - 7], outline=acc, width=2)
        d.rectangle([6, 36, W - 7, 92], fill=band)
        d.ellipse([70, 12, 84, 26], fill=(214, 34, 34))
    elif kind == 'cinema':
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([14, 26, W - 14, 86], fill=band)
        d.rectangle([14, 86, W - 14, 92], fill=acc)
        for y in range(6, H - 6, 14):
            d.rectangle([3, y, 9, y + 7], fill=(235, 232, 222))
            d.rectangle([W - 10, y, W - 4, y + 7], fill=(235, 232, 222))
    elif kind == 'jp':
        d.rectangle([0, 0, W, 76], fill=bg)
        d.rectangle([0, 76, W, H], fill=(244, 241, 234))
        d.rectangle([10, 16, W - 10, 68], fill=band)
        d.rectangle([10, 68, W - 10, 76], fill=acc)
    elif kind == 'polaroid':
        d.rectangle([0, 0, W, 68], fill=bg)
        rainbow = [(216, 44, 40), (236, 120, 34), (242, 192, 36), (38, 154, 76), (30, 120, 196)]
        for idx, rc in enumerate(rainbow):
            d.rectangle([0, 68 + idx * 5, W, 73 + idx * 5], fill=rc)
        d.rectangle([0, 93, W, H], fill=band)
    elif kind == 'pro400h':
        d.rectangle([0, 0, W, 42], fill=bg)
        d.rectangle([0, 42, W, 48], fill=acc)
        d.rectangle([0, 48, W, H], fill=band)
    elif kind == 'hasselblad':
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([6, 6, W - 7, H - 7], outline=(138, 144, 150), width=2)
        d.rectangle([6, 36, W - 7, 92], fill=band)
        d.ellipse([70, 12, 84, 26], fill=acc)
    elif kind == 'camera':
        # Modern precision camera brand profile card: matte anodized chassis + bold brand bar + accent lens ring
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 28, W, 88], fill=band)
        d.rectangle([0, 88, W, 96], fill=acc)
        d.rectangle([66, 8, 88, 18], fill=acc)
    elif kind == 'master':
        # Museum monograph print sleeve: editorial matted border + bold mid color plate + archive stripe
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([8, 24, W - 8, 88], fill=band)
        d.rectangle([8, 88, W - 8, 96], fill=acc)
        d.rectangle([8, 24, W - 8, 88], outline=(240, 236, 226), width=1)
    elif kind == 'santa':
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 26, W, 92], fill=band)
        d.rectangle([0, 92, W, 100], fill=acc)
        d.rectangle([68, 6, 88, 18], fill=acc)
    elif kind == 'phoenix':
        d.rectangle([0, 0, W, H], fill=bg)
        d.polygon([(0, 32), (W, 20), (W, 84), (0, 96)], fill=band)
        d.rectangle([0, 96, W, H], fill=acc)
        d.line([(8, 28), (W - 8, 18)], fill=(250, 196, 56), width=3)
    elif kind == 'metropolis':
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 26, W, 86], fill=band)
        d.rectangle([0, 86, W, 96], fill=acc)
    elif kind == 'orwo':
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 26, W, 84], fill=band)
        d.rectangle([0, 84, W, 92], fill=acc)
        d.rectangle([0, 92, W, 97], fill=(242, 236, 218))
    elif kind == 'ferrania':
        d.rectangle([0, 0, W, H], fill=bg)
        d.polygon([(0, 82), (W, 60), (W, H), (0, H)], fill=band)
        d.rectangle([68, 8, 88, 20], fill=acc)
    elif kind == 'lumix_lab':
        # Signature LUMIX Lab creator card: dark studio header, angled color banner, bright creator accent bar & badge dot
        d.rectangle([0, 0, W, H], fill=bg)
        d.polygon([(0, 26), (W, 18), (W, 84), (0, 92)], fill=band)
        d.polygon([(0, 88), (W, 80), (W, 92), (0, 100)], fill=acc)
        d.rectangle([68, 6, 90, 16], fill=acc)
        d.rectangle([5, 5, W - 6, H - 6], outline=(240, 244, 240), width=1)
    elif kind == 'cinestill':
        # Authentic CineStill 400D / 800T cinema box: diagonal bold band + red halation stripe + sprocket ticks
        d.rectangle([0, 0, W, H], fill=bg)
        d.polygon([(0, 22), (W, 34), (W, 92), (0, 80)], fill=band)
        d.polygon([(0, 80), (W, 92), (W, 102), (0, 90)], fill=acc)
        for y in range(8, H - 16, 16):
            d.rectangle([3, y, 8, y + 6], fill=(238, 236, 226))
            d.rectangle([W - 9, y, W - 4, y + 6], fill=(238, 236, 226))
    elif kind == 'kodachrome':
        # Vintage Kodak Kodachrome 64 box: iconic yellow header, crimson red mid panel, black stripe
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 28, W, 86], fill=band)
        d.rectangle([0, 86, W, 98], fill=acc)
        d.polygon([(66, 0), (W, 0), (W, 28), (54, 28)], fill=band)
    elif kind == 'portra':
        # Authentic Kodak Professional Portra 400 box: signature Kodak yellow corner block + cream paper + terracotta bar
        d.rectangle([0, 0, W, H], fill=band)
        d.rectangle([0, 0, 56, 26], fill=bg)
        d.rectangle([56, 0, W, 26], fill=acc)
        d.rectangle([0, 32, W, 84], fill=(248, 243, 232))
        d.rectangle([0, 84, W, 96], fill=acc)
    elif kind == 'agfa':
        # Authentic AgfaPhoto LeBox red-dot retro disposable box: bold red header + crisp cream body + Agfa diamond
        d.rectangle([0, 0, W, 32], fill=bg)
        d.rectangle([0, 32, W, 92], fill=band)
        d.rectangle([0, 92, W, 102], fill=acc)
        d.polygon([(78, 6), (88, 16), (78, 26), (68, 16)], fill=(250, 248, 244))
    elif kind == 'ilford':
        # Iconic Ilford HP5 Plus 400 monochrome split box: stark black-and-white vertical divide + silver bar
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 28, W, 88], fill=band)
        d.rectangle([0, 88, W, 98], fill=acc)
        d.rectangle([66, 6, 88, 20], fill=(244, 244, 240))
    elif kind == 'vision3':
        # Kodak Motion Picture Vision3 5219 film can label: dark metal tin + Kodak gold label + crimson stripe + sprockets
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([12, 24, W - 12, 86], fill=band)
        d.rectangle([12, 86, W - 12, 92], fill=acc)
        for y in range(6, H - 14, 14):
            d.rectangle([3, y, 8, y + 7], fill=(242, 200, 62))
            d.rectangle([W - 9, y, W - 4, y + 7], fill=(242, 200, 62))
    elif kind == 'fuji_cinema':
        # Fujifilm Cinema Eterna / 3513DI studio can: dark slate + cinema sprockets + Fujifilm emerald accent bar
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([12, 26, W - 12, 86], fill=band)
        d.rectangle([12, 86, W - 12, 92], fill=acc)
        d.rectangle([64, 6, 86, 18], fill=(24, 148, 86))
        for y in range(6, H - 14, 14):
            d.rectangle([3, y, 8, y + 7], fill=(214, 224, 220))
            d.rectangle([W - 9, y, W - 4, y + 7], fill=(214, 224, 220))
    elif kind == 'kodak':
        # Iconic Kodak Gold / Ultramax box: clean yellow header + bold mid band + top-right accent bar
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 26, W, 86], fill=band)
        d.rectangle([0, 86, W, 94], fill=acc)
        d.rectangle([66, 6, 88, 18], fill=band)
    elif kind == 'leiter':
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 30, W, 88], fill=band)
        d.rectangle([0, 88, W, 98], fill=acc)
    else:
        d.rectangle([0, 0, W, H], fill=bg)
        d.rectangle([0, 20, W, 80], fill=band)
        d.rectangle([0, 80, W, 92], fill=acc)

    sw_y = H - 14
    sw_w = (W - 20) // 3
    for i, col in enumerate(bands_rgb):
        x0 = 10 + i * sw_w
        d.rectangle([x0, sw_y, x0 + sw_w - 2, sw_y + 7], fill=tuple(int(c) for c in col))

    font_big = font_sm = None
    for cand in (r'C:\Windows\Fonts\arialbd.ttf', r'C:\Windows\Fonts\bahnschrift.ttf', r'C:\Windows\Fonts\segoeuib.ttf'):
        if Path(cand).is_file():
            font_big = ImageFont.truetype(cand, 26 if len(big_txt) <= 3 else 21 if len(big_txt) <= 4 else 17)
            font_sm = ImageFont.truetype(cand, 13)
            break
    if font_big is None:
        font_big = ImageFont.load_default()
        font_sm = font_big

    top_short = top_txt.split()[0]
    font_sm = _narrow(font_sm, top_short, 52)
    top_col = (248, 248, 244) if kind in ('velvia', 'fuji', 'santa', 'phoenix', 'orwo', 'ferrania', 'camera', 'master', 'lumix_lab', 'cinestill', 'agfa', 'ilford', 'vision3', 'fuji_cinema') else txt
    if kind in ('portra', 'kodachrome', 'kodak'):
        top_col = (24, 20, 16)
    d.text((8 if kind not in ('cinema', 'vision3', 'fuji_cinema') else 15, 6), top_short, fill=top_col, font=font_sm)

    ink_big = (22, 22, 20) if (kind in ('fuji', 'moriyama', 'camera', 'master') and sum(band) > 480) else txt
    if kind in ('velvia', 'fuji', 'santa', 'portra', 'agfa', 'ilford', 'vision3'):
        ink_big = (24, 26, 24)
    elif kind in ('pro400h', 'phoenix', 'orwo', 'ferrania', 'hasselblad', 'metropolis', 'leiter', 'kodak', 'lumix_lab', 'cinestill', 'kodachrome', 'fuji_cinema'):
        ink_big = (248, 250, 246)
    bbox = d.textbbox((0, 0), big_txt, font=font_big)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    big_y = 42 if kind == 'polaroid' else 68 if kind == 'pro400h' else 54 if kind == 'ferrania' else 57
    d.text(((W - tw) // 2, big_y - th // 2 - bbox[1] // 2), big_txt, fill=ink_big, font=font_big)

    sub_short = sub_txt.split()[-1]
    font_sm = _narrow(font_sm, sub_short, 80, 13)
    sb = d.textbbox((0, 0), sub_short, font=font_sm)
    sub_col = (244, 244, 240) if kind in ('velvia', 'polaroid', 'pro400h', 'phoenix', 'orwo', 'santa', 'hasselblad', 'metropolis', 'leiter', 'camera', 'master', 'lumix_lab', 'cinestill', 'kodachrome', 'fuji_cinema', 'vision3', 'ilford', 'agfa') else (24, 26, 28) if kind in ('jp', 'ferrania', 'portra') else txt
    d.text(((W - (sb[2] - sb[0])) // 2, 96 if kind != 'fuji' else 97), sub_short, fill=sub_col, font=font_sm)

    return im


def write_cube(path, title, out_grid):
    lines = [f'TITLE "{title}"', f'LUT_3D_SIZE {N}', 'DOMAIN_MIN 0.0 0.0 0.0', 'DOMAIN_MAX 1.0 1.0 1.0']
    for b in range(N):
        for g in range(N):
            for r in range(N):
                v = out_grid[b, g, r]
                lines.append(f'{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}')
    path.write_text('\n'.join(lines) + '\n', encoding='utf8', newline='\n')


def main():
    g1 = np.linspace(0.0, 1.0, N, dtype=np.float32)
    bb, gg, rr = np.meshgrid(g1, g1, g1, indexing='ij')
    base_grid = np.stack([rr, gg, bb], axis=-1)

    films_dir = TOP / 'toolbox' / 'films'
    tables_dir = films_dir / 'tables'
    tables_dir.mkdir(parents=True, exist_ok=True)
    out_zip = films_dir / 'world-luts.zip'

    photos_std = fit.photo_points(False)
    seen = [v[:-fit.UNIFORM] for v in photos_std]
    kept = make_luts.Kept(tables_dir)

    films_meta, items = [], []
    fitted_tables = []
    des = []
    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        with zipfile.ZipFile(out_zip, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for series, name, about, after, box_style, recipe in RECIPES:
                assert len(series.encode('utf-8')) <= 19, f'series > 19 UTF-8 bytes: {series}'
                assert len(name.encode('utf-8')) <= 19, f'name > 19 UTF-8 bytes: {name}'
                out_grid = apply_recipe(base_grid, **recipe)
                rel = f'{series}/{name}.cube'
                cpath = tdir / rel
                cpath.parent.mkdir(parents=True, exist_ok=True)
                write_cube(cpath, f'{name} ({after})', out_grid)

                f = fit.target(fit.load_lut(cpath), 'raw')
                before = kept.get(cpath, make_luts.variants('709'))      # the same file and the same solver: the same table
                tab_arr = np.frombuffer(before[0], np.uint8).reshape(-1, 3) if before else fit.fit(f, *photos_std)
                de = fit.error(tab_arr, f, *seen)
                des.append(de)
                tab = tab_arr.tobytes()
                kept.put(cpath, make_luts.variants('709'), [tab])
                fitted_tables.append((series, name, tab_arr))

                tone = lut_tone.tone(tab)
                front = draw_retro_box_art(box_style, tone['bands'])

                z.write(cpath, rel)
                small, big = lut_box.encode_image(front), lut_box.encode_image(front, vintage=False, kind=lut_box.BIG)
                z.writestr(f'{series}/{name}.box', small)
                z.writestr(f'{series}/{name}.big', big)
                items.append({'group': series, 'name': name, 'flags': 0, 'tables': [tab], 'box': small, 'big': big})

                films_meta.append({
                    'file': rel,
                    'title': name,
                    'drawer': series,
                    'about': about,
                    'after': after,
                    'credit': 'gate',
                    'input': 'SRGB',
                    'output': 'SRGB',
                    'strength': 1.0,
                })
                print(f'  [{series:5s}] {name:14s} ΔE={de:.2f} -> {lut_tone.words(tone["code"])}')

            sheet = {
                'form': 1,
                'id': 'gate.world.curated',
                'name': 'Gate 1.2 全球口碑精选 112 款 LUT 库（含 CP200 等著名胶卷与盒面）',
                'note': '14 大系列共 112 款全球口碑精选风格（相机里最多放 128 款，含柯达 CP200 / 富士 C200、富士 Velvia 50 / Provia 100F 与 LUMIX 精选，OKLab 防断层抗偏色校对）：LUMIX 精选(10)、哈苏影调(6)、徕卡色彩(6)、富士胶片(15)、柯达胶卷(7)、理光 GR(6)、森山大道(4)、机型色彩(7)、电影色调(11)、摄影大师(8)、日系清透(7)、经典胶卷(9)，每款附带专属复古胶片盒图标。',
                'shareable': True,
                'credits': [{
                    'key': 'gate',
                    'who': 'Gate on G100D 原创色彩科学配方（MIT + Commons Clause）',
                    'licence': 'MIT + Commons Clause',
                    'link': 'https://github.com/hhhjames/gate-on-g100d',
                }],
                'films': films_meta,
            }
            z.writestr('gate-pack.json', json.dumps(sheet, ensure_ascii=False, indent=1).encode('utf8'))
            readme = (
                'Gate 1.2 全球口碑精选 112 款 LUT 库（G100D 防断层校对版）\n'
                '==========================================================\n\n'
                '14 大系列共 112 款独立调校的 Rec.709 3D LUT（.cube）+ 专属胶片盒面（.box 48×64，.big 96×128），全部经 OKLab 感知引擎与 G100D 9×9×9 抗断层/抗偏色拟合器校对：\n'
                '  1. LUMIX 精选（10）：安大略湖 Ontario / 大地青绿 Earth / 落日蓝调 Sunset Hour / 芙蓉暖彩 Hibiscus / 灰烬纪实 Ash / 雨伞微凉 Umbrella / 街头集市 Street Fair / 青绿苔痕 / 晴天薄荷 / 夏日糖果\n'
                '  2. 哈苏影调（6）：哈苏自然色 / 哈苏人像 / XPan 彩 / XPan 黑白 / 哈苏鲜艳 / 飞思商业色\n'
                '  3. 徕卡色彩（6）：M9 CCD / 徕卡经典 / 徕卡永恒 / 徕卡当代 / 徕卡黄铜 / 徕卡硒调黑白\n'
                '  4. 富士胶片（15）：Velvia 50 / Provia 100F / 经典负片 NC / 怀旧负片 NN / 经典正片 CC / Reala Ace / 苏格兰 / Eterna / 漂白电影 / Acros 红 / 银盐黄滤 / 雷吉人像 / 古巴负片 / 太平洋蓝 / 盛夏暖阳\n'
                '  5. 柯达胶卷（7）：Portra 400 / 金 200 / Ultramax 400 街拍 / 柯达克罗姆 64 / CineStill 400D / CineStill 800T / 圣诞彩负 100\n'
                '  6. 理光 GR（6）：GR 正片 / GR 负片 / 高对比黑白 / GR 复古 / GR 漂白 / GR 跨冲\n'
                '  7. 森山大道（4）：挑衅黑白 / 新宿彩色 / 暗夜霓虹 / 闪光街拍\n'
                '  8. 机型色彩（7）：索尼电影感 / 索尼 FL 胶片 / 索尼 IN 日系 / 尼康 RED 影调 / 佳能人像 / 松下 S9 日常 / 适马粉蓝\n'
                '  9. 电影色调（11）：柯达 2383 暖·冷 / 柯达 5219 电影 / 富士 3513 印片 / ARRI 自然影调 / 幽灵电影白 / 16mm 胶片感 / 德州巴黎 / 花样年华 / 堕落天使 / 韦斯安德森\n'
                ' 10. 摄影大师（8）：莱特纽约 / 艾格尔斯顿 / 斯蒂芬肖尔 / 恩斯特哈斯 / 托德希多 / 格雷格霓虹 / 何藩夕照 / 亚历克斯韦伯\n'
                ' 11. 日系清透（7）：滨田英明蓝 / 川内伦子微光 / 樱花柔粉 / 镰仓夏日 / 东京胶片夜 / 奥山由之 / 京都抹茶雾\n'
                ' 12. 经典胶卷（9）：富士 400H / 富士 Natura / 宝丽来 SX-70 / 爱克发一次性 / 伊尔福 HP5 / Lomo 紫调 / 哈曼凤凰 200 / Lomo 都市灰绿 / 意大利 P30\n'
                ' 13. 国民胶卷（8）：柯达 CP200（ColorPlus 200）/ 富士 C200 / 柯达 Pro 100 / 富士 Premium400 / 乐凯 C200 / 柯尼卡 Centuria / 爱克发 Ultra100 / Lomo 800\n'
                ' 14. 传奇胶卷（8）：富士 Fortia SP / 柯达 E100VS / 富士 160NS / 富士 Instax / 柯达 Plus-X 125 / 乐凯 SHD 100 / 伊尔福 Delta3200 / 罗莱 IR 400\n\n'
                '已预装进 Gate 工具箱 1.7 与固件包（MYLUTS.BIN），也可导入「片门 GATE」手机 App。\n'
                '免费使用、允许原样分享，禁止商业出售。品牌与胶片名仅作风格参考说明，与各厂商无关。\n'
            )
            z.writestr('说明.txt', readme.encode('utf-8-sig'))

    # The MYLUTS.BIN of the release. The first 96 stand where they stood in Gate 1.1 (by series, by name), the new series follow.
    old = [i for i in items if i['group'] not in NEW_SERIES]
    card = sorted(old, key=lambda i: (i['group'], i['name'])) + [i for i in items if i['group'] in NEW_SERIES]
    (TOP / 'dist' / 'gate-1.2').mkdir(parents=True, exist_ok=True)
    (TOP / 'dist' / 'gate-1.2' / 'MYLUTS.BIN').write_bytes(make_luts.pack(card))

    # Pairwise distinctiveness audit (in real hardware 9x9x9 Lab output on 216 real colors!)
    c6 = np.linspace(0.08, 0.92, 6)
    probe = np.stack(np.meshgrid(c6, c6, c6, indexing='ij'), -1).reshape(-1, 3)
    probe_ycc = fit.rgb2ycc(probe)
    sigs = [fit.lab(fit.ycc2rgb(fit.hardware(t, probe_ycc))).ravel() for _, _, t in fitted_tables]
    min_pair = (1e9, '', '')
    dists = []
    for i in range(len(sigs)):
        for j in range(i + 1, len(sigs)):
            rms = float(np.sqrt(np.mean((sigs[i] - sigs[j]) ** 2)))
            dists.append(rms)
            if rms < min_pair[0]:
                min_pair = (rms, fitted_tables[i][1], fitted_tables[j][1])

    n_series = len({r[0] for r in RECIPES})
    print(f'\nWORLD_LUTS_OK: {out_zip} ({out_zip.stat().st_size / 1e6:.2f} MB, {len(RECIPES)} LUTs across {n_series} series)')
    print(f'Hardware fit mean ΔE: avg={np.mean(des):.2f}, max={np.max(des):.2f}')
    print(f'Pairwise Lab RMS distinctiveness: min={min_pair[0]:.2f} ({min_pair[1]} vs {min_pair[2]}), median={np.median(dists):.2f}')


if __name__ == '__main__':
    main()
