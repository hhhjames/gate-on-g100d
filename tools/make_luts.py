"""把一批 3D LUT（.cube / .cub / .vlt / .3dl / Hald .png）做成 NOVA 直接读取的 MYLUTS.BIN（放 SD 卡根目录）。

双击「打包LUT.bat」会处理旁边的「我的LUT」文件夹，把别的文件夹拖到它上面也行。命令行：

    python make_luts.py [文件夹] [-o MYLUTS.BIN]

文件夹这样放，子文件夹名就是相机里的分组名，文件名就是相机里的名字：

    我的LUT文件夹/
        富士/经典正片.cube
        松下S9/电影青橙.vlt
        索尼/胶片负片_slog3.cube

按文件名排序。想自己定顺序就在前面加序号，例如 01-经典正片.cube，相机里不显示序号。

支持的格式：
  .cube / .cub  通用 3D LUT（DaVinci / Lightroom / 富士 / 索尼 / 佳能等）
  .vlt          松下 Lumix S9 / S5II / LUMIX Lab 官方 3D LUT（12-bit 0..4095 或浮点）
  .3dl          Photoshop / Autodesk / Lustre 3D LUT
  .png          RawTherapee / Darktable / FujiXWeekly Hald CLUT（需安装 Pillow）

支持的输入基准（自动识别，也可在文件头写 #NOVA_BASE 或用 --base 指定）：
  vlog / flog / flog2 / slog3 / clog3 / logc3  均自动生成「标准」+「V-Log L」双表，相机内自动切换
  709                                          普通画面（Rec.709），可叠在胶片上；另有一张给机身 V-Log L 格调用的表，相机内自动切换

默认同时写入 9x9x9 硬件表（实时取景/录像 0 延迟）+ 17x17x17 RGB 高精度表（静态 JPEG 照片 S9 级四面体直出，MYLUTS.BIN v2）。
加 --no-hi17 可仅输出 v1 精简包。
"""
import argparse
import hashlib
import re
import struct
import sys
from pathlib import Path

try:
    import lut_box
    import lut_fit as fit
    import lut_tone
except ImportError as err:
    sys.exit(f'缺少 {err.name}。先运行：python -m pip install numpy')

MAX_LUTS, MAX_GROUPS, NAME = 128, 16, 19          # Gate 1.1 及更早的固件只认 96 个以内的包
VLOG, SOLO, HI17 = 1, 2, 4
HI17_BYTES = 17 * 17 * 17 * 3
HI17_REC = HI17_BYTES + 1            # 14740 字节，4 字节对齐
EXTS = {'.cube', '.cub', '.vlt', '.3dl', '.png'}


def short(text, what):
    """相机里最多 19 个 UTF-8 字节：6 个汉字，或 19 个字母。"""
    text = ' '.join(''.join(c for c in text if c.isprintable() and ord(c) < 0x10000).split())
    cut = text.encode('utf8')[:NAME].decode('utf8', 'ignore').strip()
    if cut != text:
        print(f'  注意：{what}「{text}」太长，相机里显示为「{cut}」')
    return cut


def tags(path):
    if path.suffix.lower() == '.png':
        return {}
    return tags_in(path.read_bytes(), path.stem)


def tags_in(data, stem=''):
    head = data[:4096].decode('utf-8-sig', 'replace')
    found = {k.upper(): v.strip().strip('"') for k, v in re.findall(r'^#\s*NOVA_(\w+)[ \t]+(.*?)\s*$', head, re.M)}
    if 'BASE' not in found:
        if re.search(r'^#\s*LUMIXPHOTOSTYLE\s+VLOG', head, re.M | re.I):
            found['BASE'] = 'VLOG'
        elif re.search(r'^#\s*panasonic\s+vlt\b', head, re.M | re.I):
            # LUMIX Lab 导出的 .vlt 若未注明非 V-Log 且名字未含 709/std，可按名字再判定；标明 RealTime / 709 时不强行当 V-Log
            if not re.search(r'709|rec709|std|standard|natural|photostyle', head + '/' + stem, re.I):
                found['BASE'] = 'VLOG'
    return found


def detect_kind(path, t, forced_base):
    if forced_base:
        return forced_base
    tb = t.get('BASE', '').strip().lower().replace('-', '').replace('_', '').replace(' ', '')
    alias = {
        'vlog': 'vlog', 'vlogl': 'vlog', 'vgamut': 'vlog',
        'flog': 'flog', 'flog1': 'flog', 'fgamut': 'flog',
        'flog2': 'flog2', 'flog2c': 'flog2',
        'slog3': 'slog3', 'sgamut3': 'slog3', 'sgamut3cine': 'slog3',
        'clog3': 'clog3', 'canonlog3': 'clog3',
        'logc': 'logc3', 'logc3': 'logc3', 'awg3': 'logc3',
        '709': '709', 'rec709': '709', 'srgb': '709', 'raw': '709', 'std': '709',
    }
    if tb in alias:
        return alias[tb]
    if tb:
        return '709'
    hint = f'{path.parent.name}/{path.stem}'
    if re.search(r'f-?_? ?log ?2', hint, re.I):
        return 'flog2'
    if re.search(r'f-?_? ?log(?![a-z0-9])|fgamut', hint, re.I):
        return 'flog'
    if re.search(r's-?_? ?log ?3|sgamut3', hint, re.I):
        return 'slog3'
    if re.search(r'c-?_? ?log ?3|canon.?log.?3', hint, re.I):
        return 'clog3'
    if re.search(r'log-?c3?|arri.?log', hint, re.I):
        return 'logc3'
    if re.search(r'v-?_? ?log|vlg|v709|v-?gamut', hint, re.I):
        return 'vlog'
    return '709'


def _is_hald_png(path):
    """快速过滤普通图片，只把边长为 L^3 的正方形 PNG 识别为 Hald CLUT。"""
    try:
        hdr = path.read_bytes()[:24]
        if len(hdr) < 24 or hdr[:8] != b'\x89PNG\r\n\x1a\n':
            return False
        w, h = struct.unpack('>II', hdr[16:24])
        if w != h or w < 64:
            return False
        lv = round(w ** (1.0 / 3.0))
        return lv >= 4 and lv ** 3 == w
    except OSError:
        return False


def collect(root, base, only=None):
    files = []
    for p in sorted(root.rglob('*')):
        if not p.is_file() or only is not None and p.relative_to(root).as_posix() not in only:
            continue
        suf = p.suffix.lower()
        if suf not in EXTS:
            continue
        if suf == '.png' and not _is_hald_png(p):
            continue
        files.append(p)
    if not files:
        sys.exit(f'在 {root} 里没有找到 .cube / .vlt / .3dl / Hald .png 文件')
    items, used = [], set()
    for p in files:
        t = tags(p)
        group = short(t.get('GROUP') or (p.parent.name if p.parent != root else '我的 LUT'), '分组名')
        name = stem = short(t.get('NAME') or re.sub(r'^\d{1,2}[-_. ]+(?=\S)', '', p.stem), '名字')
        n = 2
        while name in used:                              # 相机按名字记住所选 LUT，所以不能重名
            tail = f' {n}'
            name, n = stem.encode('utf8')[:NAME - len(tail)].decode('utf8', 'ignore').strip() + tail, n + 1
        used.add(name)
        kind = (only or {}).get(p.relative_to(root).as_posix()) or detect_kind(p, t, base)
        items.append(dict(path=p, group=group, name=name, kind=kind, order=int(t.get('ORDER') or 65535)))
    items.sort(key=lambda i: (i['group'], i['order']))
    return items


def pack(items):
    """items: [{group, name, flags, tables: [2187 B, ...], hi17?: [14739 B, ...]}] -> MYLUTS.BIN。

    若所有条目都不带 hi17，输出完全兼容旧版的 v1；若包含 hi17，输出向后兼容的 v2（在 9x9x9 表之后附加 17x17x17 RGB8 表）。
    文件末尾是每个 LUT 量出来的三条色带和一句特征（lut_tone.py），相机里画罐子和写说明用；旧固件不看这一段。
    """
    groups = list(dict.fromkeys(i['group'] for i in items))
    if len(items) > MAX_LUTS or len(groups) > MAX_GROUPS:
        raise ValueError(f'最多 {MAX_LUTS} 个 LUT、{MAX_GROUPS} 个分组，现在有 {len(items)} 个、{len(groups)} 组')
    has_hi = any(i.get('hi17') for i in items)
    ver = 2 if has_hi else 1
    start = 16 + 20 * len(groups) + 32 * len(items)
    tables = bytearray()
    tab_indices = []
    for i in items:
        tab_indices.append(len(tables) // 2188)
        for t in i['tables']:
            assert len(t) == 2187 and max(t) < 64
            tables += bytes(t) + b'\0'
    hi_base = start + len(tables)
    hi_blob = bytearray()
    index = bytearray()
    for i, tab_idx in zip(items, tab_indices):
        flags = i['flags']
        hi_off = 0
        hi_list = i.get('hi17') or []
        if hi_list:
            assert len(hi_list) == len(i['tables'])
            flags |= HI17
            hi_off = hi_base + len(hi_blob)
            for h in hi_list:
                assert len(h) == HI17_BYTES
                hi_blob += bytes(h) + b'\0'
        index += struct.pack('<20s2BHI4x', i['name'].encode('utf8'), groups.index(i['group']), flags, tab_idx, hi_off)
    head = struct.pack('<4s4HI', b'NMLT', ver, len(items), len(groups), 1 if has_hi else 0, start)
    names = b''.join(g.encode('utf8').ljust(20, b'\0') for g in groups)
    boxes = lut_box.blocks([i.get('box') for i in items], [i.get('big') for i in items])
    return bytes(head + names + index + tables + hi_blob) + boxes + lut_tone.trailer([i['tables'][0] for i in items])


def variants(kind):
    """一种输入基准要做哪几张表：((照片格调, 换算), ...)。"""
    if kind == '709':
        return (('普通画面', 'raw'), ('普通画面 V-Log L', '709_vlog'))
    return (('标准', 'std'), ('V-Log L', 'raw')) if kind == 'vlog' else (('标准', f'{kind}_std'), ('V-Log L', f'{kind}_vlog'))


class Kept:
    """上次算好的表：文件和算法都没变就直接用，一张表一个文件。folder 为 None 时什么也不记。"""
    def __init__(self, folder):
        self.dir = folder
        if folder:
            folder.mkdir(parents=True, exist_ok=True)
            self.how = bytes.fromhex(fit.SOLVER)

    def place(self, path, bases):
        return self.dir / (hashlib.sha256(self.how + repr(bases).encode() + path.read_bytes()).hexdigest()[:40] + '.tab')

    def read(self, path, bases):
        try:
            d = self.place(path, bases).read_bytes() if self.dir else b''
        except OSError:
            d = b''
        return [d[k:k + 2187] for k in range(0, len(d), 2187)] if len(d) == 2187 * len(bases) and max(d) < 64 else [None] * len(bases)

    def get(self, path, bases):
        """每种基准一张表，没有的是 None。Gate 1.2 以前把两张表记在一个文件里。"""
        both = self.read(path, bases)
        return both if both[0] else [self.read(path, (b,))[0] for b in bases]

    def put(self, path, bases, tables):
        for b, t in zip(bases, tables):
            if self.dir:
                self.place(path, (b,)).write_bytes(t)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    here = Path(__file__).resolve().parent
    ap.add_argument('folder', type=Path, nargs='?', default=here / '我的LUT')
    ap.add_argument('-o', '--out', type=Path, default=here / 'MYLUTS.BIN')
    ap.add_argument('--base', choices=fit.ALL_BASES, help='所有 LUT 都按这种输入基准处理')
    ap.add_argument('--no-hi17', action='store_true', help='仅打包 v1 9x9x9 硬件表，不附加 17x17x17 照片高精度表')
    ap.add_argument('--only', type=Path, help='只打包这个文本文件里列出的文件：相对路径，一行一个；后面可以用 Tab 隔开写明输入基准')
    ap.add_argument('--cache', type=Path, help='把算好的表记在这个文件夹里，下次不用重算')
    ap.add_argument('--boxes', type=Path, help='可选：存放 <sha256>.box（48x64）和 <sha256>.big（96x128）胶片盒面图的文件夹')
    a = ap.parse_args()
    if a.out.name.upper() != 'MYLUTS.BIN':
        sys.exit('输出文件必须叫 MYLUTS.BIN，相机只认这个名字')
    items = collect(a.folder, a.base, None if a.only is None else {x.partition('\t')[0]: x.partition('\t')[2] for x in a.only.read_text('utf8').splitlines()})
    kept = Kept(a.cache if a.no_hi17 else None)
    photos = {
        '标准': fit.photo_points(False),
        'V-Log L': fit.photo_points(True),
        '普通画面': fit.photo_points(False),
        '普通画面 V-Log L': fit.photo_points(True),
    }
    mode_str = 'v1（仅 9x9x9 硬件表）' if a.no_hi17 else 'v2（9x9x9 实时硬件表 + 17x17x17 照片高精度表）'
    print(f'{len(items)} 个 LUT，输出模式：{mode_str}。')
    print('色差是模拟值（ΔE*ab），越小越接近原 LUT；括号内是只在格点取样（相机自带转换）的结果。')
    def find_box(path, kind=lut_box.SMALL):
        ext = '.big' if kind == lut_box.BIG else '.box'
        for p in ([a.boxes / f'{hashlib.sha256(path.read_bytes()).hexdigest()}{ext}'] if a.boxes else []) + [path.with_suffix(ext)]:
            if p.is_file() and p.stat().st_size == lut_box.rec_size(kind):
                return p.read_bytes()
        for ext in ('.box.png', '.box.jpg', '.box.jpeg', '.box.webp'):
            img = path.with_name(path.stem + ext)
            if img.is_file():
                try:
                    return lut_box.encode_image(img, kind=kind)
                except Exception:
                    pass
        return None

    done = []
    for i in items:
        kind = i['kind']
        bases = variants(kind)
        i['flags'] = (VLOG | SOLO) if kind != '709' else VLOG
        i['box'], i['big'] = find_box(i['path']), find_box(i['path'], lut_box.BIG)
        before = kept.get(i['path'], bases)
        if all(before):
            i['tables'], i['hi17'] = before, []
            done.append(i)
            print(f'  [{i["group"]}] {i["name"]} [{kind.upper()}]：和上次一样　' + lut_tone.words(lut_tone.tone(before[0])['code']), flush=True)
            continue
        try:
            cube = fit.load_lut(i['path'])
        except (ValueError, OSError, IndexError) as err:
            print(f'  跳过 {i["path"].name}：{err}')
            continue
        i['tables'], i['hi17'], text = [], [], []
        for (style, base), ready in zip(bases, before):
            if ready and a.no_hi17:
                i['tables'].append(ready)
                continue
            f, pts = fit.target(cube, base), photos[style]
            seen = [v[:-fit.UNIFORM] for v in pts]       # 只用照片里真实出现的颜色来评分
            tab = fit.fit(f, *pts)
            i['tables'].append(tab.tobytes())
            if not a.no_hi17:
                i['hi17'].append(fit.build_rgb17(cube, base).tobytes())
            text.append(f'{style} {fit.error(tab, f, *seen):.2f}（{fit.error(fit.sampled(f), f, *seen):.2f}）')
        kept.put(i['path'], bases, i['tables'])
        done.append(i)
        print(f'  [{i["group"]}] {i["name"]} [{kind.upper()}]：' + '，'.join(x.replace('普通画面 V-Log L', 'V-Log L 格调下') for x in text) + '　' + lut_tone.words(lut_tone.tone(i['tables'][0])['code']), flush=True)
    if not done:
        sys.exit('没有可用的 LUT')
    try:
        a.out.write_bytes(pack(done))
    except ValueError as err:
        sys.exit(str(err))
    print(f'已生成 {a.out}，共 {len(done)} 个，{a.out.stat().st_size // 1024} KB。复制到 SD 卡根目录即可。')


if __name__ == '__main__':
    main()
