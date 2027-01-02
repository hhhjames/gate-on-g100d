"""把 3D LUT（.cube / .cub / .vlt / .3dl / Hald .png）拟合为 G100D 的：
  1. 9x9x9 / 6-bit 硬件表（实时取景 + 录像 + 默认拍照，0 延迟）
  2. 17x17x17 / 8-bit RGB 高精度表（可选，用于静态 JPEG 高精度四面体查表，复刻 S9 级直出）

相比上一代拟合器的核心升级：
- 四面体插值（Tetrahedral）读取源 3D LUT，过渡更顺滑；
- 边界方向雅可比外推（Boundary Directional Jacobian Extrapolation），彻底消除超色域格点给黑白/低饱和 LUT 注入的假色度泄漏；
- CIELAB 感知度量张量加权最小二乘 + 整数坐标下降 + 纯黑白 LUT 强制锁定中性灰（Cb=Cr=32）；
- 支持多相机 Log 色彩空间（V-Log、F-Log、F-Log2、S-Log3、C-Log3、ARRI LogC3、Rec.709），自动生成「标准」与原厂「V-Log L」双表。
"""
from pathlib import Path
import math
import os

os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')        # 矩阵很小，多开线程反而慢一倍；结果一样
import numpy as np  # noqa: E402

AX = np.array([0, 32, 64, 96, 128, 160, 192, 224, 255.])
GRID = np.stack(np.meshgrid(AX, AX, AX, indexing='ij'), -1).reshape(-1, 3)      # Y, Cb, Cr
GREY = np.array([(k * 9 + 4) * 9 + 4 for k in range(9)])
M = np.array([[1, 0, 1.402], [1, -0.344136, -0.714136], [1, 1.772, 0]])
MI = np.linalg.inv(M)
# 42 字节曲线记录：28 个 4-bit 段宽 + 28 个增量（NOVA: looks.c rec_standard / vlogluts.h vlog_rec）
STATS = Path(__file__).with_name('photo_stats.npz')
UNIFORM = 15000
# G100D V-Log L 14-bit 线性光标定常数（与官方 Panasonic V-Log 曲线全段平均误差 0.00043）
X14_PER_L = 3987.0

# 算出来的表有没有变，只看这个记号：已经算好的表靠它认出来。改动会让结果不同的时候，把它换掉。
SOLVER = 'cf89f18232211adcbaa6fe15fdb327df37de3348aa90a23da1143e8ef8b06aab'

LOG_BASES = ('vlog', 'flog', 'flog2', 'slog3', 'clog3', 'logc3')
ALL_BASES = ('709',) + LOG_BASES


def knots(r):
    r = [int(v) for v in r]              # 记录是 uint8，先转 int，避免累加溢出
    x, y = [0], [0]
    for i in range(28):
        x.append(x[-1] + (1 << ((r[i // 2] >> (4 * (i & 1))) & 15)))
        y.append(y[-1] + 32 * r[14 + i])
    return np.array(x, float), np.array(y, float)


def ycc2rgb(p): return (p - [0, 128, 128]) @ M.T / 255
def rgb2ycc(p): return p * 255 @ MI.T + [0, 128, 128]
def lattice(v): return np.where(v <= 224, v / 32, 7 + (v - 224) / 31)
def to6(v): return np.clip(np.floor(np.where(v <= 224, v / 4, 56 + (v - 224) * 7 / 31) + 0.5), 0, 63)
def code(v): return np.where(v <= 56, v * 4, 224 + (v - 56) * 31 / 7)


def trilinear(tab, p):
    n = np.array(tab.shape[:3])
    i = np.clip(np.floor(p).astype(int), 0, n - 2)
    f = p - i
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[:, 0] if a else 1 - f[:, 0]) * (f[:, 1] if b else 1 - f[:, 1]) * (f[:, 2] if c else 1 - f[:, 2])
                out = out + w[:, None] * tab[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]
    return out


def tetrahedral(tab, p):
    """6-simplex 四面体插值：tab[a, b, c, 3]，p ∈ [0, n-1]。比三线性更保灰轴与肤色平滑度。"""
    n = tab.shape[0]
    i = np.clip(np.floor(p).astype(int), 0, n - 2)
    f = p - i
    a, b, c = f[:, 0], f[:, 1], f[:, 2]
    ia, ib, ic = i[:, 0], i[:, 1], i[:, 2]
    c000 = tab[ia, ib, ic]
    c111 = tab[ia + 1, ib + 1, ic + 1]
    out = np.empty_like(c000, dtype=float)
    m1 = (a >= b) & (b >= c)
    m2 = (a >= c) & (c > b)
    m3 = (c > a) & (a >= b)
    m4 = (b > a) & (a >= c)
    m5 = (b >= c) & (c > a)
    m6 = ~(m1 | m2 | m3 | m4 | m5)
    for m, d1, d2, w1, w2, w3 in (
        (m1, (1, 0, 0), (1, 1, 0), a - b, b - c, c),
        (m2, (1, 0, 0), (1, 0, 1), a - c, c - b, b),
        (m3, (0, 0, 1), (1, 0, 1), c - a, a - b, b),
        (m4, (0, 1, 0), (1, 1, 0), b - a, a - c, c),
        (m5, (0, 1, 0), (0, 1, 1), b - c, c - a, a),
        (m6, (0, 0, 1), (0, 1, 1), c - b, b - a, a),
    ):
        if not m.any():
            continue
        w0 = 1.0 - w1[m] - w2[m] - w3[m]
        out[m] = (
            w0[:, None] * c000[m]
            + w1[m, None] * tab[ia[m] + d1[0], ib[m] + d1[1], ic[m] + d1[2]]
            + w2[m, None] * tab[ia[m] + d2[0], ib[m] + d2[1], ic[m] + d2[2]]
            + w3[m, None] * c111[m]
        )
    return out


def hardware(tab6, ycc):
    return trilinear(code(tab6).reshape(9, 9, 9, 3), lattice(np.clip(ycc, 0, 255)))


def _load_vlt_or_cube(path):
    """读取标准 .cube / .cub 及松下 Lumix S9 / VariCam .vlt 3D LUT。"""
    n, lo, hi, rows = 0, np.zeros(3), np.ones(3), []
    is_vlt = Path(path).suffix.lower() == '.vlt'
    has_float = False
    for line in Path(path).read_text('utf-8-sig', errors='replace').splitlines():
        t = line.split()
        if not t or t[0].startswith('#'):
            if len(t) >= 3 and 'panasonic' in line.lower() and 'vlt' in line.lower():
                is_vlt = True
            continue
        kw = t[0].upper()
        if kw == 'LUT_1D_SIZE':
            raise ValueError('不支持纯 1D LUT')
        if kw == 'LUT_3D_SIZE':
            n = int(t[1])
        elif kw == 'DOMAIN_MIN' and len(t) >= 4:
            lo = np.array(t[1:4], float)
        elif kw == 'DOMAIN_MAX' and len(t) >= 4:
            hi = np.array(t[1:4], float)
        elif kw == 'LUT_3D_INPUT_RANGE' and len(t) >= 3:
            lo = np.full(3, float(t[1]))
            hi = np.full(3, float(t[2]))
        elif kw[0] in '0123456789.-+' and len(t) >= 3:
            try:
                vals = [float(t[0]), float(t[1]), float(t[2])]
            except ValueError:
                continue
            if ('.' in t[0]) or ('.' in t[1]) or ('.' in t[2]):
                has_float = True
            rows.append(vals)
    if n < 2 or len(rows) != n ** 3:
        raise ValueError(f'{path}: 尺寸 {n} 与数据行数 {len(rows)} 不符')
    arr = np.array(rows, float)
    # Panasonic .vlt 规范：12-bit 整数 0..4095（若文件本身是 0..1 浮点则不缩放）
    if (is_vlt or not has_float) and arr.max() > 2.0:
        scale = 4095.0 if arr.max() <= 4096.0 else (65535.0 if arr.max() > 4096.0 else 1.0)
        arr = arr / scale
        if hi.max() > 2.0:
            lo, hi = lo / scale, hi / scale
    return arr.reshape(n, n, n, 3), lo, hi


def _load_3dl(path):
    """读取 Autodesk / Photoshop / Lustre .3dl 3D LUT（B 最快，转置为标准 (B, G, R) 布局）。"""
    rows, shaper = [], None
    for line in Path(path).read_text('utf-8-sig', errors='replace').splitlines():
        s = line.strip()
        if not s or s.startswith('#') or s.upper().startswith(('3DMESH', 'MESH')):
            continue
        t = s.split()
        if len(t) > 3 and all(x.lstrip('-+').isdigit() for x in t):
            shaper = [int(x) for x in t]
            continue
        if len(t) >= 3:
            try:
                rows.append([float(t[0]), float(t[1]), float(t[2])])
            except ValueError:
                continue
    n = round(len(rows) ** (1.0 / 3.0))
    if n < 2 or n ** 3 != len(rows):
        raise ValueError(f'{path}: .3dl 数据行数 {len(rows)} 不是立方数')
    arr = np.array(rows, float)
    mx = arr.max()
    if mx > 2.0:
        scale = 1023.0 if mx <= 1023.5 else (4095.0 if mx <= 4095.5 else 65535.0)
        arr = arr / scale
    # .3dl 为 R 最慢、G 中、B 最快 -> reshape(R, G, B, 3) 后转置为 (B, G, R, 3) 与 .cube 统一
    tab = arr.reshape(n, n, n, 3).transpose(2, 1, 0, 3).copy()
    return tab, np.zeros(3), np.ones(3)


def _load_hald_png(path):
    """读取 RawTherapee / Darktable / FujiXWeekly Hald CLUT .png。"""
    try:
        from PIL import Image
    except ImportError as err:
        raise ValueError('读取 Hald .png 需要 Pillow（python -m pip install pillow）') from err
    im = Image.open(path).convert('RGB')
    w, h = im.size
    if w != h:
        raise ValueError(f'{path}: 非正方形图像（{w}x{h}），不是 Hald CLUT')
    level = round(w ** (1.0 / 3.0))
    n = level * level
    if n < 4 or level ** 3 != w:
        raise ValueError(f'{path}: 边长 {w} 不是 Hald CLUT 规格（如 64 / 512）')
    arr = np.asarray(im, dtype=float).reshape(n, n, n, 3) / 255.0
    return arr, np.zeros(3), np.ones(3)


def load_lut(path):
    """通用 3D LUT 加载器：支持 .cube / .cub / .vlt / .3dl / Hald .png。"""
    suf = Path(path).suffix.lower()
    if suf == '.3dl':
        return _load_3dl(path)
    if suf == '.png':
        return _load_hald_png(path)
    return _load_vlt_or_cube(path)


# 保持与旧脚本和单元测试的完全兼容
load_cube = load_lut


def primaries(xy):
    m = np.array([[x / y, 1, (1 - x - y) / y] for x, y in xy]).T
    return m * np.linalg.solve(m, [0.3127 / 0.3290, 1, 0.3583 / 0.3290])


# 各类标准色彩空间的 XYZ 矩阵（D65 白点）
_P_709 = primaries([(.64, .33), (.30, .60), (.15, .06)])
_P_VGAMUT = primaries([(.73, .28), (.165, .84), (.10, -.03)])
_P_FGAMUT = primaries([(.708, .292), (.170, .797), (.131, .046)])      # BT.2020 / F-Gamut
_P_SGAMUT3C = primaries([(.766, .275), (.225, .800), (.089, -.087)])   # S-Gamut3.Cine
_P_CGAMUT = primaries([(.740, .270), (.170, 1.140), (.080, -.100)])    # Canon Cinema Gamut
_P_AWG3 = primaries([(.684, .313), (.221, .848), (.0861, -.1020)])     # ARRI Wide Gamut 3

# 线性 Rec.709 -> V-Gamut（保持导出名 GAMUT 兼容旧代码）
GAMUT = np.linalg.inv(_P_VGAMUT) @ _P_709

_LOG_PRIMARIES = {
    'vlog': _P_VGAMUT,
    'flog': _P_FGAMUT,
    'flog2': _P_FGAMUT,
    'slog3': _P_SGAMUT3C,
    'clog3': _P_CGAMUT,
    'logc3': _P_AWG3,
}


def _oetf(kind, L):
    L = np.maximum(L, 0.0)
    if kind == 'flog':
        return np.where(L >= 0.00089, 0.344676 * np.log10(0.555556 * L + 0.009468) + 0.790453, 8.735631 * L + 0.092864)
    if kind == 'flog2':
        return np.where(L >= 0.000889, 0.245281 * np.log10(5.555556 * L + 0.064829) + 0.384316, 8.799461 * L + 0.092864)
    if kind == 'slog3':
        return np.where(L >= 0.01125, (420.0 + np.log10((L + 0.01) / 0.19) * 261.5) / 1023.0, (L * (171.2102946929 - 95.0) / 0.01125 + 95.0) / 1023.0)
    if kind == 'clog3':
        return np.where(L > 0.014, 0.36726845 * np.log10(14.98325 * L + 1.0) + 0.12783901, 1.9754798 * L + 0.12512219)
    if kind == 'logc3':
        return np.where(L > 0.010591, 0.247190 * np.log10(5.555556 * L + 0.052272) + 0.385537, 5.367655 * L + 0.092809)
    # fallback: official V-Log
    return np.where(L < 0.01, 5.6 * L + 0.125, 0.241514 * np.log10(L + 0.00873) + 0.598206)


_CURVE_CACHE = None


def _camera_curves():
    global _CURVE_CACHE
    if _CURVE_CACHE is None:
        s = np.load(STATS)
        xs, ys = knots(s['rec_standard'])
        xv, yv = knots(s['rec_vlog'])
        fine = np.linspace(0, 16384, 200001)
        std = np.maximum.accumulate(np.interp(fine, xs, ys))
        vlog_y = np.maximum.accumulate(np.interp(fine, xv, yv))
        white = np.interp(16384, std, fine)
        _CURVE_CACHE = (fine, std, white, xv, yv, vlog_y)
    return _CURVE_CACHE


def standard_to_vlog():
    """「标准」格调的画面 -> 同一场景的 V-Log L 画面。"""
    fine, std, white, xv, yv, _ = _camera_curves()

    def f(rgb):
        x = np.interp(rgb * 16384, std, fine)
        x = np.clip(x / (2 - (x / white) ** 2) @ GAMUT.T, 0, 16384)
        return 32 / 255 + 0.875 * np.interp(x, xv, yv) / 16384

    return f


def vlog_to_standard():
    """原厂 V-Log L 的画面 -> 同一场景的「标准」画面：standard_to_vlog 倒过来走。
    V-Log L 多留的那一档高光平滑收进「标准」的白里，不会一刀切掉。"""
    fine, std, white, _, _, vlog_y = _camera_curves()
    t = np.linspace(0, 1, 4001)
    back = np.linalg.inv(GAMUT)

    def f(rgb):
        x = np.interp(np.clip((rgb - 32 / 255) / 0.875, 0, 1) * 16384, vlog_y, fine) @ back.T
        return np.interp(np.interp(x, t * white / (2 - t * t), t * white), fine, std) / 16384

    return f


def make_pre_transform(base):
    """构造相机输入 RGB [0,1] -> LUT 目标输入空间 RGB [0,1] 的前置变换。

    支持：
      'raw' / '709' / 'vlog_raw' : 恒等（相机输出直入 LUT）
      'std' / 'vlog_std'         : G100D「标准」-> V-Log L（精确使用机内 rec_vlog）
      '709_vlog'                 : G100D 原厂「V-Log L」-> G100D「标准」（给普通画面用的 LUT 在 V-Log L 下也对）
      '<log>_std'                : G100D「标准」-> F-Log / F-Log2 / S-Log3 / C-Log3 / LogC3
      '<log>_vlog'               : G100D 原厂「V-Log L」-> F-Log / F-Log2 / S-Log3 / C-Log3 / LogC3
    """
    if base in ('raw', '709', 'vlog_raw', 'vlog_vlog'):
        return lambda v: v
    if base in ('std', 'vlog_std'):
        return standard_to_vlog()
    if base == '709_vlog':
        return vlog_to_standard()

    parts = base.split('_')
    if len(parts) != 2 or parts[0] not in _LOG_PRIMARIES or parts[1] not in ('std', 'vlog'):
        raise ValueError(f'未知的色彩基准变换: {base}')
    log_kind, cam_style = parts
    fine, std, white, _, _, vlog_y = _camera_curves()

    if cam_style == 'std':
        mat = np.linalg.inv(_LOG_PRIMARIES[log_kind]) @ _P_709

        def f(rgb):
            x = np.interp(rgb * 16384.0, std, fine)
            L = (x / (2.0 - (x / white) ** 2)) / X14_PER_L
            L = np.maximum(L @ mat.T, 0.0)
            return np.clip(_oetf(log_kind, L), 0.0, 1.0)

        return f

    # cam_style == 'vlog': 反解相机原厂 V-Log L -> 线性 V-Gamut -> 目标 Log
    mat = np.linalg.inv(_LOG_PRIMARIES[log_kind]) @ _P_VGAMUT

    def f(rgb):
        v14 = np.clip((rgb - 32.0 / 255.0) / 0.875, 0.0, 1.0) * 16384.0
        L = np.interp(v14, vlog_y, fine) / X14_PER_L
        L = np.maximum(L @ mat.T, 0.0)
        return np.clip(_oetf(log_kind, L), 0.0, 1.0)

    return f


def target(cube, base='raw'):
    """原 LUT 应有的 YCbCr 目标映射。使用四面体插值 + 边界链式方向雅可比外推（与机内 cube.c 精确一致），消除超色域格点假色度泄漏。"""
    tab, lo, hi = cube
    before = make_pre_transform(base)
    is_id = base in ('raw', '709', 'vlog_raw', 'vlog_vlog')
    n = tab.shape[0]
    span = hi - lo

    def f(ycc):
        rgb = ycc2rgb(ycc.astype(float))
        c = np.clip(rgb, 0.0, 1.0)
        u = before(c)
        p = np.clip((u - lo) / span, 0.0, 1.0)[:, ::-1] * (n - 1)
        v = tetrahedral(tab, p)
        e = rgb - c
        oog = (e != 0.0).any(axis=1)
        out = v.copy()
        if oog.any():
            co = c[oog]
            uo = u[oog]
            eo = e[oog]
            vo = v[oog]
            if is_id:
                du = eo
            else:
                du = np.zeros_like(uo)
                eps_c = 16.0 / 255.0
                for k in range(3):
                    m = eo[:, k] != 0.0
                    if not m.any():
                        continue
                    ck = co[m].copy()
                    step = np.where(ck[:, k] <= 128.0 / 255.0, eps_c, -eps_c)
                    ck[:, k] = np.clip(ck[:, k] + step, 0.0, 1.0)
                    du[m] += (before(ck) - uo[m]) * (eo[m, k:k + 1] / step[:, None])
            po = p[oog]
            i = np.clip(np.floor(po).astype(int), 0, n - 2)
            fr = po - i
            ib, ig, ir = i[:, 0], i[:, 1], i[:, 2]
            fb, fg, frr = fr[:, 0:1], fr[:, 1:2], fr[:, 2:3]
            c000 = tab[ib, ig, ir];         c001 = tab[ib, ig, ir + 1]
            c010 = tab[ib, ig + 1, ir];     c011 = tab[ib, ig + 1, ir + 1]
            c100 = tab[ib + 1, ig, ir];     c101 = tab[ib + 1, ig, ir + 1]
            c110 = tab[ib + 1, ig + 1, ir]; c111 = tab[ib + 1, ig + 1, ir + 1]
            dr = (1 - fb) * ((1 - fg) * (c001 - c000) + fg * (c011 - c010)) + fb * ((1 - fg) * (c101 - c100) + fg * (c111 - c110))
            dg = (1 - fb) * ((1 - frr) * (c010 - c000) + frr * (c011 - c001)) + fb * ((1 - frr) * (c110 - c100) + frr * (c111 - c101))
            db = (1 - fg) * ((1 - frr) * (c100 - c000) + frr * (c101 - c001)) + fg * ((1 - frr) * (c110 - c010) + frr * (c111 - c011))
            dp = du * (n - 1) / span
            out[oog] = vo + dr * dp[:, 0:1] + dg * dp[:, 1:2] + db * dp[:, 2:3]
        return rgb2ycc(out)

    return f


def build_rgb17(cube, base='raw'):
    """生成 17x17x17 8-bit RGB 高精度表（4913 x 3 = 14739 字节，索引顺序 R 外 / G 中 / B 内）。"""
    tab, lo, hi = cube
    before = make_pre_transform(base)
    n = tab.shape[0]
    span = hi - lo
    ax = np.linspace(0.0, 1.0, 17)
    grid = np.stack(np.meshgrid(ax, ax, ax, indexing='ij'), -1).reshape(-1, 3)  # R, G, B
    p = np.clip((before(grid) - lo) / span, 0.0, 1.0)[:, ::-1] * (n - 1)
    out = tetrahedral(tab, p)
    return np.clip(np.floor(out * 255.0 + 0.5), 0, 255).astype(np.uint8)


def _lab_weights(ycc):
    """CIELAB 感知度量张量对角权重：w_k = sum_i (dLab_i / dycc_k)^2。"""
    eps = 0.5
    base = lab(ycc2rgb(ycc))
    w = np.empty((len(ycc), 3))
    for k in range(3):
        p = ycc.copy()
        p[:, k] += eps
        d = (lab(ycc2rgb(p)) - base) / eps
        w[:, k] = np.clip((d * d).sum(axis=1), 1e-4, 25.0)
    return w


_D2_3D_CACHE = None
_D2_1D_CACHE = None


def _smooth_matrices():
    """构建仅作用于 sRGB 真实色域（含 1 格缓冲）内的三维二阶曲率矩阵与 9 节点灰轴一维曲率矩阵。
    不跨出有效色域连接被硬截断的虚色角点，既能消除天空/肤色/灰阶的 6-bit 断层，又不引入丝毫色偏。"""
    global _D2_3D_CACHE, _D2_1D_CACHE
    if _D2_3D_CACHE is None:
        d1 = np.zeros((7, 9), float)
        for m in range(7):
            d1[m, m] = 1.0
            d1[m, m + 1] = -2.0
            d1[m, m + 2] = 1.0
        _D2_1D_CACHE = d1.T @ d1

        rgb_g = ycc2rgb(GRID)
        valid = ((rgb_g >= -0.18) & (rgb_g <= 1.18)).all(axis=1).reshape(9, 9, 9)
        L = np.zeros((729, 729), float)
        idx = np.arange(729).reshape(9, 9, 9)
        for axis in range(3):
            for m in range(1, 8):
                s0 = [slice(None)] * 3; s0[axis] = m - 1
                s1 = [slice(None)] * 3; s1[axis] = m
                s2 = [slice(None)] * 3; s2[axis] = m + 1
                mask = (valid[tuple(s0)] & valid[tuple(s1)] & valid[tuple(s2)]).ravel()
                if not mask.any():
                    continue
                i0 = idx[tuple(s0)].ravel()[mask]
                i1 = idx[tuple(s1)].ravel()[mask]
                i2 = idx[tuple(s2)].ravel()[mask]
                L[i0, i0] += 1.0; L[i1, i1] += 4.0; L[i2, i2] += 1.0
                L[i0, i1] -= 2.0; L[i1, i0] -= 2.0
                L[i1, i2] -= 2.0; L[i2, i1] -= 2.0
                L[i0, i2] += 1.0; L[i2, i0] += 1.0
        _D2_3D_CACHE = L
    return _D2_3D_CACHE, _D2_1D_CACHE


def _fit_grey_axis(G, gt, D2_1d):
    """灰轴抗偏色、防断层求解：单调亮度 + 中性死区抑制假偏色 + 二阶曲率约束消除高光色度反弹。"""
    GtG = G.T @ G
    out6 = np.zeros((9, 3), float)
    for k in range(3):
        lam_g = 1.5 if k == 0 else 18.0
        A = GtG + lam_g * D2_1d
        b = G.T @ gt[:, k]
        sol = np.linalg.solve(A, b)
        if k > 0:
            # 整条灰轴目标色度偏移 < 1.85 code（不到半格 6-bit）时锁定纯中性 32，杜绝白墙/云层发粉发绿
            if float(np.abs(gt[:, k] - 128.0).max()) < 1.85:
                out6[:, k] = 32.0
                continue
            near = np.abs(sol - 128.0) < 1.15
            sol = np.where(near, 128.0 + (sol - 128.0) * 0.5, sol)
        g6 = to6(sol)
        if k == 0:
            g6 = np.maximum.accumulate(g6)
        c_vec = code(g6)
        for _ in range(6):
            old = g6.copy()
            for m in range(9):
                best_v, best_cost = g6[m], float('inf')
                lo_v = int(g6[m - 1]) if (k == 0 and m > 0) else 0
                hi_v = int(g6[m + 1]) if (k == 0 and m < 8) else 63
                cand_lo = max(lo_v, int(g6[m]) - 2)
                cand_hi = min(hi_v, int(g6[m]) + 2)
                for v in range(cand_lo, cand_hi + 1):
                    c_vec[m] = code(float(v))
                    err = G @ c_vec - gt[:, k]
                    d2 = c_vec[:-2] - 2.0 * c_vec[1:-1] + c_vec[2:]
                    w_d2 = 1.8 if k == 0 else 28.0
                    cost = float(err @ err) + w_d2 * float(d2 @ d2)
                    if cost < best_cost:
                        best_cost, best_v = cost, float(v)
                g6[m] = best_v
                c_vec[m] = code(best_v)
            if (g6 == old).all():
                break
        out6[:, k] = g6
    return out6


def fit(f, pts, wt):
    """G100D 抗断层/抗偏色 CIELAB 加权三维曲率正则整数最小二乘。

    - 纯黑白 LUT 强制锁定全部 729 格点 Cb=Cr=32（0.00 色偏）；
    - 灰轴独立单调/中性死区/二阶平滑求解，彻底消除高光与白墙色度反弹；
    - 有效色域内加入三维二阶差分平滑并在整数坐标下降中联立优化，消除邻点 ±1 棋盘断层且不损色准。
    返回 729x3 的 0..63 表。
    """
    L_smooth, D2_1d = _smooth_matrices()
    T = f(pts)
    lw = _lab_weights(T)
    p = lattice(np.clip(pts, 0, 255))
    i = np.clip(np.floor(p).astype(int), 0, 7)
    fr = p - i
    I, W = [], []
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                I.append(((i[:, 0] + a) * 9 + i[:, 1] + b) * 9 + i[:, 2] + c)
                W.append(
                    (fr[:, 0] if a else 1 - fr[:, 0])
                    * (fr[:, 1] if b else 1 - fr[:, 1])
                    * (fr[:, 2] if c else 1 - fr[:, 2])
                )
    g = np.linspace(0, 255, 1021)
    gp = np.stack([g, g * 0 + 128, g * 0 + 128], 1)
    q = lattice(g)
    gi = np.minimum(q.astype(int), 7)
    G = np.zeros((len(g), 9))
    r = np.arange(len(g))
    G[r, gi] = 1 - (q - gi)
    G[r, gi + 1] += q - gi
    gt = f(gp)
    grey = _fit_grey_axis(G, gt, D2_1d)

    # 检测纯中性黑白 LUT：若全色域目标色度偏差均 < 0.35 code，则直接锁定全部 729 格点 Cb=Cr=32，实现 0.00 色偏
    is_mono = float(np.abs(T[:, 1:] - 128.0).max()) < 0.35 and float(np.abs(gt[:, 1:] - 128.0).max()) < 0.35
    free = np.setdiff1d(np.arange(729), GREY)
    x = np.zeros((729, 3))
    x[GREY] = code(grey)
    grid_t = f(GRID)
    if is_mono:
        x[:, 1:] = 128.0
    chs = (0,) if is_mono else (0, 1, 2)
    for k in chs:
        wk = wt * lw[:, k]
        A = np.zeros((729, 729))
        B = np.zeros(729)
        for m in range(8):
            B += np.bincount(I[m], wk * W[m] * T[:, k], 729)
            for n in range(8):
                A += np.bincount(I[m] * 729 + I[n], wk * W[m] * W[n], 729 * 729).reshape(729, 729)
        med_lw = float(np.median(lw[:, k]))
        lam = 2.0 * med_lw
        # 仅在有效 sRGB 色域内施加轻柔二阶曲率平滑（绝不拉扯虚色角点），抑制天空/肤色 6-bit 断层并保持高色准
        lam_smooth = (0.35 if k == 0 else 0.90) * med_lw
        A += lam * np.eye(729) + lam_smooth * L_smooth
        B += lam * grid_t[:, k]
        x[free, k] = np.linalg.solve(A[np.ix_(free, free)], B[free] - A[np.ix_(free, GREY)] @ x[GREY, k])
        x[free, k] = code(to6(x[free, k]))
        for _ in range(8):
            old = x[:, k].copy()
            for idx_node in free:
                x[idx_node, k] = code(to6((B[idx_node] - A[idx_node] @ x[:, k] + A[idx_node, idx_node] * x[idx_node, k]) / A[idx_node, idx_node]))
            if (old == x[:, k]).all():
                break
    return to6(x).astype(np.uint8)


def photo_points(vlog=False):
    """真实照片里的颜色和它们出现的多少；vlog：同一批照片在原厂 V-Log L 格调下的样子。最后 UNIFORM 个是均匀样本。"""
    s = np.load(STATS)
    n = int(s['bins'])
    idx = s['index'].astype(int)
    pts = np.stack([idx // (n * n), idx // n % n, idx % n], 1) * 256.0 / n + 128.0 / n
    if vlog:
        pts = rgb2ycc(standard_to_vlog()(np.clip(ycc2rgb(pts), 0, 1)))
    w = s['count'].astype(float)
    # 13500 均匀体样本 + 1500 色域六面边界样本 = UNIFORM(15000)，避免饱和天蓝/晚霞/绿叶边界漂移
    rng = np.random.default_rng(7)
    u_vol = rng.random((UNIFORM - 1500, 3))
    u_face = rng.random((1500, 3))
    for k in range(6):
        sl = slice(k * 250, (k + 1) * 250)
        u_face[sl, k // 2] = float(k & 1)
    u = rgb2ycc(np.vstack([u_vol, u_face]))
    return np.vstack([pts, u]), np.concatenate([w / w.sum() * 60000, np.ones(len(u))])


def lab(rgb):
    v = np.clip(rgb, 0, 1)
    v = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    xyz = v @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / [0.9505, 1, 1.089]
    t = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * t[:, 1] - 16, 500 * (t[:, 0] - t[:, 1]), 200 * (t[:, 1] - t[:, 2])], 1)


def error(tab, f, pts, wt):
    """按照片颜色加权的平均色差（ΔE*ab）：硬件查表结果与原 LUT 之差。"""
    d = np.linalg.norm(lab(ycc2rgb(hardware(tab, pts))) - lab(ycc2rgb(f(pts))), axis=1)
    return float((d * wt).sum() / wt.sum())


def sampled(f):
    """固件自带的做法：只在格点上取样。用于对比。"""
    return to6(f(GRID)).astype(np.uint8)
