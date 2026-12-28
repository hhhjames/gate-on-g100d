"""把录音做成相机的电子快门声 SHUTTER.SND（放 SD 卡根目录）。

平时用「Gate 工具箱」窗口就行；这是它背后的脚本，也可以单独用：

    python make_sound.py [文件夹] [-o SHUTTER.SND] [--only-mine] [--as-is]

文件夹里放 .wav，一个文件就是一个声音，文件名就是相机里的名字，按文件名排序；前面加序号可以自己定顺序（01-徕卡.wav，
相机里不显示序号）。装了 ffmpeg 的话 .ogg .mp3 .flac .m4a 也行。最多 8 个，不满 8 个时补上自带的四个真机录音
（徕卡 M11 两种、哈苏 500C、镜间快门；出处在 shutter/CREDITS.md；--only-mine 不补）。

相机的声音是 48 kHz 16 位单声道，一次快门最长 211 毫秒。每个声音会自动：
  * 找到第一声，切掉前后空白和直流，太长的在 211 毫秒处淡出，音量拉到最大；
  * 找出「打开」和「关上」两声，长曝光时分开播放；只有一声的，开和关都用它；
  * 做一段 100 毫秒的短版，连拍时用；
  * 按相机的小喇叭处理：低音换成它放得出来的泛音，响度提到和原厂差不多（--as-is 不处理）。
同时在「试听」文件夹里生成 wav：依次是单拍、长曝光的开和关、五连拍。
"""
import argparse
import re
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

try:
    import numpy as np
except ImportError:
    sys.exit('缺少 numpy。先运行：python -m pip install numpy')

RATE, SOUNDS, NAME, ROOM = 48000, 8, 19, 0x7800
WHOLE, OPENING, CLOSING, BURST = 0x4F00 // 2, 0x2200 // 2, 0x2E00 // 2, 0x2580 // 2      # 最长多少个采样，和原厂最长的一样
EXTS = {'.wav', '.ogg', '.mp3', '.flac', '.m4a', '.aac', '.aif', '.aiff'}
ms = lambda v: int(round(v * RATE / 1000))


# ---- 读文件 ----

def read_wav(path):
    with wave.open(str(path), 'rb') as w:
        n, width, rate = w.getnchannels(), w.getsampwidth(), w.getframerate()
        raw = w.readframes(w.getnframes())
    if width == 1:
        a = np.frombuffer(raw, np.uint8) / 128 - 1
    elif width == 3:
        b = np.frombuffer(raw[:len(raw) // 3 * 3], np.uint8).reshape(-1, 3).astype(np.int32)
        a = ((b[:, 0] << 8 | b[:, 1] << 16 | b[:, 2] << 24) >> 8) / 2 ** 23
    else:
        a = np.frombuffer(raw, {2: '<i2', 4: '<i4'}[width]) / 2 ** (8 * width - 1)
    a = a[:len(a) // n * n].reshape(-1, n).mean(1)
    if rate != RATE and len(a):                      # 频域换采样率
        m = int(round(len(a) * RATE / rate))
        f = np.fft.rfft(a)
        g = np.zeros(m // 2 + 1, complex)
        k = min(len(f), len(g))
        g[:k] = f[:k]
        a = np.fft.irfft(g, m) * m / len(a)
    return a


def read(path):
    if path.suffix.lower() == '.wav':
        try:
            return read_wav(path)
        except (wave.Error, KeyError, EOFError):
            pass                                     # 浮点等少见的 wav 交给 ffmpeg
    tool = shutil.which('ffmpeg')
    if not tool:
        raise ValueError('读这种文件要先装 ffmpeg，或者先转成 16 位 wav')
    r = subprocess.run([tool, '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', str(RATE), '-'], capture_output=True)
    if r.returncode or not r.stdout:
        raise ValueError('读不出这个文件')
    return np.frombuffer(r.stdout[:len(r.stdout) // 4 * 4], '<f4').astype(float)


# ---- 整理 ----

def level(a):
    """每毫秒的响度，3 毫秒窗。"""
    p = np.convolve(a * a, np.ones(ms(3)) / ms(3), 'same')
    return np.sqrt(np.maximum.reduceat(p, np.arange(0, len(p), ms(1))))


def band(a, lo, hi):
    f, x = np.fft.rfft(a), np.fft.rfftfreq(len(a), 1 / RATE)
    return np.fft.irfft(f / np.sqrt(1 + (lo / np.maximum(x, 1)) ** 8) / np.sqrt(1 + (x / hi) ** 8), len(a))


def fade(a, n):
    a = a.copy()
    n = min(n, len(a))
    if n:
        a[-n:] *= .5 + .5 * np.cos(np.pi * (np.arange(n) + 1) / n)
    return a


def tidy(a, gain=.97):
    """第一声起，最多 211 毫秒。"""
    if len(a) < ms(5) or not np.abs(a).max() > 1e-4:
        raise ValueError('没有声音')
    a = band(np.concatenate([np.zeros(ms(4)), a, np.zeros(ms(4))]), 70, 18000)
    v = level(a)
    loud = int(np.argmax(v > .3 * v.max()))
    start = loud
    while start > 0 and loud - start < 12 and v[start - 1] > .04 * v.max():
        start -= 1
    a = a[max(0, (start - 1) * ms(1)):][:WHOLE]
    v = level(a)
    end = min(len(a), (int(np.flatnonzero(v > .012 * v.max())[-1]) + 4) * ms(1))
    a = fade(a[:end], ms(14) if end >= WHOLE else ms(5))
    return a * gain / np.abs(a).max()


def voice(a):
    """为相机的小喇叭处理一遍。它只放得出 700 赫兹到 8 千赫，原厂的声音也只有这一段，而且压得很满。
    反光镜、快门帘的闷响在 100 到 400 赫兹，直接播放会消失；这里取它的泛音，人耳会把低音补回来。"""
    a = a / np.abs(a).max()
    low = band(a, 80, 420)
    peak = np.abs(low).max()
    if peak > .02:
        x = low / peak
        over = band(np.tanh(3 * x) + 1.2 * x * np.abs(x) + .8 * x * x, 650, 2600)
        over *= peak * min(1, .55 / max(np.sqrt((over ** 2).mean() / (x ** 2).mean()), 1e-6))
    else:
        over = 0
    a = band(a, 520, 8500) + 1.1 * over
    v = np.sqrt(np.convolve(a * a, np.hanning(ms(4)) / np.hanning(ms(4)).sum(), 'same'))
    v = v / v.max()
    a = a * np.clip(v, .05, 1) ** -.16 * np.clip(v / .015, 0, 1)      # 轻的部分提上来一点，底噪不提
    k = ms(20)
    a = a * .33 / np.sqrt(np.convolve(a * a, np.ones(k) / k, 'same').max())
    return np.where(np.abs(a) < .6, a, np.sign(a) * (.6 + .37 * np.tanh((np.abs(a) - .6) / .37)))      # 尖峰圆滑地收住


def parting(a):
    """「关上」那一声从哪个采样开始；只有一声时是 0。"""
    v = level(a)
    first = int(np.argmax(v[:max(12, len(v) // 3)]))
    best = 0
    for t in range(first + 10, len(v)):
        low = v[first:t].min()
        if v[t] > .22 * v[first] and v[t] > 2.2 * low and v[t] > (v[best] if best else 0):
            best = t
    if not best:
        return 0
    t = best
    while t > first + 4 and v[t - 1] < v[t] * 1.02 and v[t] > .15 * v[best]:
        t -= 1
    return max(first + 4, t - 2) * ms(1)


def pieces(a, burst=None, cut=None):
    """一个声音的四段：[(从, 长)]，和它们所在的采样。burst：连拍另有录音；cut：「关上」从哪里开始，不给就自己找。"""
    cut = parting(a) if cut is None else cut
    one, two = (a[:cut], a[cut:]) if cut else (a, a)
    if burst is not None:
        short = fade(burst[:BURST], ms(20))
    elif cut and len(a) > BURST:                       # 连拍的短版：两声靠近
        k = min(cut, BURST // 2)
        short = np.concatenate([fade(a[:k], ms(5)), fade(two[:BURST - k], ms(12))])
    else:
        short = fade(a[:BURST], ms(12))
    data, at = [a, short], [(0, len(a)), None, None, (len(a), len(short))]
    apart = [fade(one[:OPENING], ms(6)), fade(two[:CLOSING], ms(10))]
    if 2 * (sum(map(len, data)) + sum(map(len, apart))) <= ROOM:
        for i, p in enumerate(apart):
            at[1 + i] = (sum(map(len, data)), len(p))
            data.append(p)
    else:                                            # 放不下就直接用整段里的两截
        at[1], at[2] = (0, min(len(one), OPENING)), (cut, min(len(two), CLOSING))
    return np.concatenate(data), at


def pack(items):
    """[(名字, 采样 -1..1[, 连拍的采样[, 关上从哪里开始]])] -> SHUTTER.SND"""
    if not 0 < len(items) <= SOUNDS:
        raise ValueError(f'要 1 到 {SOUNDS} 个声音')
    head, body, start = b'', b'', 16 + 64 * len(items)
    for name, *a in items:
        data, at = pieces(*a)
        raw = np.clip(np.round(data * 32767), -32768, 32767).astype('<i2').tobytes()
        assert len(raw) <= ROOM and len(name.encode('utf8')) <= NAME, name
        head += struct.pack('<20s2I8I4x', name.encode('utf8'), start + len(body), len(raw), *(2 * v for p in at for v in p))
        body += raw
    return struct.pack('<4s2H8x', b'GSND', 1, len(items)) + head + body


def unpack(d):
    """SHUTTER.SND -> [(名字, 四段采样)]，试听和测试用。"""
    magic, version, n = struct.unpack_from('<4s2H', d)
    assert magic == b'GSND' and version == 1
    out = []
    for i in range(n):
        name, at, size, *p = struct.unpack_from('<20s2I8I', d, 16 + 64 * i)
        raw = np.frombuffer(d[at:at + size], '<i2')
        out.append((name.split(b'\0')[0].decode('utf8'), [raw[p[k] // 2:(p[k] + p[k + 1]) // 2] for k in range(0, 8, 2)]))
    return out


# ---- 自带的声音：真机录音，出处在 shutter/CREDITS.md ----

HERE = Path(__file__).resolve().parent
OWN = [('徕卡 M11', 'leica_m11', 'leica_m11_burst', None), ('徕卡 M11 短', 'leica_m11_burst', 'leica_m11_burst', 0),
       ('哈苏 500C', 'hasselblad_500c', None, None), ('镜间快门', 'leaf_x100s', None, None)]
MORE = [('富士 X-T3', 'fujifilm_xt3'), ('尼康 Z f', 'nikon_zf'), ('索尼 A7 IV', 'sony_a7iv'), ('索尼 A7 III', 'sony_a7iii'), ('佳能 R10', 'canon_r10'), ('奥林巴斯 E-PL1', 'olympus_epl1')]      # 工具箱里点一下就加


def prepared(a, speaker=True):
    a = tidy(a)
    return fade(voice(a), ms(14) if len(a) >= WHOLE else ms(5)) if speaker else a


def own(speaker=True):
    """自带的四个声音：(名字, 单张, 连拍, 关上从哪里开始)。"""
    out = []
    for name, one, run, cut in OWN:
        a = prepared(read(HERE / 'shutter' / f'{one}.wav'), speaker)
        out.append((name, a, prepared(read(HERE / 'shutter' / f'{run}.wav'), speaker) if run else None, cut))
    return out


def collect(folder, speaker=True):
    out = []
    for p in sorted(folder.iterdir()) if folder.is_dir() else []:
        if p.suffix.lower() not in EXTS:
            continue
        name = re.sub(r'^\d+\s*[-_. ]\s*', '', p.stem).strip() or p.stem
        while len(name.encode('utf8')) > NAME:
            name = name[:-1]
        try:
            out.append((name, prepared(read(p), speaker)))
        except ValueError as err:
            print(f'  跳过 {p.name}：{err}')
    return out


def listen(folder, d):
    folder.mkdir(parents=True, exist_ok=True)
    gap = lambda t: np.zeros(ms(t), '<i2')
    for i, (name, (whole, one, two, short)) in enumerate(unpack(d)):
        seq = [gap(100), whole, gap(700), one, gap(500), two, gap(700), *[v for _ in range(5) for v in (short, gap(max(0, 100 - len(short) * 1000 // RATE)))], gap(200)]
        with wave.open(str(folder / f'{i + 1}-{name}.wav'), 'wb') as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
            w.writeframes(np.concatenate(seq).astype('<i2').tobytes())


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('folder', type=Path, nargs='?', default=here / '我的快门声')
    ap.add_argument('-o', '--out', type=Path, default=here / 'SHUTTER.SND')
    ap.add_argument('--only-mine', action='store_true', help='不要自带的声音')
    ap.add_argument('--as-is', action='store_true', help='不为小喇叭处理，录音是什么样就什么样')
    a = ap.parse_args()
    if a.out.name.upper() != 'SHUTTER.SND':
        sys.exit('输出文件必须叫 SHUTTER.SND，相机只认这个名字')
    mine = collect(a.folder, not a.as_is)
    if len(mine) > SOUNDS:
        print(f'  最多 {SOUNDS} 个，后面的不要了：' + '、'.join(n for n, _ in mine[SOUNDS:]))
    items = (mine + ([] if a.only_mine else own(not a.as_is)))[:SOUNDS]
    if not items:
        sys.exit(f'{a.folder} 里没有能用的声音')
    d = pack(items)
    a.out.write_bytes(d)
    for i, (name, (whole, one, two, short)) in enumerate(unpack(d)):
        t = lambda p: f'{len(p) / RATE * 1000:.0f}'
        print(f'  {i + 1} {name}{"" if i < len(mine) else "（自带）"}：{t(whole)} 毫秒，开 {t(one)}，关 {t(two)}，连拍 {t(short)}')
    listen(a.out.parent / '试听', d)
    print(f'已生成 {a.out}，{len(d) // 1024} KB。复制到 SD 卡根目录即可；先听听「试听」文件夹里的 wav。')


if __name__ == '__main__':
    main()
